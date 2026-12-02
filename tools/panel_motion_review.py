"""Check actual rendered panel motion against the exact accepted actor/cache.
Reject missing/repeated images, stale inputs, low contrast or shifted clocks.
The report never confers artistic or historical approval.
"""
import argparse,hashlib,json,math
from pathlib import Path
from PIL import Image,ImageStat

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(images,cache,actor):
    images,cache,actor=map(Path,(images,cache,actor))
    r=json.loads((images/"render.json").read_text())
    m=json.loads((cache/"cloth.json").read_text())
    if m.get("technical_pass") is not True or m.get("settling_pass") is not True or m.get("gait_mode") is not True or m.get("publication_approved") is not False:
        raise ValueError("Combined physical gait evidence not accepted")
    if r.get("actor_sha256")!=m.get("actor_sha256") or sha(actor)!=m["actor_sha256"] or r.get("cache_sha256")!=m.get("binary_sha256") or sha(cache/"cloth.bin")!=m["binary_sha256"] or sha(cache/"actor-samples.json")!=m["actor_samples_sha256"]:
        raise ValueError("Changed actor, cache or pose witness")
    if r.get("fps")!=30 or m.get("fps")!=30 or m.get("frames")!=145 or r.get("publication_approved") is not False:
        raise ValueError("Wrong native render clock")
    first,last=m["actor_start_seconds"],m["actor_end_seconds"]
    if not all(math.isfinite(x) for x in (first,last)) or abs(last-first-144/30)>1e-6:
        raise ValueError("Invalid source interval")
    presentation=r.get("presentation",{})
    if presentation.get("eye_alpha_scissor")!=.5 or presentation.get("eye_atlas_alpha_pixels",0)<10000 or presentation.get("eye_atlas_opaque_pixels",0)<1000000 or presentation.get("hair_surfaces")!=4 or presentation.get("brow_surfaces")!=1:
        raise ValueError("Native eye and hair material witness missing")
    wool={"albedo.png":"eb65791a2260c379612cbb66c27d59a4355eff2219fe1d7f0a94b0c1ee76a997","normal.png":"0374cd187f8c43999dd82c9b17186c2a7a0248b59643e13cfa553ac366ed301f","roughness.png":"f32f80a153e1cf223c9f731b4a2917712bc7ac99808b1d1ea1653de2cf7722b9"}
    if presentation.get("textile_id")!="wool-plain" or presentation.get("textile_maps")!=wool or presentation.get("textile_tile_m")!=.032:
        raise ValueError("Source-informed wool witness missing")
    rows=r["frames"]
    for row in rows:
        bounds=row.get("cloth_joint_bounds",[])
        if len(bounds)!=4 or not all(math.isfinite(x) and .02<=x<=.98 for x in bounds) or not bounds[0]<bounds[2] or not bounds[1]<bounds[3]:
            raise ValueError("Invalid native cloth and joint camera coverage")
    expected=[f"frame-{i:04d}.png" for i in range(145)]
    if [x["frame"] for x in rows]!=list(range(145)) or sorted(x.name for x in images.glob("frame-*.png"))!=expected:
        raise ValueError("Incomplete or reordered native frames")
    contrasts=[];previous=None
    for row,name in zip(rows,expected):
        path=images/name;digest=sha(path)
        if digest!=row["sha256"] or digest==previous:raise ValueError("Altered or repeated consecutive frame")
        previous=digest
        with Image.open(path) as im:
            if im.size!=(1280,720):raise ValueError("Wrong native resolution")
            contrast=ImageStat.Stat(im.convert("L")).stddev[0]
            if contrast<9:raise ValueError("Native render below established contrast floor")
            contrasts.append(contrast)
    return {"frames":145,"fps":30,"dimensions":[1280,720],"minimum_luma_stddev":min(contrasts),"source_start_seconds":first,"source_end_seconds":last,"render_receipt_sha256":sha(images/"render.json"),"visual_approved":False,"publication_approved":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("images");p.add_argument("cache");p.add_argument("actor");a=p.parse_args()
    report=verify(a.images,a.cache,a.actor)
    (Path(a.images)/"motion-review.json").write_text(json.dumps(report,indent=2)+"\n")
    print("NATIVE_COMBINED_MOTION",json.dumps(report))
