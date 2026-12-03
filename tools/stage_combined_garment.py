"""Stage the exact accepted Teutoburg physical gait for a future cinematic scene.

This CPU-only adapter reads two existing hosted archives. It does not download,
resimulate, run Godot, or certify a scene or a historical costume.
"""
import argparse
import json
import math
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

import panel_motion_review
import studio

COMBINED = {
    "id": 15662541745,
    "sha256": "733885c6aaa9d1b1630e77170799dc5cbb76dbcaa20ea183cec35c2f1f38c116",
    "run": 46985064090,
    "source_revision": "0c432048a1a1db2e50b7ac6421b505d137cff4f4",
}
WOOL = {
    "id": 15638822296,
    "sha256": "b6a00b0a8f69c4038526685a4b8c406321040f929b73c95a64bacff9d27e11ab",
}
ACTOR = "measured-actor.glb"
CACHE = "godot-cache"
NATIVE = "native-images"
TEXTILE = "wool-plain"
FRAMES = 145
FPS = 30
JOINTS = 163
MAX_JOINT_ERROR_M = 0.00001
WOOL_FILES = {
    f"{TEXTILE}/albedo.png": "eb65791a2260c379612cbb66c27d59a4355eff2219fe1d7f0a94b0c1ee76a997",
    f"{TEXTILE}/normal.png": "0374cd187f8c43999dd82c9b17186c2a7a0248b59643e13cfa553ac366ed301f",
    f"{TEXTILE}/roughness.png": "f32f80a153e1cf223c9f731b4a2917712bc7ac99808b1d1ea1653de2cf7722b9",
}
COMBINED_FILES = {
    ACTOR: "1ac0a85e216e7fff53c9242b2ffcad3121bdfc2770e1bcca1c1788823fd16ace",
    f"{CACHE}/cloth.bin": "65c0072c6a85ddfb46410f8a3850931505839b08b5bd25e623f433cb1b955e6c",
    f"{CACHE}/cloth.json": "ef7f450767d1a8933d5119bb6fc724c441bcd1748983bf4095340e38dc0c54af",
    f"{CACHE}/actor-samples.json": "a136a1a2b7c9ac4766042d98112d2df6076608c4d5b93d4c63f5c6dd3005c524",
    f"{NATIVE}/render.json": "a464e36afdd557a8a525b5e7a962ffe1cc602312564553237208149374ffdbc5",
    f"{NATIVE}/motion-review.json": "e0ee8851b8af96fcbbe436668e92ae7feb2e035f8aefec3bcc81a7c83fea1e89",
    "tunic-simulation.json": "21ff411d94b310f2a9826b870db30e23cd9888300c1192fb2ef23ddcfa9680de",
    "source-clock.json": "f672b2887fc7c58cbf591c325b4d6c02d6e931e9db541db3118235e60cbdc8a6",
    "native-actor.log": "498ec4605d82d2f02dbfe0a908efc9084bc9fbad1ec476ebe599a8b00c19ae87",
}
STAGED_FILES = {**COMBINED_FILES, **WOOL_FILES}


def verify_digest(path, expected):
    if not path.is_file() or studio.digest(path) != expected:
        raise ValueError(f"Missing or changed pinned content: {path}")


def extract_members(archive, root, names):
    for name in names:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(name) as source, target.open("xb") as dest:
            shutil.copyfileobj(source, dest)


def native_sync(root):
    prefix = "NATIVE_CLOTH_ACTOR "
    lines = (root / "native-actor.log").read_text(encoding="utf-8").splitlines()
    records = [json.loads(line.removeprefix(prefix)) for line in lines if line.startswith(prefix)]
    if len(records) != 1:
        raise ValueError("Expected one native actor synchronization receipt")
    witness = records[0]
    maximum_error = witness["maximum_joint_error_m"]
    if (witness["frames"] != FRAMES or witness["joints"] != JOINTS
            or witness["tangents"] is not True or witness["publication_approved"] is not False
            or not math.isfinite(maximum_error) or not 0 <= maximum_error <= MAX_JOINT_ERROR_M):
        raise ValueError("Invalid native actor synchronization receipt")
    return witness


