"""Mandatory production visual contract. Technical fixtures are not film deliveries."""
from pathlib import Path
import studio,render_finish,frame_audit,material_pins
POLICY="cinema-v15-survey-context"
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

def validate_finishing(finish,expected_warmup=render_finish.WARMUP):
    if expected_warmup not in (render_finish.WARMUP,64):raise ValueError("Uncommissioned warmup")
    render_finish.validate_runtime(finish.get("runtime") or {},expected_warmup)
    if finish.get("warmup_discarded")!=expected_warmup or finish.get("crf")!=render_finish.CRF:raise ValueError("Missing mandatory high-quality render finishing")

def validate(report,clip,frames,width,height,*,photographic_review=False,diversity_review=False,grove_review=False,weather_review=False,bounce_review=False,sky_review=False,canopy_review=False,tree_review=False,external_woodland_review=False):
    if report.get("external_woodland") is not None:
        if not external_woodland_review:raise ValueError("External woodland requires isolated visual review")
        witness=report["external_woodland"]
        if witness["count"]!=13 or witness["triangles"]>300000 or not 0<=witness["max_support_gap_m"]<=.09:raise ValueError("Invalid sourced woodland contact or budget")
        if witness["visual_approved"] is not False or not report.get("external_woodland_sources"):raise ValueError("Missing source review evidence")
        if witness.get("placement_policy")=="midground-rock-flanks-v2":
            rocks=[x for x in witness["records"] if x["asset"]=="rock_moss_set_01"]
            if len(rocks)!=6 or any(not 13<=x["along_m"]<=27 or not 4<=abs(x["lateral_m"])<=11 for x in rocks):raise ValueError("Rock composition envelope changed")
            import math
            for i,a in enumerate(witness["records"]):
                for b in witness["records"][:i]:
                    if math.dist(a["centre_xz"],b["centre_xz"])+.0001<a["radius_m"]+b["radius_m"]+.35:raise ValueError("Overlapping scanned asset envelopes")
    if report.get("canopy_light") is not None:
        if not canopy_review:raise ValueError("Experimental canopy illumination requires separate matched review")
        import canopy_light_review
        canopy_light_review.validate_native(report["canopy_light"])
    if report.get("population") is not None:raise ValueError("Populated woodland requires independent visual and performance review")
    if report.get("historical_sky") is not None and not sky_review:raise ValueError("Photographic sky requires separate matched review")
    if report.get('historical_bounce') is not None and not bounce_review:raise ValueError('Historical bounce requires separate matched review')
    if report.get('historical_weather') is not None and not weather_review:raise ValueError('Historical weather requires independent visual review')
    if (width,height) not in RESOLUTIONS.values():raise ValueError("Technical resolution cannot be delivered")
    if report.get("resolution")!=[width,height] or report.get("frames")!=frames or report.get("video_sha256")!=studio.digest(clip):raise ValueError("Native shot receipt does not match media")
    if report.get("quality_profile")!="cinema" or report.get("enhanced_woodland") is not True:raise ValueError("Production requires enhanced native cinema profile")
    if report.get("source_sha256")!="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe":raise ValueError("Unexpected surveyed terrain source")
    if report.get("photographic_comparison") is not None and not photographic_review:raise ValueError("Photographic comparison requires separate review before promotion")
    if report.get("botanical_diversity") is not None and not diversity_review:raise ValueError("Experimental botanical diversity requires separate review")
    if report.get("grove_distribution") is not None and not grove_review:raise ValueError("Experimental grove distribution requires separate review")
    require_scan(report.get("material_candidate"),"Ground053")
    forest=report.get("forest_candidate") or {}
    require_scan(forest.get("spec",{}).get("bark"),"Bark001")
    if forest.get("spec",{}).get("geometry_policy")!=("irregular-architecture-v4" if tree_review else "dense-twig-crown-v3"):raise ValueError("Uncommissioned botanical geometry")
    variants=forest.get("trees",[])
    if len(variants)<6 or any(row.get("leaf_count",0)<7200 for row in variants) or report.get("explicit_bark_bound")!=len(variants):raise ValueError("All tree variants need photographic bark bindings")
    foliage=report.get("foliage_bindings") or []
    if len(foliage)!=len(variants) or any(x.get("shader")!="res://foliage_wind.gdshader" or x.get("uv_vertices",0)<1 or abs(x.get("midrib_width",0)-.012)>.001 or abs(x.get("lateral_veins",0)-7)>.001 or abs(x.get("transmission_strength",0)-.36)>.001 or abs(x.get("wind_strength",0)-.045)>.001 for x in foliage):raise ValueError("Missing mandatory native leaf surface bindings")
    if report.get("tree_instances",0)<150 or report.get("ground_detail_counts")!=[700,2300,450]:raise ValueError("Incomplete woodland detail budget")
    batch=report.get("tree_batches") or {}
    if batch.get("instances")!=report["tree_instances"] or batch.get("variants")!=len(variants) or batch.get("cell_m")!=64 or batch.get("full_mesh") is not True or not 1<=batch.get("batches",0)<batch.get("instances",0) or not 0<=batch.get("maximum_transform_error",1)<=.001:raise ValueError("Missing full-geometry tree batch acceptance")
    deadwood=report.get("deadwood") or {}
    if deadwood.get("count")!=24 or deadwood.get("support_samples")!=312 or deadwood.get("bark_maps")!=3 or deadwood.get("end_grain_surfaces")!=24 or not -.1201<=deadwood.get("min_underside_gap_m",-1)<=deadwood.get("max_underside_gap_m",1)<=.0601 or not .025<=deadwood.get("min_fracture_span_m",0)<=.5 or not 1.2<=deadwood.get("min_length_m",0)<=deadwood.get("max_length_m",99)<=3.7:raise ValueError("Missing grounded deadwood acceptance")
    contact=report.get("ground_contact") or {}
    if contact.get("aligned_litter")!=2300 or not 0<=contact.get("min_gap_m",-1)<=0.006 or not 0<contact.get("max_gap_m",1)<=0.0951:raise ValueError("Missing native ground contact acceptance")
    atmosphere=report.get("atmosphere") or {}
    if atmosphere.get("sky")!="physical" or abs(atmosphere.get("turbidity",0)-5.5)>0.001 or abs(atmosphere.get("fog_density",0)-.0045)>0.0001 or abs(atmosphere.get("fog_anisotropy",0)-.33)>0.001 or abs(atmosphere.get("ambient_inject",0)-.38)>0.001 or abs(atmosphere.get("tonemap_white",0)-4.0)>0.001:raise ValueError("Missing physical atmosphere acceptance")
    layered=report.get("layered_ground") or {}
    if layered.get("shader")!="survey_ground.gdshader" or layered.get("maps")!=["base_color","normal_map","roughness_map","height_map"] or layered.get("geometry_displaced") is not False or layered.get("tiles",0)<1 or abs(layered.get("macro_scale",0)-.17)>.001 or abs(layered.get("secondary_scale",0)-.47)>.001 or not isinstance(layered.get("moss_strength"),(int,float)) or abs(layered["moss_strength"]-.72)>.001 or not isinstance(layered.get("microdetail_strength"),(int,float)) or abs(layered["microdetail_strength"]-.55)>.001 or layered.get("tiles")!=9:raise ValueError("Missing native layered ground acceptance")
    organic=report.get("understory") or {}
    counts=[4200,720,160,4200]
    if organic.get("families")!=["grass","shrub","sapling","leaf_litter"] or organic.get("counts")!=counts or organic.get("grounded_roots")!=5080 or organic.get("aligned_leaf_litter")!=4200 or not 0<=organic.get("max_root_offset_m",1)<=.013 or not 0<organic.get("max_leaf_gap_m",1)<=.091 or organic.get("cell_m")!=16 or not 0<organic.get("batches",0)<sum(counts):raise ValueError("Missing V4 grounded understory")
    tris=organic.get("triangles",[])
    if organic.get("distribution_policy")=="organic-floor-v6" and (organic.get("litter_geometry")!="curled-eight-triangle-v1" or len(tris)!=4 or tris[3]!=4200*28*8):raise ValueError("Incomplete curled leaf geometry witness")
    if len(tris)!=4 or any(type(n) is not int or n<c*20 for n,c in zip(tris,counts)):raise ValueError("Incomplete native understory geometry")
    bark=report.get("bark_variation") or {}
    colors=bark.get("colors",[])
    if bark.get("shared_scan") is not True or len(colors)!=len(variants) or any(len(v)!=3 or any(not .25<=n<=1 for n in v) for v in colors) or len(set(tuple(v) for v in colors))<6:raise ValueError("Missing V4 bark variation")
    light=report.get("woodland_light") or {}
    if abs(light.get("sun_energy",0)-1.0)>.001 or abs(light.get("angular_distance_deg",0)-3.5)>.001:raise ValueError("Missing V4 lighting witness")
    distant=report.get("distant_forest") or {}
    context=report.get("context_terrain") or {}
    if distant.get("instances")!=480 or distant.get("full_mesh") is not True or distant.get("cell_m")!=32 or not 0<distant.get("batches",0)<=480 or not 3<=distant.get("minimum_inner_distance_m",0) or not 0<=distant.get("maximum_root_error_m",1)<=.001 or not 0<=distant.get("maximum_transform_error",1)<=.001 or distant.get("survey_rows")!=385 or distant.get("survey_cols")!=385:raise ValueError("Missing distant forest acceptance")
    if report.get("seam_normals")!="shared-context-grid" or not 0<distant.get("submitted_triangles",0)<=30_000_000:raise ValueError("Missing shared-grid seam or background geometry budget")
    if context.get("bounds")!=[438308,5804308,438693,5804693] or context.get("mesh_stride_m")!=1 or len(context.get("tiles",[]))!=9 or context.get("surface")!="modern-survey" or context.get("inputs")!=[{"file":"dgm1_32_438_5804_1_ni_2017.tif","sha256":report["source_sha256"]}]:raise ValueError("Missing matched surrounding survey")
    finish=report.get("render_finishing") or {}
    expected_warmup=64 if (bounce_review and report.get("historical_bounce")) or (sky_review and report.get("historical_sky")) else render_finish.WARMUP
    validate_finishing(finish,expected_warmup)
    if report.get("cinematic47") is not None:raise ValueError("Experimental lighting requires independent review")
    render_finish.verify_color(finish.get("color") or {})
    if report.get("character_candidate") is None:
        shot=report.get("composition") or {};view=report.get("view_preset")
        if type(view) is not int or not 0<=view<=4 or shot.get("name")!=["wide-reveal","elevated-drift","ground-dolly","compressed-pan","canopy-overview"][view] or shot.get("view")!=view or shot.get("samples",0)<frames-2 or shot.get("minimum_clearance_m",0)<[8,14,3,6,18][view]-.001 or shot.get("travel_m",0)<4:raise ValueError("Missing mandatory camera composition evidence")
    audit=frame_audit.validate(report.get("frame_audit") or {},clip,frames)
    return {"policy":POLICY,"tree_batches":batch,"deadwood":deadwood,"foliage_bindings":foliage,"layered_ground":layered,"frame_audit":audit,"composition":report.get("composition"),"render_finishing":finish,"atmosphere":atmosphere,"ground_contact":contact,"receipt_sha256":studio.digest(clip.parent/"acceptance.json"),"trees":report["tree_instances"],"ground_detail_counts":report["ground_detail_counts"],"understory":organic,"bark_variation":bark,"woodland_light":light,"distant_forest":distant,"context_terrain":context}

def verify(clip,frames,width,height):
    return validate(studio.read(clip.parent/"acceptance.json"),clip,frames,width,height)
