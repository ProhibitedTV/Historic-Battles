"""Isolate SDFGI occlusion at fixed 0.65 energy using sealed previous controls."""
import argparse
from pathlib import Path
import studio,produce,production_quality as quality,historical_weather as hw
PINS={"off":{"acceptance.json":"4d1340d0c432e285cd93881246728c5ab9399a4171d835907ace794f4f4a58ab","first.png":"69996e529c1cf8ab3000905730e2f1687ee9f9195d153aabb5563fea52178844","survey-study.mp4":"acc461bc7e4c7005a1c9e1cab57d00e9594207346b8d97f27e9d8b03d857c650"},"on":{"acceptance.json":"be93bdafc2fcc060dbad469284d4898fe0b72435cfb79695388c9a973218f665","first.png":"b2a2fdbc623134a92fc2be7268e2d83927a992509089e2f8b5a75e5b53f7868c","survey-study.mp4":"8572b7ea22f37c53df2267e545a1752326d8c5ffd93db3687a11f818cc140024"}}
def compare(controls,candidate):
    for mode,pins in PINS.items():
        for name,digest in pins.items():
            if studio.digest(controls/mode/name)!=digest:raise ValueError("Changed sealed GI control")
    folders=(controls/"off",controls/"on",candidate)
    rows=[studio.read(p/"acceptance.json") for p in folders]
    keys=("source_sha256","bounds","resolution","frames","view_preset","forest_candidate","material_candidate","context_terrain","photographic_comparison","botanical_diversity","grove_distribution","historical_weather","historical_weather_native","composition")
    for p,row,enabled,occlusion in zip(folders,rows,(False,True,True),(True,True,False)):
        quality.validate(row,p/"survey-study.mp4",12,1920,1080,photographic_review=True,diversity_review=True,grove_review=True,weather_review=True,bounce_review=True)
        hw.validate_native(row["historical_weather"],row["historical_weather_native"])
        if any(row.get(k)!=rows[0].get(k) for k in keys):raise ValueError("Unmatched GI input")
        native=row["historical_bounce"]
        if native["enabled"] is not enabled or native["occlusion"] is not occlusion or abs(native["energy"]-.65)>.001:raise ValueError("Changed diagnostic settings")
        if {k:v for k,v in native.items() if k not in ("enabled","occlusion")}!={k:v for k,v in rows[0]["historical_bounce"].items() if k not in ("enabled","occlusion")}:raise ValueError("Changed lighting controls")
    from PIL import Image
    import numpy as np
    rgb=[np.asarray(Image.open(p/"first.png").convert("RGB"),dtype=np.float32)/255 for p in folders]
    a,b,c=[x@np.array([.2126,.7152,.0722],dtype=np.float32) for x in rgb]
    mask=(a>.035)&(a<.22);mask[:360]=False
    if mask.sum()<1000:raise ValueError("Insufficient shadow population")
    result={"status":"occlusion-diagnostic-only","source_control_artifact":15540337144,"scene_medians":[float(np.median(x)) for x in (a,b,c)],"shadow_samples":int(mask.sum()),"shadow_median_delta_vs_off":float(np.median((c-a)[mask])),"shadow_median_delta_vs_occluded":float(np.median((c-b)[mask])),"highlight_fraction":float(np.mean(c>.95)),"visual_approved":False,"production_approved":False}
    produce.write_json(candidate/"occlusion-review.json",result)
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("controls",type=Path);p.add_argument("candidate",type=Path);a=p.parse_args();print(compare(a.controls,a.candidate))
