"""Produce the Teutoburg closing reflection from original lossless UHD plates."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import editorial_assembly as assembly
import editorial_clock
import frame_audit
import historical_graphics
import render_finish
import studio

SHOT = "closing-reflection"
SIZE = (3840, 2160)
PLATE_SIZE = (4064, 2208)
FRAMES = 1050
# The sealed draft captions move to the surviving record at 15:21.140
# and to the reconstruction at 15:30.700. The shot begins at 15:10.
CUTS = (0, 334, 621, FRAMES)
SOURCE = {
    "id": "paterculus",
    "passages": "2.117.1, 2.119.1–2 and 2.120.1",
    "edition": "Frederick W. Shipley, Loeb Classical Library (1924)",
    "url": "https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Velleius_Paterculus/2D%2A.html",
}
FONTS = ("DejaVuSerif.ttf", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf")


def order(folder):
    clock = editorial_clock.compile_plan(folder)
    row = next(row for row in clock["shots"] if row["shot"] == SHOT)
    if (clock["fps"] != 30
            or (row["start_frame"], row["end_frame_exclusive"]) != (27300, 28350)
            or (row["kind"], row["audio_mode"], row["camera"]["framing"]) !=
                ("reflection", "sparse", "closing historical text")
            or row["required_assets"] != ["source-graphics"]
            or row["sources"] != [SOURCE["id"]]
            or row["dialogue"] != [{"id": f"{SHOT}-line-1", "language": "en",
                                     "speaker": "narrator", "status": "voice-order"}]):
        raise ValueError("Closing reflection no longer matches the commissioned picture and narration")
    return clock, row


def render_plates(folder, fontroot):
    from PIL import Image, ImageDraw, ImageFont

    serif, sans, bold = (
        ImageFont.truetype(str(fontroot / name), size)
        for name, size in zip(FONTS, (190, 61, 43))
    )
    row_type = ImageFont.truetype(str(fontroot / FONTS[0]), 106)
    paper, ink, accent = "#E9E0CC", "#222824", "#8B6942"
    left, right = 354, 3670
    plates = []
    for index in range(3):
        image = Image.new("RGB", PLATE_SIZE, paper if index == 1 else ink)
        draw = ImageDraw.Draw(image)
        text_color = ink if index == 1 else paper
        rule_color = accent if index == 1 else "#C7A16A"
        secondary = "#545852" if index == 1 else "#B7BAAA"

        def lines(text, y, font, color, spacing):
            for i, line in enumerate(text.split("\n")):
                if draw.textlength(line, font=font) > right - left:
                    raise ValueError("Closing graphic typography exceeds the safe area")
                draw.text((left, y + spacing * i), line, font=font, fill=color)

        if index == 0:
            lines("TEUTOBURG FOREST  /  AD 9", 318, bold, rule_color, 62)
            lines("The limits of\nRoman power", 429, serif, text_color, 211)
            draw.line((left, 948, right, 948), fill=rule_color, width=5)
            lines("Velleius records the loss of Varus’s army.\nHe describes Tiberius strengthening the garrisons.", 1057, sans, text_color, 98)
            lines("Velleius Paterculus  ·  Roman History 2.117.1 and 2.120.1", 1644, bold, secondary, 62)
        elif index == 1:
            lines("What survives", 474, serif, text_color, 211)
            for y, label in zip((810, 1055, 1300), (
                "Written accounts", "Fragments of material evidence", "A landscape altered by time",
            )):
                draw.line((left, y, right, y), fill=rule_color, width=5)
                lines(label, y + 47, row_type, text_color, 140)
        else:
            draw.line((left, 669, right, 669), fill=rule_color, width=5)
            lines("What we can recover", 782, serif, text_color, 211)
            lines("A reconstruction brings evidence into view.\nSome lives and experiences remain beyond its reach.", 1110, sans, text_color, 98)

        plate = folder / f"plate-{index + 1}.png"
        image.save(plate, format="PNG")
        plates.append(plate)
    return plates


def encode(ffmpeg, plates, video):
    if len(plates) != len(CUTS) - 1:
        raise ValueError("Expected one native PNG per closing beat")
    cmd = [ffmpeg, "-nostdin", "-v", "error"]
    filters = []
    for index, (start, end) in enumerate(zip(CUTS, CUTS[1:])):
        cmd += ["-framerate", "30", "-i", plates[index]]
        count = end - start
        direction = 1 if index != 1 else -1
        # Crop from lossless overscan pixels without resampling. The restrained
        # movement keeps the graphic alive and gives the frame audit a witness.
        crop = f"crop={SIZE[0]}:{SIZE[1]}:x='112+({direction})*144*(n/{count-1}-0.5)':y=24"
        filters.append(f"[{index}:v]loop=loop=-1:size=1:start=0,trim=end_frame={count},"
                       f"setpts=N/(30*TB),{crop}[p{index}]")
    inputs = "".join(f"[p{i}]" for i in range(len(plates)))
    filters.append(f"{inputs}concat=n={len(plates)}:v=1:a=0,{render_finish.FILTER}[picture]")
    cmd += ["-filter_complex_threads", "2", "-filter_complex", ";".join(filters),
            "-map", "[picture]", "-an", "-r", "30", "-frames:v", str(FRAMES),
            "-c:v", "libx264", "-preset", "slow", "-crf", str(render_finish.CRF), "-threads", "4",
            "-color_range", "tv", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-movflags", "+faststart", video]
    assembly.run(cmd)


def verify_picture(folder, ffmpeg, ffprobe):
    video = folder / "picture.mp4"
    if assembly.probe(video, ffprobe) != (*SIZE, "30/1", FRAMES):
        raise ValueError("Closing picture differs from the native UHD frame contract")
    assembly.check_audio(video, ffmpeg, ffprobe, FRAMES, False)
    streams = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams",
        "-of", "json", video,
    ]))["streams"]
    color = render_finish.verify_color(streams[0])
    audit = frame_audit.decode(video, FRAMES, ffmpeg)
    samples = [(start + stop) // 2 for start, stop in zip(CUTS, CUTS[1:])]
    select = "+".join(f"eq(n\\,{n})" for n in samples)
    assembly.run([ffmpeg, "-nostdin", "-v", "error", "-i", video, "-vf", f"select={select}",
                  "-fps_mode", "vfr", "-start_number", "0", folder / "review-%d.png"])
    return color, audit, {
        str(frame): studio.digest(folder / f"review-{index}.png")
        for index, frame in enumerate(samples)
    }


def generate(out, ffmpeg, ffprobe, fontroot):
    clock, row = order(studio.episode_folder(historical_graphics.EPISODE))
    revision = historical_graphics.git_revision()
    out = out.resolve()
    if out.exists():
        raise ValueError("Closing reflection output already exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    render_finish.preflight(ffmpeg)
    with tempfile.TemporaryDirectory(prefix="closing-reflection-", dir=out.parent) as temporary:
        package = Path(temporary) / "package"
        folder = package / SHOT
        folder.mkdir(parents=True)
        plates = render_plates(folder, fontroot)
        video = folder / "picture.mp4"
        encode(ffmpeg, plates, video)
        color, audit, review_frames = verify_picture(folder, ffmpeg, ffprobe)
        receipt = {
            "shot": SHOT, "source_revision": revision,
            "editorial_sha256": assembly.plan_key(clock), "source_hashes": clock["source_hashes"],
            "video_sha256": studio.digest(video), "resolution": list(SIZE),
            "fps": clock["fps"], "frames": FRAMES, "kind": "native-typographic-graphic",
            "audio_mode": row["audio_mode"], "sources": row["sources"], "source_reference": SOURCE,
            "color": color, "frame_audit": audit, "review_frames": review_frames,
            "picture_beats": list(CUTS), "capture": "lossless-native-png-plates",
            "plate_resolution": list(PLATE_SIZE),
            "plates": {plate.name: studio.digest(plate) for plate in plates},
            "fonts": {name: studio.digest(fontroot / name) for name in FONTS},
            "ffmpeg_identity": assembly.tool_identity(ffmpeg),
            "visual_approved": False, "historical_approved": False, "publication_approved": False,
        }
        receipt_path = folder / "receipt.json"
        historical_graphics.write(receipt_path, receipt)
        manifest = {
            "schema": 1, "editorial_sha256": receipt["editorial_sha256"],
            "clips": {SHOT: {
                "shot": SHOT, "status": "unapproved-candidate", "source_revision": revision,
                "path": video.relative_to(package).as_posix(), "sha256": receipt["video_sha256"],
                "receipt_path": receipt_path.relative_to(package).as_posix(),
                "receipt_sha256": studio.digest(receipt_path),
            }},
        }
        report = assembly.schedule(clock, manifest, package)
        historical_graphics.write(package / "media.json", manifest)
        historical_graphics.write(package / "editorial-report.json", report)
        package.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--font-root", type=Path, default=historical_graphics.FONTROOT)
    args = parser.parse_args()
    generate(args.out, args.ffmpeg, args.ffprobe, args.font_root)
