"""Mandatory production visual contract. Technical fixtures are not film deliveries."""
from pathlib import Path
import studio,render_finish,frame_audit,material_pins
POLICY="cinema-v12-batched-forest"
RESOLUTIONS={"1080p":(1920,1080),"4k":(3840,2160)}
MAPS={"basecolor.png","normal.png","roughness.png","height.png"}
def config(c):
    if c.get("resolution") not in RESOLUTIONS:raise ValueError("Production requires native 1080p or 4K")
    if "enhanced_woodland" in c and c["enhanced_woodland"] is not True:raise ValueError("Reduced woodland quality is not a production option")
    if c.get("visual_policy",POLICY)!=POLICY:raise ValueError("Obsolete production visual policy")
    c=dict(c);c.pop("enhanced_woodland",None);c["visual_policy"]=POLICY
    return c

def require_scan(record,asset):
    if not isinstance(record,dict) or record.get("source",{}).get("asset")!=asset or record.get("source",{}).get("license")!="CC0-1.0":raise ValueError("Missing production scan: "+asset)
    if set(record.get("files",{}))!=MAPS or record.get("size")!=1024:raise ValueError("Incomplete production PBR material: "+asset)
    material_pins.verify(record,asset)
    if set(record.get("dimensions",{}))!=MAPS or any(max(v)!=1024 or min(v)<128 for v in record["dimensions"].values()):raise ValueError("Invalid production map dimensions: "+asset)

def validate(report,clip,frames,width,height):
    if (width,height) not in RESOLUTIONS.values():raise ValueError("Technical resolution cannot be delivered")
    if report.get("resolution")!=[width,height] or report.get("frames")!=frames or report.get("video_sha256")!=studio.digest(clip):raise ValueError("Native shot receipt does not match media")
    if report.get("quality_profile")!="cinema" or report.get("enhanced_woodland") is not True:raise ValueError("Production requires enhanced native cinema profile")
    if report.get("source_sha256")!="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe":raise ValueError("Unexpected surveyed terrain source")
    require_scan(report.get("material_candidate"),"Ground053")
    forest=report.get("forest_candidate") or {}
    require_scan(forest.get("spec",{}).get("bark"),"Bark001")
    if forest.get("spec",{}).get("geometry_policy")!="smooth-curved-leaf-v2":raise ValueError("Obsolete botanical geometry")
    variants=forest.get("trees",[])
    if len(variants)<6 or any(row.get("leaf_count",0)<1800 for row in variants) or report.get("explicit_bark_bound")!=len(variants):raise ValueError("All tree variants need photographic bark bindings")
    foliage=report.get("foliage_bindings") or []
    if len(foliage)!=len(variants) or any(x.get("shader")!="res://foliage_wind.gdshader" or x.get("uv_vertices",0)<1 or abs(x.get("midrib_width",0)-.012)>.001 or abs(x.get("lateral_veins",0)-7)>.001 or abs(x.get("transmission_strength",0)-.36)>.001 or abs(x.get("wind_strength",0)-.045)>.001 for x in foliage):raise ValueError("Missing mandatory native leaf surface bindings")
    if report.get("tree_instances",0)<150 or report.get("ground_detail_counts")!=[700,2300,450]:raise ValueError("Incomplete woodland detail budget")
    batch=report.get("tree_batches") or {}
    if batch.get("instances")!=report["tree_instances"] or batch.get("variants")!=len(variants) or batch.get("cell_m")!=64 or batch.get("full_mesh") is not True or not 1<=batch.get("batches",0)<batch.get("instances",0) or not 0<=batch.get("maximum_transform_error",1)<=.001:raise ValueError("Missing full-geometry tree batch acceptance")
    deadwood=report.get("deadwood") or {}
    if deadwood.get("count")!=24 or deadwood.get("support_samples")!=312 or deadwood.get("bark_maps")!=3 or deadwood.get("end_grain_surfaces")!=24 or not -.1201<=deadwood.get("min_underside_gap_m",-1)<=deadwood.get("max_underside_gap_m",1)<=.0601 or not 1.2<=deadwood.get("min_length_m",0)<=deadwood.get("max_length_m",99)<=3.7:raise ValueError("Missing grounded deadwood acceptance")
    contact=report.get("ground_contact") or {}
    if contact.get("aligned_litter")!=2300 or not 0<=contact.get("min_gap_m",-1)<=0.006 or not 0<contact.get("max_gap_m",1)<=0.0951:raise ValueError("Missing native ground contact acceptance")
    atmosphere=report.get("atmosphere") or {}
    if atmosphere.get("sky")!="physical" or abs(atmosphere.get("turbidity",0)-5.5)>0.001 or abs(atmosphere.get("fog_density",0)-.0025)>0.0001 or abs(atmosphere.get("fog_anisotropy",0)-.42)>0.001 or abs(atmosphere.get("ambient_inject",0)-.28)>0.001 or abs(atmosphere.get("tonemap_white",0)-4.0)>0.001:raise ValueError("Missing physical atmosphere acceptance")
    layered=report.get("layered_ground") or {}
    if layered.get("shader")!="survey_ground.gdshader" or layered.get("maps")!=["base_color","normal_map","roughness_map","height_map"] or layered.get("geometry_displaced") is not False or layered.get("tiles",0)<1 or abs(layered.get("macro_scale",0)-.17)>.001 or abs(layered.get("secondary_scale",0)-.47)>.001:raise ValueError("Missing native layered ground acceptance")
    finish=report.get("render_finishing") or {}
    render_finish.validate_runtime(finish.get("runtime") or {})
    if finish.get("warmup_discarded")!=render_finish.WARMUP or finish.get("crf")!=render_finish.CRF:raise ValueError("Missing mandatory high-quality render finishing")
    render_finish.verify_color(finish.get("color") or {})
    if report.get("character_candidate") is None:
        shot=report.get("composition") or {};view=report.get("view_preset")
        if type(view) is not int or not 0<=view<=4 or shot.get("name")!=["wide-reveal","elevated-drift","ground-dolly","compressed-pan","canopy-overview"][view] or shot.get("view")!=view or shot.get("samples",0)<frames-2 or shot.get("minimum_clearance_m",0)<[8,14,3,6,18][view]-.001 or shot.get("travel_m",0)<4:raise ValueError("Missing mandatory camera composition evidence")
    audit=frame_audit.validate(report.get("frame_audit") or {},clip,frames)
    return {"policy":POLICY,"tree_batches":batch,"deadwood":deadwood,"foliage_bindings":foliage,"layered_ground":layered,"frame_audit":audit,"composition":report.get("composition"),"render_finishing":finish,"atmosphere":atmosphere,"ground_contact":contact,"receipt_sha256":studio.digest(clip.parent/"acceptance.json"),"trees":report["tree_instances"],"ground_detail_counts":report["ground_detail_counts"]}

def verify(clip,frames,width,height):
    return validate(studio.read(clip.parent/"acceptance.json"),clip,frames,width,height)
