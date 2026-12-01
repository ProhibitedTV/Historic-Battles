"""Fixed-camera, fixed-weather comparison of procedural and pinned photographic sky."""
import argparse,math
from pathlib import Path
import studio,produce,production_quality as quality,historical_weather as hw,source_skies
def validate_sky(native,source,profile):
    energy=profile["render"]["sky_energy"]*(.28 if source else 1.)
    if native.get("mode")!=("panorama" if source else "procedural") or native.get("ambient") is not True or native.get("reflections") is not True or native.get("sky_rotation")!=[0,0,0]:raise ValueError("Missing final native sky")
    if abs(native.get("energy",-1)-energy)>.001:raise ValueError("Sky radiance mismatch")
    if source:
        if native.get("dimensions")!=[4096,2048] or native.get("sha256")!=source_skies.PINS["overcast_soil_puresky"] or source["sha256"]!=native["sha256"]:raise ValueError("Native panorama identity mismatch")
    elif native.get("sha256")!="" or native.get("dimensions")!=[]:raise ValueError("Procedural sky identity mismatch")
def compare(baseline,candidate,frames=12,width=1920,height=1080):
    b,c=[studio.read(p/"acceptance.json") for p in (baseline,candidate)]
    keys=("source_sha256","bounds","resolution","frames","view_preset","forest_candidate","material_candidate","context_terrain","photographic_comparison","botanical_diversity","grove_distribution","historical_weather","composition")
    if any(b.get(k)!=c.get(k) for k in keys):raise ValueError("Changed woodland comparison")
    if b.get("historical_sky_source") or not c.get("historical_sky_source"):raise ValueError("Unmatched sky sources")
    for folder,r in ((baseline,b),(candidate,c)):
        quality.validate(r,folder/"survey-study.mp4",frames,width,height,photographic_review=True,diversity_review=True,grove_review=True,weather_review=True,sky_review=True)
        hw.validate_native(r["historical_weather"],r["historical_weather_native"],panorama=folder==candidate)
        validate_sky(r["historical_sky"],r["historical_sky_source"],r["historical_weather"])
    for key in ("sun_vector","sun_energy","sun_angular_distance","wetness","fog_density","puddles","rain_instances"):
        if b["historical_weather_native"][key]!=c["historical_weather_native"][key]:raise ValueError("Changed weather control "+key)
    if any(b["historical_sky"][k]!=c["historical_sky"][k] for k in ("tonemap_exposure","fog_density","sky_rotation")):raise ValueError("Changed exposure or weather")
    from PIL import Image
    import numpy as np
    def pixels(p):
        with Image.open(p/"first.png") as im:return np.asarray(im.convert("RGB"),dtype=np.float32)/255
    a,z=pixels(baseline),pixels(candidate)
    l=z@np.array([.2126,.7152,.0722]);med=float(np.median(l));clipped=float(np.mean(l>.95));delta=float(np.mean(abs(a-z)))
    result={"status":"matched-photographic-sky-candidate","median_luma":med,"highlight_fraction":clipped,"mean_rgb_delta":delta,"source":c["historical_sky_source"],"native":c["historical_sky"],"baseline_sha256":b["video_sha256"],"candidate_sha256":c["video_sha256"],"visual_approved":False,"production_approved":False}
    produce.write_json(candidate/"sky-review.json",result)
    if not .10<=med<=.65 or clipped>.05 or delta<.01:raise ValueError("Photographic sky needs exposure review")
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("baseline",type=Path);p.add_argument("candidate",type=Path);a=p.parse_args();print(compare(a.baseline,a.candidate))
