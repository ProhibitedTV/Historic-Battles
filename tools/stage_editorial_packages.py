"""Stage one editorial package from explicitly pinned manifests without rendering."""
import argparse
import hashlib
import json
import shutil
import tempfile
import wave
from pathlib import Path

import editorial_assembly as assembly
import editorial_clock
import studio


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate manifest key: {key}")
        result[key] = value
    return result


def pinned_manifest(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != assembly.require_sha(digest):
        raise ValueError(f"Manifest digest mismatch: {path}")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)


def copy_verified(source, destination, digest):
    pin = assembly.require_sha(digest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    if assembly.sha(destination) != pin:
        raise ValueError(f"Media changed during staging: {source}")


def stage_reference(entry, source_root, payload, stem):
    source = assembly.resolve(source_root, entry["path"])
    path = f"{stem}{source.suffix}"
    copy_verified(source, payload / path, entry["sha256"])
    result = {**entry, "path": path}
    if "receipt_path" in entry or "receipt_sha256" in entry:
        receipt = assembly.resolve(source_root, entry["receipt_path"])
        receipt_path = f"{stem}.receipt.json"
        copy_verified(receipt, payload / receipt_path, entry["receipt_sha256"])
        result["receipt_path"] = receipt_path
    return result


def check_audio(manifest, root, plan):
    """Check the staged PCM and its binding to this exact editorial clock."""
    narration = manifest.get("narration")
    mix = manifest.get("mix")
    if mix is not None and narration is None:
        raise ValueError("Mix requires base narration")
    samples = plan["samples"]
    for entry, channels in ((narration, 1), (mix, 2)):
        if entry is None:
            continue
        with wave.open(str(root / entry["path"]), "rb") as audio:
            if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth(), audio.getnframes()) != (
                    48000, channels, 2, samples):
                raise ValueError("Audio must use the exact editorial PCM clock")
    if mix is not None:
        receipt = studio.read(root / mix["receipt_path"])
        expected = {
            "editorial_sha256": manifest["editorial_sha256"],
            "narration_sha256": narration["sha256"],
            "mix_sha256": mix["sha256"],
            "samples": samples,
            "channels": 2,
            "publication_approved": False,
        }
        if any(receipt.get(key) != value for key, value in expected.items()):
            raise ValueError("Stereo mix receipt mismatch")
        assembly.require_sha(receipt["score_sha256"])


def stage(plan, base, supplements, out):
    """Validate source manifests and publish one fresh, self-contained directory."""
    out = out.resolve()
    if out.exists():
        raise ValueError(f"Output already exists: {out}")
    clips = {}
    source_packages = []
    base_manifest = None
    for index, (path, digest) in enumerate((base, *supplements)):
        path = path.resolve()
        manifest = pinned_manifest(path, digest)
        assembly.schedule(plan, manifest, path.parent)
        if index == 0:
            base_manifest = manifest
        elif manifest.get("narration") is not None or manifest.get("mix") is not None:
            raise ValueError(f"Supplement must be picture-only: {path}")
        entries = manifest["clips"]
        duplicates = sorted(clips.keys() & entries.keys())
        if duplicates:
            raise ValueError(f"Duplicate shot IDs: {', '.join(duplicates)}")
        clips.update({ident: (entry, path.parent) for ident, entry in entries.items()})
        source_packages.append({"manifest_sha256": digest, "shots": sorted(entries)})
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".editorial-package-", dir=out.parent) as temporary:
        payload = Path(temporary) / "package"
        payload.mkdir()
        merged = {"schema": 1, "editorial_sha256": assembly.plan_key(plan), "clips": {}}
        for ident, (entry, source_root) in sorted(clips.items()):
            merged["clips"][ident] = stage_reference(entry, source_root, payload, f"clips/{ident}/picture")
        for name in ("narration", "mix"):
            entry = base_manifest.get(name)
            if entry is not None:
                merged[name] = stage_reference(entry, base[0].resolve().parent, payload, f"audio/{name}")
        report = assembly.schedule(plan, merged, payload)
        check_audio(merged, payload, plan)
        report["source_packages"] = source_packages
        for name, record in (("media.json", merged), ("editorial-report.json", report)):
            (payload / name).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        payload.rename(out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("--base", required=True, nargs=2, metavar=("MANIFEST", "SHA256"))
    parser.add_argument("--supplement", required=True, action="append", nargs=2, metavar=("MANIFEST", "SHA256"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    plan = editorial_clock.compile_plan(studio.episode_folder(args.episode))
    inputs = [(Path(path), digest) for path, digest in (args.base, *args.supplement)]
    report = stage(plan, inputs[0], inputs[1:], args.out)
    print(json.dumps({
        "out": str(args.out.resolve()), "candidate_shots": report["candidate_shots"],
        "candidate_frames": report["candidate_frames"], "missing_frames": report["missing_frames"],
        "publication_approved": report["publication_approved"],
    }, indent=2))


if __name__ == "__main__":
    main()
