"""Render only newly commissioned Teutoburg placeholder shots at native UHD."""
import argparse
import os
from pathlib import Path
import shutil

import closing_reflection
import editorial_assembly as assembly
import editorial_campaign
import editorial_survey_night as editorial
import film_pipeline
import forest_candidates
import gpu_ownership
import produce
import production_dispatch
import production_quality
import studio


LANDSCAPES = {
    "regional-landscape": "regional-depth",
    "storm-world": "storm-separation",
}
TREE_POLICY = "irregular-architecture-v4"


def make_plan(clock, revision, run_id, source_pins, config_sha256, landscape=None):
    rows = [
        {**row, "editorial_look": LANDSCAPES[row["shot"]], "irregular_trees": True}
        for row in editorial.orders(clock) if row["shot"] in LANDSCAPES
    ]
    if landscape is not None:
        rows = [row for row in rows if row["shot"] == landscape]
        if len(rows) != 1:
            raise ValueError("Expected one commissioned landscape")
    selected = [row["shot"] for row in rows]
    closing_frames = 0
    if landscape is None:
        selected.insert(0, closing_reflection.SHOT)
        closing_frames = closing_reflection.FRAMES
    return {
        "run_id": run_id, "revision": revision, "editorial_sha256": assembly.plan_key(clock),
        "resolution": list(assembly.UHD), "fps": clock["fps"], "inputs": source_pins,
        "original_config_sha256": config_sha256, "tree_policy": TREE_POLICY,
        "render_order": selected, "landscapes": rows, "reuse_prior_picture": False,
        "candidate_frames_planned": closing_frames + sum(row["frames"] for row in rows),
        "maximum_scratch_bytes": max(editorial.scratch_required(row["frames"], assembly.UHD) for row in rows),
        "other_slots": [row["shot"] for row in clock["shots"] if row["shot"] not in selected],
        "publication_approved": False,
    }


WORKDAY_FOREST_SHA = "c44c3ae758385120418228d9885ab75f1269cdbe7703709e55c43d1e6395c76c"


def stage_forest(out, bark, reuse_workday=False):
    forest = out / "source-forest"
    if reuse_workday:
        forest = out.parent / "fresh-placeholder-2026-12-03-workday" / "source-forest"
        if studio.digest(forest / "forest.json") != WORKDAY_FOREST_SHA:
            raise ValueError("Commissioned woodland cache changed")
    elif not forest.exists():
        staging = out / ".source-forest-building"
        editorial.recover(staging, out / "recovery")
        forest_candidates.build(staging, 6, 7200, bark, geometry_policy=TREE_POLICY)
        staging.rename(forest)
    manifest = studio.read(forest / "forest.json")
    spec = manifest["spec"]
    if (spec["geometry_policy"] != TREE_POLICY or spec["count"] != 6 or spec["leaf_count"] != 7200
            or spec["code_sha256"] != studio.digest(Path(forest_candidates.__file__))
            or spec["bark"] != studio.read(bark / "material.json")):
        raise ValueError("Staged woodland source differs from this job")
    return forest


def closing_entry(folder, out, clock, config, revision):
    if not folder.exists():
        closing_reflection.generate(folder, config["ffmpeg"], config["ffprobe"], closing_reflection.historical_graphics.FONTROOT)
    manifest = studio.read(folder / "media.json")
    assembly.schedule(clock, manifest, folder)
    entry = manifest["clips"][closing_reflection.SHOT]
    if entry["source_revision"] != revision:
        raise ValueError("Closing picture was created under another revision")
    assembly.check_clip(
        folder / entry["path"], {"shot": closing_reflection.SHOT, "frames": closing_reflection.FRAMES},
        clock["fps"], config["ffprobe"], output=True, resolution=assembly.UHD,
    )
    return {**entry, **{key: (folder / entry[key]).relative_to(out).as_posix()
                        for key in ("path", "receipt_path")}}


