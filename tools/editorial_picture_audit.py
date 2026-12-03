"""Audit every decoded picture in a sealed review against its editorial shot map."""
import argparse
from collections import Counter
import json
import math
import subprocess
import tempfile
from pathlib import Path

import editorial_assembly as assembly
import frame_audit
import studio


def inspect(stream, report):
    fps = report["fps"]
    if type(fps) is not int or fps < 1:
        raise ValueError("Invalid editorial frame rate")
    cursor = 0
    findings, stills = [], []
    for shot in report["shots"]:
        count = shot["frames"]
        if (type(count) is not int or count < 1 or shot["start_frame"] != cursor
                or shot["end_frame_exclusive"] != cursor + count
                or shot["status"] not in {"missing-scene", "unapproved-candidate"}):
            raise ValueError("Invalid editorial shot interval")
        studio.slug(shot["shot"])
        gray_frames, exposure_frames, first_exposure = 0, 0, None
        minimum_contrast = math.inf
        previous = None
        changes = 0
        for index in range(count):
            frame = frame_audit.read_frame(stream)
            if not frame:
                raise ValueError("Video ended inside shot " + shot["shot"])
            histogram = Counter(frame)
            pixels = len(frame)
            mean = sum(value * n for value, n in histogram.items()) / pixels
            contrast = math.sqrt(sum((value - mean) ** 2 * n for value, n in histogram.items()) / pixels)
            minimum_contrast = min(minimum_contrast, contrast)
            # Legacy editorial slates are RGB #242424 with a small text label.
            # This identifies the gray plate, not the wording of the overlay.
            gray_frames += sum(histogram[value] for value in range(34, 39)) >= pixels * .93
            if not 8 < mean < 245 or contrast < 9:
                exposure_frames += 1
                if first_exposure is None:
                    first_exposure = cursor + index
            if previous is not None and previous != frame:
                changes += 1
            previous = frame
            if index == count // 2:
                stills.append(frame)
        findings.append({
            "shot": shot["shot"], "status": shot["status"], "frames": count,
            "start_frame": cursor, "end_frame_exclusive": cursor + count,
            "gray_plate_frames": gray_frames, "low_variation_or_exposure_frames": exposure_frames,
            "first_exposure_flag_frame": first_exposure,
            "min_luma_stddev": round(minimum_contrast, 3), "changed_transitions": changes,
        })
        cursor += count
        print(f"Audited {shot['shot']} through frame {cursor}", flush=True)
    if not findings or cursor != report["frames"]:
        raise ValueError("Shot intervals differ from the editorial frame total")
    if frame_audit.read_frame(stream):
        raise ValueError("Decoded review contains pictures beyond the editorial frame total")
    return findings, stills


def timestamp(frame, fps):
    seconds = frame // fps
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def contact_sheet(findings, stills, fps, path):
    from PIL import Image, ImageDraw

    columns, width, height = 3, 336, 222
    sheet = Image.new("RGB", (columns * width, math.ceil(len(stills) / columns) * height), "#171a1d")
    draw = ImageDraw.Draw(sheet)
    for index, (shot, still) in enumerate(zip(findings, stills)):
        x, y = (index % columns) * width, (index // columns) * height
        frame = Image.frombytes("L", (frame_audit.WIDTH, frame_audit.HEIGHT), still)
        sheet.paste(frame.resize((320, 180), Image.Resampling.BILINEAR).convert("RGB"), (x + 8, y + 6))
        label = "SLATE" if shot["status"] == "missing-scene" else "PICTURE"
        draw.text((x + 8, y + 190), f"{timestamp(shot['start_frame'], fps)}  {label}  {shot['shot']}", fill="white")
    sheet.save(path)


def audit(review, out, ffmpeg):
    if out.exists():
        raise ValueError("Choose a fresh audit output")
    report = studio.read(review / "editorial-report.json")
    video = assembly.resolve(review, "editorial-review.mp4")
    digest = assembly.require_sha(report["video_sha256"])
    if studio.digest(video) != digest:
        raise ValueError("Review video digest mismatch")
    cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-threads", "4", "-i", str(video),
           "-map", "0:v:0", "-vf", f"scale={frame_audit.WIDTH}:{frame_audit.HEIGHT}:flags=area",
           "-fps_mode", "passthrough", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) as child:
        try:
            findings, stills = inspect(child.stdout, report)
            if child.wait():
                raise ValueError("Review decode failed")
        except BaseException:
            child.kill()
            child.wait()
            raise
    if studio.digest(video) != digest:
        raise ValueError("Review video changed during audit")
    missing = [shot for shot in findings if shot["status"] == "missing-scene"]
    picture = [shot for shot in findings if shot["status"] == "unapproved-candidate"]
    result = {
        "video_sha256": digest, "fps": report["fps"], "decoded_frames": report["frames"],
        "missing_shots": len(missing), "missing_frames": sum(shot["frames"] for shot in missing),
        "picture_shots": len(picture), "picture_frames": sum(shot["frames"] for shot in picture),
        "gray_frames_in_picture": sum(shot["gray_plate_frames"] for shot in picture),
        "exposure_flags_in_picture": sum(shot["low_variation_or_exposure_frames"] for shot in picture),
        "shots": findings,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".picture-audit-", dir=out.parent) as temporary:
        bundle = Path(temporary) / "audit"
        bundle.mkdir()
        contact_sheet(findings, stills, report["fps"], bundle / "contact-sheet.png")
        (bundle / "picture-audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        rows = [
            "# Editorial picture audit", "",
            f"{result['picture_shots']} picture slots and {result['missing_shots']} slate slots.",
            f"{result['gray_frames_in_picture']} gray-plate frames and "
            f"{result['exposure_flags_in_picture']} exposure or low-variation flags inside picture slots.", "",
            "| Start | End | Shot | Scheduled content | Gray-plate frames |",
            "| --- | --- | --- | --- | ---: |",
        ]
        for shot in findings:
            start, end = (timestamp(shot[key], report["fps"]) for key in ("start_frame", "end_frame_exclusive"))
            label = "Slate" if shot["status"] == "missing-scene" else "Candidate picture"
            rows.append(f"| {start} | {end} | {shot['shot']} | {label} | {shot['gray_plate_frames']} |")
        (bundle / "timeline.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
        bundle.rename(out)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    result = audit(args.review, args.out, args.ffmpeg)
    print(json.dumps({key: value for key, value in result.items() if key != "shots"}, indent=2))
