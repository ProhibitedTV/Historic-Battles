"""Matched botanical candidate acceptance; never promote it implicitly."""
import studio,produce,production_quality as quality
EXPECTED={"shrub_04":(40,1,1093080),"shrub_03":(160,4,331480),"grass_medium_02":(480,5,752832)}
def compare(baseline,candidate,sources,frames=24,width=3840,height=2160):
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    quality.validate(b,baseline/"survey-study.mp4",frames,width,height)
    quality.validate(c,candidate/"survey-study.mp4",frames,width,height,diversity_review=True)
    keys=("source_sha256","bounds","resolution","frames","view_preset","character_candidate","forest_candidate","material_candidate","context_terrain","botanical_source","cinematic47","photographic_comparison")
    if any(k not in b or k not in c or b[k]!=c[k] for k in keys):raise ValueError("Unmatched botanical comparison")
    if c["botanical_diversity"]!=sources:raise ValueError("Changed botanical source receipt")
    rows=c["botanical_diversity_native"]
    if len(rows)!=3 or set(x["asset"] for x in rows)!=set(EXPECTED):raise ValueError("Missing botanical family")
    for row in rows:
        n,v,t=EXPECTED[row["asset"]]
        if (row["instances"],row["variants"],row["triangles"])!=(n,v,t) or row.get("camera_corridor_allocated")!=n//2 or row["cell_m"]!=16 or not 0<row["batches"]<=n or not 0<=row["root_error_m"]<=.001:raise ValueError("Native botanical budget mismatch")
    result={"status":"matched-botanical-diversity","baseline_sha256":b["video_sha256"],"candidate_sha256":c["video_sha256"],"native":rows,"visual_approved":False,"publication_approved":False}
    produce.write_json(candidate/"diversity-review.json",result)
    return result