def manifest_for(root):
    for name, pin in STAGED_FILES.items():
        verify_digest(root / name, pin)
    cloth = studio.read(root / CACHE / "cloth.json")
    simulation = studio.read(root / "tunic-simulation.json")
    playback = studio.read(root / "source-clock.json")
    poses = studio.read(root / CACHE / "actor-samples.json")
    sync = native_sync(root)
    if (simulation["technical_pass"] is not True or simulation["settling_pass"] is not True
            or simulation["reviewed_skin_applied"] is not True
            or any(simulation[key] != 0 for key in (
                "dressing_transition_max_body_intersections", "dressing_transition_max_self_intersections"))
            or simulation["fps"] != FPS or simulation["source_frames"] != [1, FRAMES]
            or simulation["motion_end"] - simulation["motion_start"] + 1 != FRAMES
            or simulation["actor_sha256"] != COMBINED_FILES[ACTOR]
            or simulation["cache_sha256"] != cloth["source_cache_sha256"]
            or any(simulation[key] is not False for key in (
                "visual_approved", "historical_approved", "publication_approved"))):
        raise ValueError("Invalid physical dressing provenance")
    if (playback["fps"] != FPS or playback["source_frames"] != [1, FRAMES]
            or cloth["frames"] != FRAMES or cloth["fps"] != FPS
            or cloth["actor_start_seconds"] != 1 / FPS or cloth["actor_end_seconds"] != FRAMES / FPS
            or poses["fps"] != FPS or poses["source_start_seconds"] != cloth["actor_start_seconds"]
            or poses["source_end_seconds"] != cloth["actor_end_seconds"]
            or len(set(poses["bone_names"])) != JOINTS or len(poses["bone_names"]) != JOINTS
            or len(poses["joints_godot_m"]) != FRAMES
            or any(len(frame) != JOINTS for frame in poses["joints_godot_m"])):
        raise ValueError("Invalid exact-frame playback clock")
    return {
        "schema": 1,
        "status": "native-synchronized-cinematic-actor-candidate",
        "source_artifacts": {"combined_gait": COMBINED, "wool": WOOL},
        "actor_glb": ACTOR,
        "cloth_cache": CACHE,
        "wool_maps": TEXTILE,
        "playback": {
            "fps": FPS, "frames": FRAMES, "joints": JOINTS, "first_cache_index": 0,
            "last_cache_index": FRAMES - 1, "loop": False,
            "source_start_seconds": cloth["actor_start_seconds"], "source_end_seconds": cloth["actor_end_seconds"],
        },
        "native_synchronization": sync,
        "files": STAGED_FILES,
        "historical_approved": False,
        "visual_approved": False,
        "publication_approved": False,
        "editorial_bound": False,
    }


def verify_stage(root):
    expected = manifest_for(root)
    if studio.read(root / "actor-intake.json") != expected:
        raise ValueError("Changed actor intake manifest")
    return expected


def stage(combined, wool, out):
    if out.exists():
        raise ValueError(f"Output already exists: {out}")
    verify_digest(combined, COMBINED["sha256"])
    verify_digest(wool, WOOL["sha256"])
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".garment-intake-", dir=out.parent) as temporary:
        work = Path(temporary)
        payload = work / "payload"
        witnesses = work / NATIVE
        with ZipFile(combined) as archive:
            extract_members(archive, payload, COMBINED_FILES)
            extract_members(archive, work, [f"{NATIVE}/frame-{i:04d}.png" for i in range(FRAMES)])
            extract_members(archive, work, ["panel-deformation.npz"])
        with ZipFile(wool) as archive:
            extract_members(archive, payload, WOOL_FILES)
        manifest = manifest_for(payload)
        cloth = studio.read(payload / CACHE / "cloth.json")
        verify_digest(work / "panel-deformation.npz", cloth["source_cache_sha256"])
        shutil.copyfile(payload / NATIVE / "render.json", witnesses / "render.json")
        measured = panel_motion_review.verify(witnesses, payload / CACHE, payload / ACTOR)
        if measured != studio.read(payload / NATIVE / "motion-review.json"):
            raise ValueError("Native motion review differs from the extracted frame evidence")
        (payload / "actor-intake.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        payload.rename(out)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("stage", help="Verify archives and publish a reusable actor directory")
    create.add_argument("--combined", type=Path, required=True)
    create.add_argument("--wool", type=Path, required=True)
    create.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("verify", help="Verify an existing staged actor directory")
    check.add_argument("root", type=Path)
    args = parser.parse_args()
    result = stage(args.combined, args.wool, args.out) if args.command == "stage" else verify_stage(args.root)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
