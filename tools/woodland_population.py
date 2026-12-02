"""Exact-source two-tier neutral woodland population intake and native witness gate."""
import math,re,json,struct
from pathlib import Path
import studio,vat
TIERS={"mid":(12,1127,1127),"distant":(24,147,147)}
def sole_support(vertices,raw,width,height):
    """Extract stationary two-foot contact envelopes from the actual sealed VAT samples."""
    if len(vertices)!=width or len(raw)!=width*height*16:raise ValueError("Invalid sole sample dimensions")
    result=[]
    for sign in (-1,1):
        candidates=[i for i,v in enumerate(vertices) if sign*v[0]>0 and v[1]<.06]
        if not candidates:raise ValueError("Missing bilateral sole geometry")
        first={i:tuple(vertices[i][k]+struct.unpack_from("<f",raw,i*16+k*4)[0] for k in range(3)) for i in candidates}
        lowest=min(v[1] for v in first.values())
        ids=[i for i in candidates if first[i][1]<=lowest+.03]
        if len(ids)<3:raise ValueError("Insufficient sole geometry")
        for f in range(height):
            for i in ids:
                point=tuple(vertices[i][k]+struct.unpack_from("<f",raw,(f*width+i)*16+k*4)[0] for k in range(3))
                if not all(math.isfinite(v) for v in point) or math.dist(point,first[i])>1e-6:raise ValueError("Nonstationary sole: requires a different grounding policy")
        result.append([first[i] for i in ids])
    return {"schema":1,"samples":height,"feet":result,"stationary":True}
def verify_sources(config):
    spec=studio.read(config)
    if spec.get("schema")!=1 or set(spec.get("tiers",{}))!=set(TIERS):raise ValueError("Expected independent middle and distant source pins")
    result={}
    for tier,(count,low,high) in TIERS.items():
        item=spec["tiers"][tier];path=Path(item["path"]).resolve()
        if any(not studio.HASH.fullmatch(item[k]) or studio.digest(path/name)!=item[k] for k,name in (("vat_sha256","vat.json"),("sampling_sha256","blender-sampling.json"))):raise ValueError("Changed pinned VAT source")
        record=vat.verify(path);sampling=studio.read(path/"blender-sampling.json")
        if not low<=record["triangles"]<=high or sampling["vat_sha256"]!=item["vat_sha256"] or len(sampling["parts"])!=2 or any(x["moved_corners"]<(5 if tier=="mid" else 3) for x in sampling["parts"]):raise ValueError("Invalid independent body/garment representation")
        support=sole_support(studio.read(path/"mesh.json")["vertices"],(path/"positions.rgba32f").read_bytes(),record["width"],record["height"])
        result[tier]={"sole_support":support,"path":path,"record":record,"vat_sha256":item["vat_sha256"],"sampling_sha256":item["sampling_sha256"]}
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
        if t.get("sole_samples")!=source["sole_support"]["samples"] or t.get("sole_vertices")!=[len(f) for f in source["sole_support"]["feet"]] or not 0<=t.get("max_sole_gap_m",99)<=.035001 or not 0<=t.get("max_sole_penetration_m",99)<=.001:raise ValueError("Bilateral terrain contact failed")
        if not count//2<=r["minimum_in_frustum"][i]<=count or not 0<r["maximum_height_fraction"][i]<=(.23 if i==0 else .095):raise ValueError("Representation exceeds camera scale budget")
    batches=[json.loads(m) for m in re.findall(r"NATIVE_SPATIAL_VAT (\{[^\n]+\})",log)]
    if sorted(x["instances"] for x in batches)!=[12,24] or any(x["max_transform_error"]>.001 or x["max_custom_error"]>.001 or x["cpu_per_frame_transform_updates"]!=0 for x in batches):raise ValueError("Missing native spatial batch readback")
    if any(not math.isfinite(r[k]) or r[k]<=0 for k in ("rendered_primitives","draw_calls","video_memory_bytes")):raise ValueError("Missing measured native counters")
    r["source_pins"]={tier:{k:v[k] for k in ("vat_sha256","sampling_sha256")} for tier,v in sources.items()}
    r["batch_readback"]=batches
    r["historical_approved"]=False;r["visual_approved"]=False;r["distinct_approved_identities"]=0
    return r
