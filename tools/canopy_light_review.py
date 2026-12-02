"""Matched canopy comparison. Technical acceptance never implies artistic approval."""
import argparse
from pathlib import Path
import studio,produce,production_quality as quality

def validate_native(r):
    expected={"ambient":.86,"angular_distance_deg":1.15,"ssao_intensity":1.35,"ssil_radius":2.4,"sun_energy":1.0,"exposure":1.0,"fog_density":.0045}
    if r.get("policy")!="canopy-light-v1" or r.get("sky_unchanged") is not True or r.get("visual_approved") is not False:raise ValueError("Missing canopy isolation witness")
    if any(abs(r.get(k,-100)-v)>.001 for k,v in expected.items()):raise ValueError("Unexpected canopy light parameters")
    b=r.get("before",{})
    if any(abs(b.get(k,-100)-v)>.001 for k,v in {"ambient":1.15,"angular_distance_deg":3.5,"ssao_intensity":1.6,"ssil_radius":3.0}.items()):raise ValueError("Unexpected canopy control")

def compare(control,candidate):
    import numpy as np
    from PIL import Image
    a,b=[studio.read(folder/"acceptance.json") for folder in (control,candidate)]
    if a.get("canopy_light") is not None:raise ValueError("Expected unchanged control")
    validate_native(b.get("canopy_light") or {})
    keys=("source_sha256","bounds","resolution","frames","view_preset","forest_candidate","material_candidate","context_terrain","composition","tree_batches","understory","distant_forest","ground_contact","atmosphere","woodland_light","photographic_comparison","botanical_diversity","grove_distribution")
    if any(a.get(k)!=b.get(k) for k in keys):raise ValueError("Unmatched canopy study")
    w,h=a["resolution"];frames=a["frames"]
    for folder,record,experimental in ((control,a,False),(candidate,b,True)):
        quality.validate(record,folder/"survey-study.mp4",frames,w,h,canopy_review=experimental)
    def pixels(folder):
        with Image.open(folder/"first.png") as im:
            rgb=np.asarray(im.convert("RGB"),dtype=np.float32)/255.
        return rgb@np.array([.2126,.7152,.0722],dtype=np.float32)
    x,y=pixels(control),pixels(candidate)
    # Fixed central and lower image region; no semantic shadow segmentation claim.
    x=x[h//3:];y=y[h//3:]
    mask=(x>.035)&(x<.22)
    if int(mask.sum())<1000:raise ValueError("Insufficient control shadow samples")
    def stats(v):
        return {"p10":float(np.percentile(v,10)),"p50":float(np.percentile(v,50)),"p90":float(np.percentile(v,90)),"near_black_fraction":float(np.mean(v<.02)),"highlight_fraction":float(np.mean(v>.95))}
    before,after=stats(x),stats(y)
    result={"status":"matched-canopy-candidate","control_sha256":a["video_sha256"],"candidate_sha256":b["video_sha256"],"control":before,"candidate":after,"fixed_shadow_delta":float(np.median((y-x)[mask])),"mean_absolute_delta":float(np.mean(np.abs(y-x))),"shadow_samples":int(mask.sum()),"visual_approved":False,"production_approved":False}
    produce.write_json(candidate/"canopy-review.json",result)
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("control",type=Path);p.add_argument("candidate",type=Path);a=p.parse_args();print(compare(a.control,a.candidate))
