"""Offline SDXL concept department and reviewed GLB intake. No candidate auto-promotion."""
import argparse, json, os, re, shutil, struct, subprocess, sys
from pathlib import Path
import studio

MODEL="stabilityai/stable-diffusion-xl-base-1.0"
REV=re.compile(r"[a-f0-9]{40}\Z")

def record(path,obj):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)

def work_orders(folder):
    data=studio.read(folder/"art"/"orders.json")
    if data["schema"]!=1: raise ValueError("Unsupported order schema")
    seen=set()
    for job in data["jobs"]:
        ident=studio.slug(job["id"])
        if ident in seen or not job["prompt"].strip() or not job["evidence"].strip():
            raise ValueError("Bad work order")
        seen.add(ident)
    return data["jobs"]

def glb(path):
    raw=path.read_bytes()
    if len(raw)<20: raise ValueError("Truncated GLB")
    magic,version,length=struct.unpack_from("<4sII",raw)
    if (magic,version,length)!=(b"glTF",2,len(raw)): raise ValueError("Bad GLB header")
    offset=12; chunks=[]
    while offset<len(raw):
        if offset+8>len(raw): raise ValueError("Truncated chunk")
        n,kind=struct.unpack_from("<I4s",raw,offset);offset+=8
        if n%4 or offset+n>len(raw): raise ValueError("Invalid chunk length")
        chunks.append((kind,raw[offset:offset+n]));offset+=n
    if not chunks or chunks[0][0]!=b"JSON": raise ValueError("Missing JSON chunk")
    doc=json.loads(chunks[0][1])
    if doc.get("asset",{}).get("version")!="2.0" or not doc.get("meshes") or not doc.get("scenes"):
        raise ValueError("Missing GLTF scene/mesh")
    for item in doc.get("buffers",[])+doc.get("images",[]):
        if "uri" in item: raise ValueError("Require self-contained GLB")
    if len(chunks)<2 or chunks[1][0]!=b"BIN\x00": raise ValueError("Missing embedded geometry")
    return {"meshes":len(doc["meshes"]),"materials":len(doc.get("materials",[])),"skins":len(doc.get("skins",[])),"animations":len(doc.get("animations",[]))}

def concepts(folder,out,revision,selected_jobs=None):
    if not revision or not REV.fullmatch(revision): raise ValueError("Exact cached SDXL revision required")
    import torch
    from diffusers import StableDiffusionXLPipeline
    from huggingface_hub import snapshot_download
    import importlib.metadata as md
    if not torch.cuda.is_available(): raise RuntimeError("CUDA unavailable")
    jobs=work_orders(folder) if selected_jobs is None else selected_jobs
    settings={"model":MODEL,"revision":revision,"steps":28,"size":768,"guidance":6.5,
              "code":studio.digest(Path(__file__)),"packages":{x:md.version(x) for x in ("torch","diffusers","transformers")}}
    pipe=None
    for job in jobs:
        target=out/job["id"];target.mkdir(parents=True,exist_ok=True)
        png=target/"concept.png";meta=target/"concept.json"
        expected={"job":job,"settings":settings}
        if png.exists() and meta.exists():
            old=studio.read(meta)
            if old.get("spec")==expected and old.get("sha256")==studio.digest(png):
                print("Cached",job["id"]);continue
        if png.exists() or meta.exists():
            raise ValueError("Existing concept mismatch: preserve files and choose a new versioned output root: "+str(target))
        if shutil.disk_usage(out).free<2*1024**3: raise RuntimeError("Insufficient scratch")
        if pipe is None:
            local=snapshot_download(MODEL,revision=revision,local_files_only=True)
            pipe=StableDiffusionXLPipeline.from_pretrained(local,variant="fp16",torch_dtype=torch.float16,use_safetensors=True,local_files_only=True)
            pipe.enable_model_cpu_offload()
            pipe.enable_vae_slicing()
        result=pipe(job["prompt"],negative_prompt="fantasy, cartoon, modern equipment, text, watermark, low poly, distorted anatomy",
                    width=768,height=768,num_inference_steps=28,guidance_scale=6.5,
                    generator=torch.Generator(device="cpu").manual_seed(job["seed"])).images[0]
        temp=target/"concept.tmp.png";result.save(temp);temp.replace(png)
        record(meta,{"spec":expected,"sha256":studio.digest(png),"status":"candidate"})
        print("Generated",job["id"],flush=True)

