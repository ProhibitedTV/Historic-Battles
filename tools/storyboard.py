"""Validate episode storyboard and emit an editorial shot ledger, separate from rendering."""
import argparse,json,math
from pathlib import Path
import studio,produce
KINDS={"survey-overview","context-map","portrait","material-study","generic-life","environment","reflection","conflict-impression"}
MOTIONS={"camera-only","idle","walk"}
def validate(data,ident):
    if data["schema"]!=1 or data["episode"]!=ident or data["status"]!="editorial-draft":raise ValueError("Invalid storyboard")
    sources={r["id"] for r in data["sources"]}
    if not sources or len(sources)!=len(data["sources"]) or not data["historical_clock"].strip():raise ValueError("Missing evidence or time caveat")
    presets=data["light_presets"]
    for name,p in presets.items():
        studio.slug(name)
        if not 0<=p["sun_elevation"]<=90 or not 0<=p["sun_azimuth"]<360 or not 0<=p["energy"]<=4 or not 0<=p["fog"]<=0.1:raise ValueError("Invalid lighting preset")
    delivery=data["delivery"]
    if delivery["world_unit_m"]!=1 or delivery["fps"]!=30 or delivery["width"]!=3840 or delivery["height"]!=2160:raise ValueError("Unexpected delivery scale")
    seen=set();chapters=set()
    for chapter in data["chapters"]:
        ident=studio.slug(chapter["id"])
        if ident in chapters or type(chapter["target_seconds"]) is not int or chapter["target_seconds"]<15 or not chapter["shots"]:raise ValueError("Invalid chapter")
        chapters.add(ident)
        if sum(s["seconds"] for s in chapter["shots"])!=chapter["target_seconds"]:raise ValueError("Chapter shot durations do not reconcile")
        for shot in chapter["shots"]:
            ident=studio.slug(shot["id"])
            if ident in seen or shot["kind"] not in KINDS or shot["motion"] not in MOTIONS or shot["lighting"] not in presets:raise ValueError("Invalid shot")
            if shot["motion"]=="walk" and shot["kind"]!="generic-life":raise ValueError("Walking reserved for generic life illustrations")
            if not shot["sources"] or not set(shot["sources"])<=sources or not shot["text"].strip():raise ValueError("Missing shot evidence")
            if type(shot["seconds"]) is not int or not 1<=shot["seconds"]<=120:raise ValueError("Invalid shot duration")
            if not shot["framing"].strip() or not shot["scale_reference"].strip() or not shot["evidence_label"].strip() or not shot["required_assets"]:raise ValueError("Missing production metadata")
            for asset in shot["required_assets"]:studio.slug(asset)
            lens=shot["lens_mm_equivalent"]
            if lens is not None and not 18<=lens<=200:raise ValueError("Invalid framing lens")
            if data.get("format")=="immersive-reconstruction" and shot.get("audio_mode") not in {"ambient","sparse","narrated"}:raise ValueError("Missing audio treatment")
            if shot["kind"]=="conflict-impression" and (shot["motion"]!="camera-only" or "Illustrative" not in shot["evidence_label"]):raise ValueError("Conflict impression must remain illustrative and non-specific")
            seen.add(ident)
    total=sum(c["target_seconds"] for c in data["chapters"])
    if total*delivery["fps"]!=delivery["frame_budget"]:raise ValueError("Frame budget mismatch")
    if not chapters:raise ValueError("Empty film")
    return {"runtime_policy":"evidence-led-no-total-runtime-cap","frames":delivery["frame_budget"],"chapters":len(chapters),"shots":len(seen),"target_seconds":sum(c["target_seconds"] for c in data["chapters"]),"historical_timing_verified":False}
def export(folder,out,film=False):
    path=folder/"research"/("film-storyboard.json" if film else "storyboard.json");data=studio.read(path)
    report=validate(data,folder.name)
    out.mkdir(parents=True,exist_ok=True)
    cursor=0;timeline=[]
    for chapter in data["chapters"]:
        for shot in chapter["shots"]:
            end=cursor+shot["seconds"]*data["delivery"]["fps"]
            timeline.append({"chapter":chapter["id"],"shot":shot["id"],"start_frame":cursor,"end_frame_exclusive":end,"status":"planned"})
            cursor=end
    produce.write_json(out/"storyboard-ledger.json",{"timeline":timeline,"delivery":data["delivery"],**report,"storyboard_sha256":studio.digest(path),"chapters":data["chapters"],"light_presets":data["light_presets"],"status":"editorial-draft"})
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);p.add_argument("--film",action="store_true");a=p.parse_args();print(json.dumps(export(studio.episode_folder(a.episode),a.out.resolve()/a.episode/("film" if a.film else "documentary"),a.film)))
