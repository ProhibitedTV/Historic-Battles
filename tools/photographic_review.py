"""Separate matched photographic surface acceptance; never approves a production clip."""
import studio,produce,production_quality as quality,source_photo_scans as scans
def compare(baseline,candidate,source,frames=24,width=3840,height=2160):
    b=studio.read(baseline/"acceptance.json");c=studio.read(candidate/"acceptance.json")
    quality.validate(b,baseline/"survey-study.mp4",frames,width,height)
    quality.validate(c,candidate/"survey-study.mp4",frames,width,height,photographic_review=True)
    keys=("source_sha256","bounds","resolution","frames","view_preset","character_candidate","forest_candidate","material_candidate","context_terrain","botanical_source","cinematic47")
    if any(k not in b or k not in c or b[k]!=c[k] for k in keys):raise ValueError("Unmatched photographic comparison inputs")
    expected={asset:scans.verify(source/asset,asset) for asset in sorted(scans.ASSETS)}
    if c["photographic_comparison"]!=expected or c["alternate_bark_bindings"]!=3 or c.get("photographic_native")!={"maps":["litter_color","litter_normal","litter_roughness","litter_height"],"tiles":9}:raise ValueError("Missing verified native material bindings")
    result={"status":"matched-photographic-comparison","baseline_sha256":b["video_sha256"],"candidate_sha256":c["video_sha256"],"sources":expected,"baseline_audit":b["frame_audit"],"candidate_audit":c["frame_audit"],"visual_approved":False,"publication_approved":False}
    produce.write_json(candidate/"photographic-review.json",result)
    return result
