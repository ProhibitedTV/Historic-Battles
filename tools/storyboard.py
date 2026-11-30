"""Validate episode storyboard and emit an editorial shot ledger, separate from rendering."""
import argparse,json,math
from pathlib import Path
import studio,produce
KINDS={"survey-overview","context-map","portrait","material-study","generic-life","environment","reflection"}
MOTIONS={"camera-only","idle","walk"}
def validate(data,ident):
    if data["schema"]!=1 or data["episode"]!=ident or data["status"]!="editorial-draft":raise ValueError("Invalid storyboard")
    sources={r["id"] for r in data["sources"]}
    if not sources or len(sources)!=len(data["sources"]) or not data["historical_clock"].strip():raise ValueError("Missing evidence or time caveat")
    presets=data["light_presets"]
    for name,p in presets.items():
        studio.slug(name)
        if not 0<=p["sun_elevation"]<=90 or not 0<=p["sun_azimuth"]<360 or not 0<=p["energy"]<=4 or not 0<=p["fog"]<=0.1:raise ValueError("Invalid lighting preset")
    seen=set();chapters=set()
    for chapter in data["chapters"]:
        ident=studio.slug(chapter["id"])
        if ident in chapters or not 15<=chapter["target_seconds"]<=600 or not chapter["shots"]:raise ValueError("Invalid chapter")
        chapters.add(ident)
        for shot in chapter["shots"]:
            ident=studio.slug(shot["id"])
            if ident in seen or shot["kind"] not in KINDS or shot["motion"] not in MOTIONS or shot["lighting"] not in presets:raise ValueError("Invalid shot")
            if shot["motion"]=="walk" and shot["kind"]!="generic-life":raise ValueError("Walking reserved for generic life illustrations")
            if not shot["sources"] or not set(shot["sources"])<=sources or not shot["text"].strip():raise ValueError("Missing shot evidence")
            seen.add(ident)
    return {"chapters":len(chapters),"shots":len(seen),"target_seconds":sum(c["target_seconds"] for c in data["chapters"]),"historical_timing_verified":False}
def export(folder,out):
    path=folder/"research"/"storyboard.json";data=studio.read(path)
    report=validate(data,folder.name)
    out.mkdir(parents=True,exist_ok=True)
    produce.write_json(out/"storyboard-ledger.json",{**report,"storyboard_sha256":studio.digest(path),"chapters":data["chapters"],"light_presets":data["light_presets"],"status":"editorial-draft"})
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);a=p.parse_args();print(json.dumps(export(studio.episode_folder(a.episode),a.out.resolve()/a.episode)))
