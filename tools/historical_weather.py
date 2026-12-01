"""Source-attributed historical weather; review candidates, not exact meteorology."""
import math
import studio,produce,production_quality as quality
PATH=studio.ROOT/"battles/rome/009-teutoburg-forest/research/atmosphere.json"
def load(name):
    r=studio.read(PATH)
    if name not in r["profiles"]:raise ValueError("Uncommissioned weather profile")
    return {"id":name,"source_sha256":studio.digest(PATH),"render":r["profiles"][name],"historical_approved":False}
def validate_native(profile,native,*,panorama=False):
    expected="" if panorama else "res://historical_overcast.gdshader"
    if native.get("sky_shader")!=expected or (panorama and native.get("sky_mode")!="panorama") or native.get("sky_ambient") is not True:raise ValueError("Missing weather sky/radiance")
    for k,v in profile["render"].items():
        if not isinstance(native.get(k),(float,int)) or not math.isfinite(native[k]) or abs(native[k]-v)>0.001:raise ValueError("Weather parameter differs: "+k)
    if abs(native.get("leaf_wetness",-1)-profile["render"]["wetness"])>.001:raise ValueError("Missing wet foliage")
    p=profile["render"];e=math.radians(p["solar_elevation"]);a=math.radians(p["solar_azimuth"])
    expected=[math.sin(a)*math.cos(e),math.sin(e),-math.cos(a)*math.cos(e)]
    if len(native.get("sun_vector",[]))!=3 or any(not math.isfinite(x) or abs(x-y)>.001 for x,y in zip(native["sun_vector"],expected)):raise ValueError("Solar orientation mismatch")
    storm=profile["id"]=="storm"
    if native.get("visible_rain") is not storm or native.get("rain_instances")!=(3200 if storm else 0):raise ValueError("Native precipitation inventory mismatch")
    pools=native.get("puddles") or {}
    if type(pools.get("count")) is not int or not 0<=pools["count"]<=48 or pools.get("rim_samples")!=16*pools["count"]:raise ValueError("Invalid surveyed puddle inventory")
    if pools["count"] and pools.get("minimum_rim_clearance_m",0)<.0049:raise ValueError("Puddle rim not contained")
def compare(baseline,candidate,name,frames=24,width=3840,height=2160):
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    if b.get("historical_sky") or c.get("historical_sky"):raise ValueError("Use separate matched sky review")
    if b.get("historical_bounce") or c.get("historical_bounce"):raise ValueError("Use separate matched bounce review")
    for folder,r in ((baseline,b),(candidate,c)):
        quality.validate(r,folder/"survey-study.mp4",frames,width,height,photographic_review=True,diversity_review=True,grove_review=True,weather_review=folder==candidate)
    keys=("source_sha256","bounds","resolution","frames","view_preset","forest_candidate","material_candidate","context_terrain","photographic_comparison","botanical_diversity","grove_distribution","character_candidate")
    if any(b.get(k)!=c.get(k) for k in keys) or b.get("historical_weather") is not None:raise ValueError("Unmatched weather study")
    p=load(name)
    if c.get("historical_weather")!=p:raise ValueError("Changed weather commission")
    validate_native(p,c["historical_weather_native"])
    from PIL import Image
    import numpy as np
    def pixels(folder):
        with Image.open(folder/"first.png") as im:return np.asarray(im.convert("RGB").resize((160,90)),dtype=np.float32)
    delta=float(np.mean(np.abs(pixels(baseline)-pixels(candidate))))
    if delta<1.0:raise ValueError("Weather did not produce a meaningful matched pixel difference")
    if c.get("character_candidate") and not c["historical_weather_native"].get("character_materials"):raise ValueError("Missing wet character material evidence")
    result={"first_frame_mean_rgb_delta":delta,"status":"matched-historical-weather-candidate","profile":p,"baseline_sha256":b["video_sha256"],"candidate_sha256":c["video_sha256"],"native":c["historical_weather_native"],"visual_approved":False,"historical_approved":False,"publication_approved":False}
    produce.write_json(candidate/"historical-weather-review.json",result)
    return result
