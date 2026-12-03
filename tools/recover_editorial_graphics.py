"""Add a pinned graphics package to a retained editorial review without rendering new scenes."""
import argparse
import os
from pathlib import Path

import editorial_assembly as assembly
import historical_graphics as graphics
import hosted_graphics_intake as intake
import studio


def recover(root, inbox, ffmpeg, ffprobe):
    root = root.resolve()
    status = studio.read(root / "job-status.json")
    if status["state"] != "complete-partial-editorial-candidate":
        raise ValueError("Recovery requires a completed partial editorial review")
    folder = studio.episode_folder(graphics.EPISODE)
    clock, orders = graphics.orders(folder)
    base = studio.read(root / "media.json")
    assembly.schedule(clock, base, root)
    package = intake.verify(inbox, clock, ffprobe)
    staged = root / f"graphics-recovery-{package['manifest_sha256'][:16]}"
    lock = root / ".graphics-recovery.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        with os.fdopen(descriptor, "w") as stream:
            stream.write(f"{os.getpid()}\n")
        if not staged.exists():
            graphics.generate(folder, staged, ffmpeg, ffprobe, graphics.FONTROOT, reuse_roots=[inbox])
        recovered = graphics.reusable_entries(staged, clock, orders, ffprobe)
        clips = dict(base["clips"])
        for ident, entry in recovered.items():
            if ident not in clips:
                clips[ident] = {**entry, **{
                    key: str(Path(staged.name) / entry[key]) for key in ("path", "receipt_path")
                }}
        manifest = {**base, "clips": clips}
        report = assembly.schedule(clock, manifest, root)
        if set(clips) == set(base["clips"]):
            raise ValueError("No absent graphics were recovered")
        if studio.read(root / "media.json") != base:
            raise ValueError("Editorial manifest changed during recovery")
        output = root / f"review-4k-graphics-{assembly.plan_key(manifest)[:16]}"
        if output.exists():
            existing = studio.read(output / "editorial-report.json")
            video = output / "editorial-review.mp4"
            if (existing["shots"] != report["shots"] or existing["resolution"] != list(assembly.UHD)
                    or existing["narration_sha256"] != (base.get("narration") or {}).get("sha256")
                    or existing["mix_sha256"] != (base.get("mix") or {}).get("sha256")
                    or studio.digest(video) != existing["video_sha256"]):
                raise ValueError("Existing recovered review differs from its verified inputs")
            print(f"VERIFIED EXISTING {video}", flush=True)
            return existing
        print(f"ASSEMBLING {output} with {report['candidate_shots']} verified candidates", flush=True)
        result = assembly.assemble(
            report, manifest, root, output, ffmpeg, ffprobe,
            root / "segment-cache", resolution=assembly.UHD,
        )
        print(f"VERIFIED {output / 'editorial-review.mp4'}", flush=True)
        return result
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editorial", required=True, type=Path)
    parser.add_argument("--graphics-inbox", required=True, type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    recover(args.editorial, args.graphics_inbox.resolve(), args.ffmpeg, args.ffprobe)


if __name__ == "__main__":
    main()
