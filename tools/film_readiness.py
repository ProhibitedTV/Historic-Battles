"""Report the gap between the authored film storyboard and runnable cinematic scene inventory."""
import argparse,json
from pathlib import Path
import studio,produce,storyboard

def audit_shots(planned,active,entries):
    """Explicit per-shot requirement bindings, never infer approval from a role count."""
    rows=[]
    for shot in planned:
        actual=active.get(shot["id"],{})
        scene=actual.get("scene")
        scene_ok=bool(isinstance(scene,str) and scene.startswith("scenes/") and scene.endswith(".tscn") and scene in entries and entries[scene][1]["role"]=="scene")
        narration_ok=bool(actual and (actual.get("audio_mode")=="ambient" or actual.get("text","").strip()))
        mode=actual.get("audio_mode","narrated") if actual else None
        audio_ok=bool(actual and mode==shot.get("audio_mode","narrated") and narration_ok)
        requirements=list(dict.fromkeys(shot["required_assets"]))
        bindings=actual.get("asset_bindings",{})
        if not isinstance(bindings,dict):raise ValueError("Invalid explicit asset bindings")
        unexpected=sorted(set(bindings)-set(requirements))
        missing=[];resolved={}
        for requirement in requirements:
            keys=bindings.get(requirement,[])
            if not isinstance(keys,list) or any(not isinstance(key,str) for key in keys) or len(set(keys))!=len(keys):
                raise ValueError("Invalid requirement binding: "+requirement)
            if not keys or any(key not in entries or entries[key][1]["role"]=="scene" for key in keys):
                missing.append(requirement)
            else:resolved[requirement]=[{"path":key,"sha256":entries[key][1]["sha256"]} for key in keys]
        blockers=[]
        if not actual:blockers.append("missing-active-shot")
        if not scene_ok:blockers.append("missing-approved-episode-scene")
        if not audio_ok:blockers.append("missing-or-mismatched-audio-treatment")
        if missing:blockers.append("missing-approved-asset-bindings")
        if unexpected:blockers.append("unexpected-asset-bindings")
        rows.append({"id":shot["id"],"scene":scene,"scene_ready":scene_ok,"narration_ready":narration_ok,
            "audio_treatment_ready":audio_ok,"planned_assets":requirements,"missing_assets":missing,"resolved_assets":resolved,
            "unexpected_bindings":unexpected,"evidence_label":shot["evidence_label"],"planned_seconds":shot["seconds"],
            "ready_for_candidate":not blockers,"blockers":blockers})
    return rows

def inspect(folder):
    plan_path=folder/"research"/"film-storyboard.json"
    plan=studio.read(plan_path)
    report=storyboard.validate(plan,folder.name)
    data=studio.read(folder/"episode.json")
    entries=studio.catalog(folder)
    active={s["id"]:s for s in data["shots"]}
    if len(active)!=len(data["shots"]):raise ValueError("Duplicate active shot")
    planned=[s for c in plan["chapters"] for s in c["shots"]]
    rows=audit_shots(planned,active,entries)
    roles={row["role"] for _,row in entries.values()}
    missing_roles=sorted({"character","terrain","vegetation","material","prop","sound"}-roles)
    unexpected=sorted(set(active)-{s["id"] for s in planned})
    ready=all(r["ready_for_candidate"] for r in rows) and not missing_roles and not unexpected
    goal=studio.read(folder/"art"/"cast.json").get("population_goal")
    candidate_seconds=sum(r["planned_seconds"] for r in rows if r["ready_for_candidate"])
    return {"population_goal":goal,"episode":folder.name,"status":"ready-for-cinematic-candidate" if ready else "blocked-full-film",
            "storyboard_sha256":studio.digest(plan_path),"episode_sha256":studio.digest(folder/"episode.json"),
            "manifest_sha256":studio.digest(folder/"asset_manifest.json"),"planned_shots":len(rows),
            "ready_scenes":sum(r["scene_ready"] for r in rows),"ready_narration":sum(r["narration_ready"] for r in rows),
            "ready_audio_treatments":sum(r["audio_treatment_ready"] for r in rows),
            "ready_candidate_shots":sum(r["ready_for_candidate"] for r in rows),"ready_candidate_seconds":candidate_seconds,
            "ready_candidate_frames":candidate_seconds*plan["delivery"]["fps"],
            "missing_requirement_bindings":sum(len(r["missing_assets"]) for r in rows),
            "unexpected_active_shots":unexpected,"active_episode_shots":len(active),"catalog_files":len(entries),"missing_roles":missing_roles,
            "target_seconds":report["target_seconds"],"shots":rows,"publication_approved":False,
            "note":"Catalog hashes and declared bindings only; native audiovisual evidence and artistic review remain separate."}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path);p.add_argument("--require-ready",action="store_true");a=p.parse_args()
    report=inspect(studio.episode_folder(a.episode))
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);produce.write_json(a.out,report)
    print(json.dumps(report,indent=2))
    if a.require_ready and report["status"]!="ready-for-cinematic-candidate":raise SystemExit(2)