def sheets(folder,out,selected_jobs=None):
    from PIL import Image,ImageDraw
    jobs=work_orders(folder) if selected_jobs is None else selected_jobs
    images=[]
    for job in jobs:
        path=out/job["id"]/"concept.png";meta=path.with_name("concept.json")
        if not path.exists() or not meta.exists(): continue
        info=studio.read(meta)
        if info["sha256"]!=studio.digest(path) or info["spec"]["job"]!=job: raise ValueError("Stale concept")
        images.append((job["id"],path))
    if not images: raise ValueError("No concepts")
    for n in range(0,len(images),12):
        canvas=Image.new("RGB",(1200,4*340),(24,24,24));draw=ImageDraw.Draw(canvas)
        for i,(ident,path) in enumerate(images[n:n+12]):
            with Image.open(path) as im:
                im.thumbnail((380,300));x=(i%3)*400;y=(i//3)*340
                canvas.paste(im,(x,y));draw.text((x+8,y+305),ident,fill="white")
        canvas.save(out/f"contact-{n//12+1:02d}.jpg",quality=92)

def accept(folder,source,ident,role,reviewer,license_text,origin):
    studio.slug(ident)
    if not all(x.strip() for x in (reviewer,license_text,origin)): raise ValueError("Review metadata required")
    info=glb(source)
    if role=="character" and (not info["skins"] or not info["animations"]): raise ValueError("Characters require skin and animation")
    if not info["materials"]: raise ValueError("Require materials")
    dest=folder/"assets"/"generated"/(ident+".glb")
    if dest.exists(): raise ValueError("Existing asset: use a new versioned ID")
    manifest=folder/"asset_manifest.json";data=studio.read(manifest)
    relative=dest.relative_to(folder).as_posix()
    if any(r["path"].casefold()==relative.casefold() for r in data["files"]): raise ValueError("Existing catalog entry")
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
    data["files"].append({"path":relative,"sha256":studio.digest(dest),"source":origin,"license":license_text,"role":role,"reviewer":reviewer,"status":"approved","structural_check":info})
    record(manifest,data)
    print("Approved by",reviewer,":",dest)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["plan","concepts","sheets","check-glb","accept-glb"])
    p.add_argument("episode");p.add_argument("--out",type=Path,default=studio.ROOT/"dist"/"art")
    p.add_argument("--pilot",action="store_true",help="Select diverse episode-owned first-look cast orders")
    p.add_argument("--cast-orders",action="store_true");p.add_argument("--limit",type=int,default=0)
    p.add_argument("--revision");p.add_argument("--file",type=Path);p.add_argument("--id")
    p.add_argument("--role",choices=["character","prop","vegetation","terrain"])
    p.add_argument("--reviewer");p.add_argument("--license");p.add_argument("--origin")
    a=p.parse_args();folder=studio.episode_folder(a.episode);out=a.out.resolve()/a.episode
    selected=None
    if a.limit<0:p.error("Limit must be nonnegative")
    if a.pilot and not a.cast_orders:p.error("Pilot requires --cast-orders")
    if a.cast_orders:
        import character_orders
        selected=character_orders.jobs(folder)
        if a.pilot:
            ids=studio.read(folder/"art"/"first-look.json")["character_ids"]
            by_id={j["id"]:j for j in selected}
            if len(ids)!=len(set(ids)) or not set(ids)<=set(by_id):raise ValueError("Invalid pilot selection")
            selected=[by_id[i] for i in ids]
        out=out/"characters"
    if a.action=="plan": print(json.dumps(selected if selected is not None else work_orders(folder),indent=2));return
    if a.action=="check-glb":
        if not a.file:p.error("--file required")
        print(json.dumps(glb(a.file),indent=2));return
    out.mkdir(parents=True,exist_ok=True)
    if a.action=="sheets": sheets(folder,out,selected);return
    if a.action=="accept-glb":
        if not all((a.file,a.id,a.role,a.reviewer,a.license,a.origin)):p.error("All file, ID, role and review flags required")
        accept(folder,a.file,a.id,a.role,a.reviewer,a.license,a.origin);return
    lock=out/"concepts.lock";fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)
    try:
        jobs=selected if selected is not None else work_orders(folder)
        if a.limit:jobs=jobs[:a.limit]
        concepts(folder,out,a.revision,jobs)
    finally: lock.unlink()
if __name__=="__main__": main()
