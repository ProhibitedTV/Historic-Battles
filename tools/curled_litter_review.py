"""Exact control/candidate native comparison, without artistic approval."""
import argparse,json
from pathlib import Path
import studio,production_quality as quality

def compare(control,candidate,out):
    a,b=[studio.read(p/"acceptance.json") for p in (control,candidate)]
    for r,p in ((a,control),(b,candidate)):
        quality.validate(r,p/"survey-study.mp4",12,1920,1080,photographic_review=True)
    for key in ("source_sha256","bounds","view_preset","composition","forest_candidate",
                "material_candidate","ground_detail_counts","photographic_comparison"):
        if a[key]!=b[key]:raise ValueError("Unmatched control: "+key)
    x,y=a["understory"],b["understory"]
    if x["distribution_policy"]!="organic-floor-v5" or y["distribution_policy"]!="organic-floor-v6":
        raise ValueError("Unexpected geometry versions")
    if x["counts"]!=y["counts"] or x["triangles"][:3]!=y["triangles"][:3] or (x["triangles"][3],y["triangles"][3])!=(470400,940800):
        raise ValueError("Unexpected geometry budget")
    result={"control_revision":"e1888dec5b6969950e053e064d72a2429b738cfe",
            "control_sha256":a["video_sha256"],"candidate_sha256":b["video_sha256"],
            "control_gap_m":x["max_leaf_gap_m"],"candidate_gap_m":y["max_leaf_gap_m"],
            "control_contrast":a["frame_audit"]["min_luma_stddev"],"candidate_contrast":b["frame_audit"]["min_luma_stddev"],
            "litter_triangles":[x["triangles"][3],y["triangles"][3]],"visual_approved":False,"historical_approved":False}
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("control",type=Path);p.add_argument("candidate",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();print(compare(a.control,a.candidate,a.out))
