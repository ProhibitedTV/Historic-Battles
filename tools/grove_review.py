"""Independent native grove comparison, not production promotion."""
import studio,produce,production_quality as quality
def compare(baseline,candidate,frames=24,width=3840,height=2160):
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    quality.validate(b,baseline/"survey-study.mp4",frames,width,height)
    quality.validate(c,candidate/"survey-study.mp4",frames,width,height,grove_review=True)
    keys=("source_sha256","bounds","resolution","frames","view_preset","character_candidate","forest_candidate","material_candidate","context_terrain","botanical_source","cinematic47","photographic_comparison","botanical_diversity")
    if any(k not in b or k not in c or b[k]!=c[k] for k in keys):raise ValueError("Unmatched grove comparison")
    g=c.get("grove_distribution") or {}
    if b.get("grove_distribution") is not None or g.get("policy")!="multiscale-grove-spacing-v1" or b["tree_instances"]!=177 or c["tree_instances"]!=177 or g.get("instances")!=177 or g.get("nearest_min_m",0)<2.65 or g.get("nearest_p90_m",0)-g.get("nearest_p10_m",0)<1 or g.get("camera_corridor_m")!=7.0:raise ValueError("Incomplete matched native grove placement")
    result={"status":"matched-organic-grove-comparison","baseline_video_sha256":b["video_sha256"],"candidate_video_sha256":c["video_sha256"],"distribution":g,"visual_approved":False,"publication_approved":False}
    produce.write_json(candidate/"grove-review.json",result)
    return result
