"""Matched native review of irregular tree mesh architecture; no artistic promotion."""
import argparse,json
from pathlib import Path
import studio,production_quality as q
def compare(base,candidate,out):
    a,b=[studio.read(p/"acceptance.json") for p in (base,candidate)]
    for r,p,experimental in ((a,base,False),(b,candidate,True)):
        q.validate(r,p/"survey-study.mp4",12,1920,1080,tree_review=experimental)
    for k in ("source_sha256","bounds","view_preset","resolution","material_candidate","tree_instances","ground_detail_counts"):
        if a[k]!=b[k]:raise ValueError("Unmatched comparison: "+k)
    if a["composition"]!=b["composition"]:raise ValueError("Camera changed")
    old,new=[r["forest_candidate"]["trees"] for r in (a,b)]
    if len(old)!=len(new) or any(x["triangles"]!=y["triangles"] or x["leaf_count"]!=y["leaf_count"] or x["sha256"]==y["sha256"] for x,y in zip(old,new)):
        raise ValueError("Tree budget or source witness changed")
    result={"baseline_sha256":a["video_sha256"],"candidate_sha256":b["video_sha256"],
            "baseline_contrast":a["frame_audit"]["min_luma_stddev"],"candidate_contrast":b["frame_audit"]["min_luma_stddev"],
            "triangles_per_variant":[x["triangles"] for x in new],"historical_approved":False,"visual_approved":False}
    out.write_text(json.dumps(result,indent=2)+"\n");return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("base",type=Path);p.add_argument("candidate",type=Path);p.add_argument("out",type=Path);a=p.parse_args();print(compare(a.base,a.candidate,a.out))
