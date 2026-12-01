"""Report the gap between the authored film storyboard and runnable cinematic scene inventory."""
import argparse,json
from pathlib import Path
import studio,produce,storyboard

def inspect(folder):
    plan=studio.read(folder/"research"/"film-storyboard.json")
    report=storyboard.validate(plan,folder.name)
    data=studio.read(folder/"episode.json")
    entries=studio.catalog(folder)
    active={s["id"]:s for s in data["shots"]}
    planned=[s for c in plan["chapters"] for s in c["shots"]]
    rows=[]
    for shot in planned:
        actual=active.get(shot["id"],{})
        scene=actual.get("scene")
        scene_ok=bool(scene and scene in entries and entries[scene][1]["role"]=="scene")
        narration_ok=bool(actual and (actual.get("audio_mode")=="ambient" or actual.get("text","").strip()))
        rows.append({"id":shot["id"],"scene":scene,"scene_ready":scene_ok,"narration_ready":narration_ok,
            "planned_assets":shot["required_assets"],"evidence_label":shot["evidence_label"]})
    # A role inventory is a coarse gate, not proof of visual or historical quality.
    roles={row["role"] for _,row in entries.values()}
    missing_roles=sorted({"character","terrain","vegetation","material","prop","sound"}-roles)
    ready=all(r["scene_ready"] and r["narration_ready"] for r in rows) and not missing_roles and set(active)=={s["id"] for s in planned}
    goal=studio.read(folder/"art"/"cast.json").get("population_goal")
    return {"population_goal":goal,"episode":folder.name,"status":"ready-for-cinematic-candidate" if ready else "blocked-full-film",
            "planned_shots":len(rows),"ready_scenes":sum(r["scene_ready"] for r in rows),"ready_narration":sum(r["narration_ready"] for r in rows),
            "active_episode_shots":len(active),"catalog_files":len(entries),"missing_roles":missing_roles,
            "target_seconds":report["target_seconds"],"shots":rows,"publication_approved":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path);p.add_argument("--require-ready",action="store_true");a=p.parse_args()
    report=inspect(studio.episode_folder(a.episode))
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);produce.write_json(a.out,report)
    print(json.dumps(report,indent=2))
    if a.require_ready and report["status"]!="ready-for-cinematic-candidate":raise SystemExit(2)
