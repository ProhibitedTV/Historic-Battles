"""Rank actual missing film dependencies, not speculative percentage completion."""
import argparse,json
from collections import defaultdict
from pathlib import Path
import film_readiness,studio,produce

def prioritize(report):
    requirements=defaultdict(list)
    shots=[]
    for shot in report["shots"]:
        if shot["ready_for_candidate"]:
            continue
        for asset in set(shot["missing_assets"]):
            requirements[asset].append(shot)
        shots.append({"id":shot["id"],"seconds":shot["planned_seconds"],
                      "missing_assets":sorted(shot["missing_assets"]),
                      "blockers":shot["blockers"],
                      "nonasset_blockers":[b for b in shot["blockers"] if b!="missing-approved-asset-bindings"]})
    assets=[]
    for name,rows in requirements.items():
        sole=[r for r in rows if len(r["missing_assets"])==1]
        immediately_ready=[r for r in sole if r["blockers"]==["missing-approved-asset-bindings"]]
        assets.append({"requirement":name,"dependent_shots":sorted(r["id"] for r in rows),
                       "dependent_seconds":sum(r["planned_seconds"] for r in rows),
                       "sole_missing_asset_seconds":sum(r["planned_seconds"] for r in sole),
                       "potential_candidate_ready_seconds":sum(r["planned_seconds"] for r in immediately_ready)})
    assets.sort(key=lambda a:(-a["potential_candidate_ready_seconds"],-a["sole_missing_asset_seconds"],-a["dependent_seconds"],a["requirement"]))
    shots.sort(key=lambda s:(len(s["missing_assets"])+len(s["nonasset_blockers"]),-s["seconds"],s["id"]))
    return {"episode":report["episode"],"storyboard_sha256":report["storyboard_sha256"],
            "episode_sha256":report["episode_sha256"],"manifest_sha256":report["manifest_sha256"],
            "planned_shots":report["planned_shots"],"target_seconds":report["target_seconds"],
            "ready_candidate_shots":report["ready_candidate_shots"],"ready_candidate_seconds":report["ready_candidate_seconds"],
            "asset_queue":assets,"shot_queue":shots,"publication_approved":False,
            "note":"Dependent seconds overlap and must never be summed as progress. Potential readiness is conditional on a verified approved binding; native audiovisual, rights and historical review remain separate. No assets, scenes or approvals created."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode");p.add_argument("--out",type=Path);a=p.parse_args()
    report=prioritize(film_readiness.inspect(studio.episode_folder(a.episode)))
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);produce.write_json(a.out,report)
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
