"""Verify the exact hosted source-graphics candidate package before reuse.

This is candidate intake only: no approval, no GPU, no downloads, no re-encode.
"""
from pathlib import Path
import editorial_assembly as ea
import studio

ARTIFACT_ID = 15632540513
MANIFEST_SHA256 = "ce580f56b654d7c252d3133747778bc0ca726aee6a9ef64d049234e158433e4d"
FRAMES = {"source-perspectives": 900, "historical-uncertainty": 1050, "interpretation": 1050}
EXPANDED_ARTIFACT_ID = 15645921723
EXPANDED_MANIFEST_SHA256 = "75a34e8672edef61f48e93563ac45dbd8f406b09fefa961c8a3f087ba16d0343"
EXPANDED_FRAMES = {**FRAMES, "army-count": 1200, "conflict-introduction": 1200}
PACKAGES = {
    MANIFEST_SHA256: (ARTIFACT_ID, FRAMES),
    EXPANDED_MANIFEST_SHA256: (EXPANDED_ARTIFACT_ID, EXPANDED_FRAMES),
}

def package_identity(manifest_digest):
    if manifest_digest not in PACKAGES:
        raise ValueError("Hosted graphics manifest does not match a pinned artifact")
    artifact, frames = PACKAGES[manifest_digest]
    return artifact, dict(frames)

def verify(root, clock, ffprobe):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Missing extracted hosted graphics package")
    if any(p.is_symlink() for p in root.rglob("*")):
        raise ValueError("Unexpected symlink in hosted graphics package")
    manifest_path = root / "media.json"
    manifest_digest = studio.digest(manifest_path)
    artifact, expected_frames = package_identity(manifest_digest)
    manifest = studio.read(manifest_path)
    report = ea.schedule(clock, manifest, root)
    if set(manifest["clips"]) != set(expected_frames) or report["candidate_frames"] != sum(expected_frames.values()):
        raise ValueError("Unexpected hosted graphics inventory")
    for ident, frames in expected_frames.items():
        entry = manifest["clips"][ident]
        receipt = studio.read(ea.resolve(root, entry["receipt_path"]))
        if receipt["frames"] != frames or receipt["resolution"] != [1920, 1080]:
            raise ValueError("Unexpected hosted graphic duration or resolution")
        if receipt["source_hashes"] != clock["source_hashes"]:
            raise ValueError("Hosted graphic source hashes differ from current clock")
        if any(receipt.get(k) is not False for k in ("visual_approved", "historical_approved", "publication_approved")):
            raise ValueError("Unexpected candidate approval status")
        ea.check_clip(ea.resolve(root, entry["path"]), {"shot": ident, "frames": frames}, clock["fps"], ffprobe, output=True)
    return {"artifact_id": artifact, "manifest_sha256": manifest_digest,
            "candidate_frames": sum(expected_frames.values()), "publication_approved": False}
