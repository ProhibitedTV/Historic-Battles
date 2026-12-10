"""Build an editorial-order ledger from explicit, hash-verified picture packages."""
import argparse
from pathlib import Path

import editorial_assembly as assembly
import editorial_clock
import studio


def ledger(clock, manifests, *, verify_media=False, ffprobe="ffprobe"):
    pictures = {}
    sizes = {}
    probed = {}
    for manifest in manifests:
        package = assembly.schedule(clock, studio.read(manifest), manifest.parent)
        for row in package["shots"]:
            if row["status"] == "unapproved-candidate":
                pictures.setdefault(row["shot"], set()).add(row["sha256"])
                if verify_media:
                    path = assembly.resolve(manifest.parent, row["path"])
                    digest = row["sha256"]
                    if digest not in probed:
                        probed[digest] = assembly.probe(path, ffprobe)
                    width, height, rate, frames = probed[digest]
                    if ((width, height) not in (assembly.HD, assembly.UHD)
                            or rate != f'{clock["fps"]}/1' or frames != row["frames"]):
                        raise ValueError("Wrong candidate media clock or resolution: " + row["shot"])
                    if assembly.sha(path) != digest:
                        raise ValueError("Candidate changed during media verification: " + row["shot"])
                    sizes.setdefault(row["shot"], set()).add((width, height))
    lines = ["| Shot | Seconds | Candidate picture SHA (prefix) | Required assets | Evidence |",
             "|---|---:|---|---|---|"]
    if verify_media:
        lines[0] += " Measured encoded sizes |"
        lines[1] += "---|"
    covered = 0
    uhd_covered = 0
    for row in clock["shots"]:
        frames = row["end_frame_exclusive"] - row["start_frame"]
        hashes = pictures.get(row["shot"], [])
        if hashes:
            covered += frames
        if assembly.UHD in sizes.get(row["shot"], set()):
            uhd_covered += frames
        line = "| {} | {:g} | {} | {} | {} |".format(
            row["shot"], frames / clock["fps"], ", ".join(sorted({h[:12] for h in hashes})) or "Missing",
            ", ".join(row["required_assets"]), ", ".join(row["sources"]))
        if verify_media:
            line += " " + (", ".join(f"{w}x{h}" for w, h in sorted(sizes.get(row["shot"], set()))) or "—") + " |"
        lines.append(line)
    summary = [f'{covered:,} candidate frames across {len(pictures)} shots. '
               f'{clock["frames"] - covered:,} frames lack candidates.']
    if verify_media:
        summary.append(f"{uhd_covered:,} frames have a matching UHD-encoded candidate; "
                       f"{covered - uhd_covered:,} frames have HD-only candidates. "
                       "Encoded size is not proof of native rendering or visual approval.")
    else:
        summary.append("Inventory uses sealed receipts and hashes; media dimensions and frame counts were not probed.")
    summary.append("Publication approval is not assessed by this ledger.")
    return "\n".join([*summary, "", *lines])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("manifests", nargs="+", type=Path)
    parser.add_argument("--verify-media", action="store_true", help="Count actual encoded frames and verify size and rate")
    parser.add_argument("--ffprobe", default="ffprobe")
    args = parser.parse_args()
    print(ledger(editorial_clock.compile_plan(studio.episode_folder(args.episode)), args.manifests,
                 verify_media=args.verify_media, ffprobe=args.ffprobe))
