"""Add digest-verified draft English subtitles to an existing editorial review."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import editorial_assembly as assembly
import editorial_clock
import studio

SRT = "editorial/draft-en.srt"
CLOCK = "editorial/film-clock.json"
VOICE = "editorial/narration.wav"


def milliseconds(timestamp):
    match = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})", timestamp)
    if not match:
        raise ValueError("Invalid SRT timestamp")
    hours, minutes, seconds, millis = map(int, match.groups())
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def cues(text, frames, fps):
    result = []
    previous_end = 0
    for number, block in enumerate(re.split(r"\n[ \t]*\n", text.strip()), 1):
        lines = block.splitlines()
        if len(lines) < 3 or lines[0] != str(number) or not all(line.strip() for line in lines[2:]):
            raise ValueError("Malformed SRT cue")
        boundaries = lines[1].split(" --> ")
        if len(boundaries) != 2:
            raise ValueError("Malformed SRT cue interval")
        start, end = map(milliseconds, boundaries)
        if not previous_end <= start < end or end * fps > frames * 1000:
            raise ValueError("Subtitle interval overlaps or exceeds the review clock")
        result.append((start, end, tuple(lines[2:])))
        previous_end = end
    return result


def packet_digest(ffmpeg, path, stream):
    # framehash in stream-copy mode includes packet bytes, timestamps and duration.
    command = [ffmpeg, "-nostdin", "-v", "error", "-copyts", "-i", str(path),
               "-map", stream, "-c", "copy", "-f", "framehash", "-hash", "sha256", "-"]
    return hashlib.sha256(subprocess.check_output(command)).hexdigest()


def read_captions(path, frames, fps):
    return cues(path.read_text(encoding="utf-8"), frames, fps)


def publish(review, audio_night, out, clock, ffmpeg="ffmpeg", ffprobe="ffprobe"):
    if out.exists():
        raise ValueError("Output already exists")
    report = studio.read(review / "editorial-report.json")
    if (report["editorial_sha256"], report["frames"], report["fps"]) != (
        assembly.plan_key(clock), clock["frames"], clock["fps"]
    ) or report.get("publication_approved") is not False:
        raise ValueError("Review does not belong to the current draft clock")
    source = assembly.resolve(review, "editorial-review.mp4")
    source_sha = assembly.require_sha(report["video_sha256"])
    if studio.digest(source) != source_sha:
        raise ValueError("Review video digest mismatch")

    audio_report = studio.read(audio_night / "audio-night-complete.json")
    if audio_report["status"] != "full-draft-audio-candidates" or audio_report.get("publication_approved") is not False:
        raise ValueError("Expected a sealed draft audio night")
    pins = audio_report["files"]
    if assembly.require_sha(pins[VOICE]) != report["narration_sha256"]:
        raise ValueError("Subtitles belong to different narration")
    for name in (CLOCK, SRT):
        path = assembly.resolve(audio_night, name)
        if studio.digest(path) != assembly.require_sha(pins[name]):
            raise ValueError("Sealed audio-night file changed: " + name)
    editorial_clock.verify_sealed_audio_clock(studio.read(audio_night / CLOCK), clock)

    frames, fps = clock["frames"], clock["fps"]
    resolution = assembly.probe(source, ffprobe)
    if resolution != (*report["resolution"], f"{fps}/1", frames):
        raise ValueError("Source picture differs from the sealed review")
    streams = ("0:v:0", "0:a:0")
    fingerprints = {stream: packet_digest(ffmpeg, source, stream) for stream in streams}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".captioned-", dir=out.parent) as work:
        bundle = Path(work) / "delivery"
        bundle.mkdir()
        sidecar = bundle / "draft-en.srt"
        shutil.copyfile(audio_night / SRT, sidecar)
        if studio.digest(sidecar) != pins[SRT]:
            raise ValueError("Caption bytes changed during staging")
        expected = read_captions(sidecar, frames, fps)
        video = bundle / "editorial-review.mp4"
        assembly.run([ffmpeg, "-nostdin", "-v", "error", "-copyts", "-i", source, "-i", sidecar,
                      "-map", "0:v:0", "-map", "0:a:0", "-map", "1:s:0", "-c:v", "copy", "-c:a", "copy",
                      "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-disposition:s:0", "default",
                      "-movflags", "+faststart", video])
        if any(packet_digest(ffmpeg, video, stream) != fingerprints[stream] for stream in streams):
            raise ValueError("Subtitle mux changed picture or audio packets")
        extracted = subprocess.check_output(
            [ffmpeg, "-nostdin", "-v", "error", "-i", str(video), "-map", "0:s:0", "-f", "srt", "-"],
            encoding="utf-8",
        )
        if cues(extracted, frames, fps) != expected:
            raise ValueError("Subtitle mux changed cue timing or text")
        if studio.digest(source) != source_sha:
            raise ValueError("Review video changed during subtitle mux")
        result = {
            **report, "source_video_sha256": source_sha, "video_sha256": studio.digest(video),
            "subtitle_sha256": pins[SRT], "subtitle_language": "eng", "subtitle_status": "draft",
            "subtitle_cues": len(expected), "packet_sha256": fingerprints,
        }
        (bundle / "editorial-report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        bundle.rename(out)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--audio-night", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    clock = editorial_clock.compile_plan(studio.episode_folder(args.episode))
    report = publish(args.review.resolve(), args.audio_night.resolve(), args.out.resolve(), clock,
                     args.ffmpeg, args.ffprobe)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
