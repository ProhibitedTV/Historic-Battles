"""Build an editorial-order ledger from explicit, hash-verified picture packages."""
import argparse
from pathlib import Path

import editorial_assembly as assembly
import editorial_clock
import studio


def ledger(clock, manifests):
    pictures = {}
    for manifest in manifests:
        package = assembly.schedule(clock, studio.read(manifest), manifest.parent)
        for row in package["shots"]:
            if row["status"] == "unapproved-candidate":
                pictures.setdefault(row["shot"], []).append(row["sha256"])
    lines = ["| Shot | Seconds | Candidate picture SHA (prefix) | Required assets | Evidence |",
             "|---|---:|---|---|---|"]
    covered = 0
    for row in clock["shots"]:
        frames = row["end_frame_exclusive"] - row["start_frame"]
        hashes = pictures.get(row["shot"], [])
        if hashes:
            covered += frames
        lines.append("| {} | {:g} | {} | {} | {} |".format(
            row["shot"], frames / clock["fps"], ", ".join(sorted({h[:12] for h in hashes})) or "Missing",
            ", ".join(row["required_assets"]), ", ".join(row["sources"])))
    return "\n".join([f'{covered:,} candidate frames across {len(pictures)} shots. '
                      f'{clock["frames"] - covered:,} frames lack candidates.', "", *lines])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("manifests", nargs="+", type=Path)
    args = parser.parse_args()
    print(ledger(editorial_clock.compile_plan(studio.episode_folder(args.episode)), args.manifests))
