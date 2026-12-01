"""Matched woodland GI comparison: fixed historical sky, camera, exposure and direct light."""
import argparse
from pathlib import Path
import studio,produce,production_quality as quality,historical_weather as hw
def compare(off,on,frames=12,width=1920,height=1080):
    b,c=[studio.read(x/"acceptance.json") for x in (off,on)]
    keys=("source_sha256","bounds","resolution","frames","view_preset","forest_candidate","material_candidate","context_terrain","photographic_comparison","botanical_diversity","grove_distribution","historical_weather","historical_weather_native","composition")
    if any(b.get(k)!=c.get(k) for k in keys):raise ValueError("Unmatched historical GI input")
    if not b.get("historical_weather"):raise ValueError("Missing fixed historical sky")
    for folder,r,enabled in ((off,b,False),(on,c,True)):
        quality.validate(r,folder/"survey-study.mp4",frames,width,height,photographic_review=True,diversity_review=True,grove_review=True,weather_review=True,bounce_review=True)
        hw.validate_native(r["historical_weather"],r["historical_weather_native"])
        l=r.get("historical_bounce") or {}
        if l.get("enabled") is not enabled or l.get("occlusion") is not True or l.get("sky_read") is not True or abs(l.get("energy",0)-.65)>.001:raise ValueError("Missing calibrated native GI")
    if {k:v for k,v in b["historical_bounce"].items() if k!="enabled"}!={k:v for k,v in c["historical_bounce"].items() if k!="enabled"}:raise ValueError("Changed light inputs")
    from PIL import Image
    import numpy as np
    def pixels(folder):
        with Image.open(folder/"first.png") as im:
            a=np.asarray(im.convert("RGB"),dtype=np.float32)/255
        return a@np.array([.2126,.7152,.0722],dtype=np.float32)
    a,z=pixels(off),pixels(on)
    # Fixed shadow population from the GI-off frame, excluding near-black and sky.
    mask=(a>.035)&(a<.22)
    mask[:height//3]=False
    if np.count_nonzero(mask)<1000:raise ValueError("Insufficient shadow samples")
    delta=float(np.median((z-a)[mask]));mean=float(np.mean(np.abs(z-a)))
    clipping=float(np.mean(z>.95))
    accepted=delta>.002 and mean>.002 and clipping<=.05
    result={"status":"matched-historical-woodland-bounce-candidate" if accepted else "rejected-historical-woodland-bounce-candidate","photometric_gate_passed":accepted,"shadow_samples":int(np.count_nonzero(mask)),"shadow_median_gain":delta,"mean_luma_delta":mean,"highlight_fraction":clipping,"off_sha256":b["video_sha256"],"on_sha256":c["video_sha256"],"native":c["historical_bounce"],"visual_approved":False,"production_approved":False}
    produce.write_json(on/"bounce-review.json",result)
    if not accepted:raise ValueError(f"Unacceptable woodland bounce: {delta}, {mean}, {clipping}")
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("off",type=Path);p.add_argument("on",type=Path);a=p.parse_args();print(compare(a.off,a.on))
