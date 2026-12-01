"""Validate isolated cinematic47 candidate without promoting it to production."""
from pathlib import Path
import studio,render_finish,frame_audit,produce
def verify(folder,frames,width,height,portrait):
    r=studio.read(folder/"acceptance.json");l=r.get("cinematic47") or {};finish=r.get("render_finishing") or {}
    if r.get("frames")!=frames or r.get("resolution")!=[width,height] or r.get("video_sha256")!=studio.digest(folder/"survey-study.mp4"):raise ValueError("Lighting candidate video mismatch")
    if not str(l.get("engine","")).startswith("4.7.2") or l.get("sdfgi") is not True or l.get("occlusion") is not True or l.get("cascades")!=4 or l.get("cell_m")!=.25 or l.get("fog_volumes")!=3 or l.get("probe_update_once") is not True or l.get("physical_exposure") is not True or l.get("area_light") is not portrait or l.get("sun_lux")!=45000:raise ValueError("Incomplete native lighting witness")
    if finish.get("warmup_discarded")!=64 or finish.get("crf")!=render_finish.CRF or finish.get("color")!=render_finish.COLOR:raise ValueError("Missing candidate finishing")
    render_finish.validate_runtime(finish["runtime"],64)
    frame_audit.validate(r["frame_audit"],folder/"survey-study.mp4",frames)
    result={"status":"native-cinematic47-candidate","lighting":l,"visual_approved":False,"publication_approved":False,"video_sha256":r["video_sha256"]}
    produce.write_json(folder/"lighting-review.json",result)
    return result
