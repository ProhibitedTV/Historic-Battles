"""Validate isolated cinematic47 candidate without promoting it to production."""
from pathlib import Path
import studio,render_finish,frame_audit,produce

def exposure_pixels(path):
    from PIL import Image
    import numpy as np
    with Image.open(path) as im:
        a=np.asarray(im.convert("RGB"),dtype=np.float32)/255.0
    luma=a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
    return {"median":float(np.median(luma)),"p95":float(np.quantile(luma,.95)),"highlights_fraction":float(np.mean(luma>=.95)),"shadows_fraction":float(np.mean(luma<=.03))}

def require_portrait_exposure(rows):
    if not rows or any(not .10<=r["median"]<=.68 or r["highlights_fraction"]>.05 or r["shadows_fraction"]>.25 for r in rows):raise ValueError("Physical portrait exposure outside review envelope")
def verify(folder,frames,width,height,portrait):
    r=studio.read(folder/"acceptance.json");l=r.get("cinematic47") or {};finish=r.get("render_finishing") or {}
    if r.get("frames")!=frames or r.get("resolution")!=[width,height] or r.get("video_sha256")!=studio.digest(folder/"survey-study.mp4"):raise ValueError("Lighting candidate video mismatch")
    if not str(l.get("engine","")).startswith("4.7.2") or l.get("sdfgi") is not True or l.get("occlusion") is not True or l.get("cascades")!=4 or l.get("cell_m")!=.25 or l.get("fog_volumes")!=3 or l.get("probe_update_once") is not True or l.get("physical_exposure") is not True or l.get("area_light") is not portrait or l.get("sun_lux")!=45000:raise ValueError("Incomplete native lighting witness")
    if finish.get("warmup_discarded")!=64 or finish.get("crf")!=render_finish.CRF or finish.get("color")!=render_finish.COLOR:raise ValueError("Missing candidate finishing")
    render_finish.validate_runtime(finish["runtime"],64)
    frame_audit.validate(r["frame_audit"],folder/"survey-study.mp4",frames)
    exposure=None
    if portrait:
        if l.get("exposure_policy")!="calibrated-portrait-v2" or abs(l["aperture"]-8)>.001 or l["iso"]!=100 or l["shutter_denominator"]!=180:raise ValueError("Obsolete portrait exposure calibration")
        exposure=[exposure_pixels(folder/n) for n in ("first.png","last.png")]
        print("PORTRAIT_EXPOSURE_PIXELS",exposure,flush=True)
        require_portrait_exposure(exposure)
    result={"exposure_pixels":exposure,"status":"native-cinematic47-candidate","lighting":l,"visual_approved":False,"publication_approved":False,"video_sha256":r["video_sha256"]}
    produce.write_json(folder/"lighting-review.json",result)
    return result

def compare(baseline,candidate):
    """Matched input and duration comparison; never auto-select on luminance."""
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    keys=("source_sha256","bounds","resolution","frames","view_preset","character_candidate","forest_candidate","material_candidate","context_terrain")
    if any(b.get(k)!=c.get(k) for k in keys):raise ValueError("Lighting comparison inputs differ")
    if b.get("cinematic47") is not None or not c.get("cinematic47"):raise ValueError("Expected baseline and experimental lighting")
    for r,folder in ((b,baseline),(c,candidate)):
        if studio.digest(folder/"survey-study.mp4")!=r["video_sha256"]:raise ValueError("Comparison clip changed")
    receipt={"status":"matched-input-lighting-comparison","baseline_video_sha256":b["video_sha256"],"candidate_video_sha256":c["video_sha256"],"frames":c["frames"],"resolution":c["resolution"],"baseline_first":b["first"],"baseline_last":b["last"],"candidate_first":c["first"],"candidate_last":c["last"],"baseline_audit":b["frame_audit"],"candidate_audit":c["frame_audit"],"baseline_composition":b.get("composition"),"candidate_composition":c.get("composition"),"visual_approved":False,"note":"Matched source, character, camera preset and editorial duration. Physical focal length, exposure and temporal warmup differ by design."}
    produce.write_json(candidate/"matched-comparison.json",receipt)
    return receipt