def run(args):
    revision = film_pipeline.tracked_revision()
    production_dispatch.check_revision(revision, args.revision)
    production = args.production.resolve()
    scratch = args.scratch.resolve()
    out = production / ("fresh-placeholder-" + studio.slug(args.run_id))
    if not os.path.ismount("/mnt/z") or not production.is_relative_to(Path("/mnt/z")) or not production.is_dir():
        raise ValueError("Mounted production archive required")
    if not scratch.is_dir() or scratch.is_relative_to(Path("/mnt/z")):
        raise ValueError("Existing local scratch required")
    editorial.separate([out, scratch])
    inputs = production / "teutoburg-film-pilot-001"
    config_file = production / "film-local-verified.json"
    bark = inputs / "sourced/tree-bark"
    pins = editorial.source_pins(inputs)
    bark_record = studio.read(bark / "material.json")
    production_quality.require_scan(bark_record, "Bark001")
    for name, digest in bark_record["files"].items():
        if studio.digest(assembly.resolve(bark, name)) != digest:
            raise ValueError("Changed bark source map")
    pins["bark"] = studio.digest(bark / "material.json")
    clock, _ = closing_reflection.order(studio.episode_folder(editorial.EPISODE))
    plan = make_plan(clock, revision, args.run_id, pins, studio.digest(config_file), args.landscape)
    print("FRESH PLACEHOLDER PLAN", plan, flush=True)
    print("OUTPUT", out, "SCRATCH", scratch, flush=True)
    if shutil.disk_usage(scratch).free < plan["maximum_scratch_bytes"]:
        raise ValueError("Insufficient scratch for the largest lossless 4K shot")
    if shutil.disk_usage(production).free < 20 * editorial.GIB:
        raise ValueError("Require 20 GiB free archive space")
    if not args.launch:
        return
    if not args.idle_confirmed:
        raise ValueError("Confirm GPU is idle before launch")
    config = editorial_campaign.stage_config(config_file, revision)
    token = gpu_ownership.acquire()
    try:
        editorial.gpu_gate(config)
        print("GODOT", production_dispatch.runtime(config, scratch), flush=True)
        out.mkdir(exist_ok=True)
        plan_file = out / "plan.json"
        if plan_file.exists():
            if studio.read(plan_file) != plan:
                raise ValueError("Existing output is bound to another plan")
        else:
            if any(out.iterdir()):
                raise ValueError("Fresh job output contains unsealed files")
            produce.write_json(plan_file, plan)
        manifest_path = out / "media.json"
        manifest = studio.read(manifest_path) if manifest_path.exists() else {
            "schema": 1, "editorial_sha256": plan["editorial_sha256"], "clips": {},
        }
        if any(name not in plan["render_order"] or entry["source_revision"] != revision
               for name, entry in manifest["clips"].items()):
            raise ValueError("Existing manifest references uncommissioned or external footage")
        editorial.publish_manifest(clock, manifest, out)
        statuses = {}

        def status(shot, state, **details):
            statuses[shot] = {"state": state, **details}
            produce.write_json(out / "job-status.json", {"shots": statuses, "publication_approved": False})
            print(shot, state, details, flush=True)

        forest = None
        for shot in plan["render_order"]:
            gpu_ownership.assert_owned()
            if film_pipeline.tracked_revision() != revision:
                raise ValueError("Checkout changed during capture")
            status(shot, "running")
            try:
                if shot == closing_reflection.SHOT:
                    entry = closing_entry(out / "closing-picture", out, clock, config, revision)
                else:
                    if forest is None:
                        forest = stage_forest(out, bark, reuse_workday=args.landscape is not None)
                    tree_pins = editorial.source_pins(inputs, forest)
                    if any(tree_pins[key] != pins[key] for key in ("terrain", "acquisition", "soil")):
                        raise ValueError("Survey sources changed after planning")
                    row = next(row for row in plan["landscapes"] if row["shot"] == shot)
                    dest, receipt = editorial.render_one(
                        config, row, clock, tree_pins, revision, inputs, forest, out, scratch,
                        plan["original_config_sha256"], editorial_daytime_approved=True, resolution=assembly.UHD,
                    )
                    entry = editorial.bind(out, dest, receipt, "survey-study.mp4")
                report = editorial.publish_clip(clock, manifest, out, shot, entry)
                shot_frames = next(row["frames"] for row in report["shots"] if row["shot"] == shot)
                status(shot, "candidate-ready", candidate_frames=shot_frames,
                       batch_candidate_frames=report["candidate_frames"])
            except Exception as exc:
                status(shot, "failed", error=str(exc))
        if any(row["state"] == "failed" for row in statuses.values()):
            raise RuntimeError(f"Partial picture batch. See {out / 'job-status.json'}")
    finally:
        gpu_ownership.release(token)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--scratch", required=True, type=Path)
    parser.add_argument("--production", type=Path, default=editorial_campaign.PROD)
    parser.add_argument("--landscape", choices=LANDSCAPES)
    parser.add_argument("--launch", action="store_true")
    parser.add_argument("--idle-confirmed", action="store_true")
    run(parser.parse_args())
