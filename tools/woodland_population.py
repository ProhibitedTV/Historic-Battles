"""Exact-source two-tier neutral woodland population intake and native witness gate."""
import math,re,json
from pathlib import Path
import studio,vat
TIERS={"mid":(12,1127,1127),"distant":(24,147,147)}
def verify_sources(config):
    spec=studio.read(config)
    if spec.get("schema")!=1 or set(spec.get("tiers",{}))!=set(TIERS):raise ValueError("Expected independent middle and distant source pins")
    result={}
    for tier,(count,low,high) in TIERS.items():
        item=spec["tiers"][tier];path=Path(item["path"]).resolve()
        if any(not studio.HASH.fullmatch(item[k]) or studio.digest(path/name)!=item[k] for k,name in (("vat_sha256","vat.json"),("sampling_sha256","blender-sampling.json"))):raise ValueError("Changed pinned VAT source")
        record=vat.verify(path);sampling=studio.read(path/"blender-sampling.json")
        if not low<=record["triangles"]<=high or sampling["vat_sha256"]!=item["vat_sha256"] or len(sampling["parts"])!=2 or any(x["moved_corners"]<(5 if tier=="mid" else 3) for x in sampling["parts"]):raise ValueError("Invalid independent body/garment representation")
        result[tier]={"path":path,"record":record,"vat_sha256":item["vat_sha256"],"sampling_sha256":item["sampling_sha256"]}
    if result["mid"]["vat_sha256"]==result["distant"]["vat_sha256"]:raise ValueError("Duplicate representation")
    return result
def validate_native(log,sources,frames):
    matches=re.findall(r"NATIVE_WOODLAND_POPULATION (\{[^\n]+\})",log)
    if not matches:raise ValueError("Missing native woodland population")
    r=json.loads(matches[-1])
    if r.get("foreground_actors")!=1 or r.get("shared_film_clock") is not True or r.get("coverage_samples",0)<frames-2 or r.get("occlusion_verified") is not False:raise ValueError("Missing population clock or foreground evidence")
    if len(r.get("tiers",[]))!=2 or len(r.get("minimum_in_frustum",[]))!=2 or len(r.get("maximum_height_fraction",[]))!=2:raise ValueError("Incomplete representation evidence")
    for i,(tier,(count,low,high)) in enumerate(TIERS.items()):
        t=r["tiers"][i];source=sources[tier]
        tris=source["record"]["triangles"]
        if t["tier"]!=tier or t["count"]!=count or t["triangles_per_mesh"]!=tris or t["triangle_inventory"]!=count*tris or t["vat_sha256"]!=source["vat_sha256"] or not studio.HASH.fullmatch(t["layout_sha256"]) or not 0<=t["max_rest_root_error_m"]<=.001 or t["minimum_tree_root_distance_m"]<2:raise ValueError("Native tier inventory or ground contact mismatch")
        if not count//2<=r["minimum_in_frustum"][i]<=count or not 0<r["maximum_height_fraction"][i]<=(.23 if i==0 else .095):raise ValueError("Representation exceeds camera scale budget")
    batches=[json.loads(m) for m in re.findall(r"NATIVE_SPATIAL_VAT (\{[^\n]+\})",log)]
    if sorted(x["instances"] for x in batches)!=[12,24] or any(x["max_transform_error"]>.001 or x["max_custom_error"]>.001 or x["cpu_per_frame_transform_updates"]!=0 for x in batches):raise ValueError("Missing native spatial batch readback")
    if any(not math.isfinite(r[k]) or r[k]<=0 for k in ("rendered_primitives","draw_calls","video_memory_bytes")):raise ValueError("Missing measured native counters")
    r["source_pins"]={tier:{k:v[k] for k in ("vat_sha256","sampling_sha256")} for tier,v in sources.items()}
    r["batch_readback"]=batches
    r["historical_approved"]=False;r["visual_approved"]=False;r["distinct_approved_identities"]=0
    return r
