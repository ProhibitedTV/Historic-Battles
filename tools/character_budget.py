"""Generic film crowd LOD budget. No geography, event placement or action simulation.
Inputs are artist-measured screen coverage over the complete shot, not a spatial generator.
Budgets are starting estimates; native GPU measurements are mandatory before approval.
"""
import argparse,json,math
from pathlib import Path
import studio,produce

POLICY="camera-resolved-v1"
PROFILES={
    "full":{"max_triangles":80000,"animation":"skeletal-full"},
    "middle":{"max_triangles":12000,"animation":"skeletal-reduced"},
    "far":{"max_triangles":1200,"animation":"baked-vertex"},
    "distant":{"max_triangles":160,"animation":"baked-vertex"},
}
LIMITS={"identities":40000,"triangles":12000000,"shared_asset_bytes":2*1024**3,"full_actors":32,"middle_actors":192}

def finite(n):
    return type(n) in (int,float) and math.isfinite(n)

def tier(row):
    # Conservative screen height maximum and minimum camera distance across the shot.
    # Focus/featured flags override all distance rules. Blur never permits demotion.
    px=row["max_screen_height_px"];distance=row["min_camera_distance_m"]
    if not finite(px) or px<0 or not finite(distance) or distance<=0 or type(row["featured"]) is not bool or type(row["in_focus"]) is not bool:raise ValueError("Invalid camera coverage")
    if row["featured"] or row["in_focus"] or distance<=12 or px>=180:return "full"
    if px>=60:return "middle"
    if px>=16:return "far"
    return "distant"

def allocate(rows,assets):
    seen=set();used={};counts={k:0 for k in PROFILES};triangles=0;assignments=[]
    if not rows:raise ValueError("Empty cast budget")
    for row in rows:
        ident=studio.slug(row["id"])
        if ident in seen:raise ValueError("Duplicate character identity: "+ident)
        seen.add(ident)
        level=tier(row)
        asset_id=studio.slug(row["assets"][level])
        asset=assets[asset_id];spec=PROFILES[level]
        n=asset["triangles"];size=asset["estimated_resident_bytes"]
        if asset["tier"]!=level or asset["animation"]!=spec["animation"] or type(n) is not int or not 1<=n<=spec["max_triangles"] or type(size) is not int or size<1:raise ValueError("Invalid representation: "+asset_id)
        if level=="full" and (asset.get("facial_detail") is not True or asset.get("authored_materials") is not True):raise ValueError("Featured character requires full authored surface and facial detail")
        counts[level]+=1;triangles+=n;used[asset_id]=size
        assignments.append({"id":ident,"tier":level,"asset":asset_id})
    memory=sum(used.values())
    problems=[]
    for key,value in (("identities",len(seen)),("triangles",triangles),("shared_asset_bytes",memory),("full_actors",counts["full"]),("middle_actors",counts["middle"])):
        if value>LIMITS[key]:problems.append({"budget":key,"actual":value,"limit":LIMITS[key]})
    return {"policy":POLICY,"status":"estimated-budget-pass" if not problems else "over-budget","population":len(seen),"tiers":counts,"submitted_triangles_estimate":triangles,"shared_asset_bytes_estimate":memory,"unique_assets":len(used),"limits":LIMITS,"over_budget":problems,"assignments":assignments,"native_gpu_verified":False,"publication_approved":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data=studio.read(a.input);result=allocate(data["actors"],data["assets"])
    a.out.parent.mkdir(parents=True,exist_ok=True);produce.write_json(a.out,result)
    print(json.dumps({k:v for k,v in result.items() if k!="assignments"},indent=2))
    if result["over_budget"]:raise SystemExit(2)
