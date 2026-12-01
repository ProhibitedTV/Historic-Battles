"""Require matched native inventory for the combined visual candidate."""
import studio,produce,production_quality as quality
def compare(baseline,candidate,scans,plants,frames=24,width=3840,height=2160):
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    quality.validate(b,baseline/"survey-study.mp4",frames,width,height)
    quality.validate(c,candidate/"survey-study.mp4",frames,width,height,photographic_review=True,diversity_review=True,grove_review=True)
    keys=("source_sha256","bounds","resolution","frames","view_preset","character_candidate","forest_candidate","material_candidate","context_terrain","botanical_source","cinematic47")
    if any(b.get(k)!=c.get(k) for k in keys):raise ValueError("Unmatched combined study")
    if c["photographic_comparison"]!=scans or c["botanical_diversity"]!=plants:raise ValueError("Changed combined sources")
    rows=c["botanical_diversity_native"]
    if [x["instances"] for x in rows]!=[40,160,480] or [x.get("camera_corridor_allocated") for x in rows]!=[20,80,240]:raise ValueError("Combined botanical inventory missing")
    g=c["grove_distribution"]
    if g["instances"]!=177 or g["nearest_min_m"]<2.65 or c["alternate_bark_bindings"]!=3:raise ValueError("Combined grove or bark witness missing")
    result={"status":"matched-combined-woodland","baseline_sha256":b["video_sha256"],"candidate_sha256":c["video_sha256"],"distribution":g,"botanical":rows,"visual_approved":False,"publication_approved":False}
    produce.write_json(candidate/"combined-review.json",result)
    return result
