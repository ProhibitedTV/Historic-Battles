"""Portable linear float vertex animation textures from fixed-topology sampled meshes.
No external plugin required. Data is model-local, Y-up, meters; no color conversion.
"""
import json,math,struct,hashlib,argparse
from pathlib import Path
import studio,produce

def vec(v):
    if len(v)!=3 or any(type(x) not in (float,int) or not math.isfinite(x) or abs(x)>100 for x in v):
        raise ValueError("Invalid model-local vector")
    return tuple(v)
def compact_samples(data,groups=None):
    """Exact corner stream deduplication. Never weld distinct source groups or seams.
    All sampled positions and normals, UVs and colors must compare equal.
    No quantization, triangle deletion or animation resampling.
    """
    width=len(data["vertices"]);frames=data["frames"]
    if not width or not frames:raise ValueError("Empty sample stream")
    if groups is not None and len(groups)!=width:raise ValueError("Source group count mismatch")
    attributes=[k for k in ("vertices","normals","uvs","colors") if k in data]
    if any(len(data[k])!=width for k in attributes) or any(len(frame[k])!=width for frame in frames for k in ("positions","normals")):raise ValueError("Changing topology")
    lookup={};representatives=[];remap=[]
    for i in range(width):
        # Keep exact tuple equality even when dictionary hashes collide.
        key=(groups[i] if groups is not None else None,
             tuple(tuple(data[k][i]) for k in attributes),
             tuple((tuple(frame["positions"][i]),tuple(frame["normals"][i])) for frame in frames))
        if key not in lookup:
            lookup[key]=len(representatives);representatives.append(i)
        remap.append(lookup[key])
    if any(type(i) is not int or not 0<=i<width for i in data["indices"]):raise ValueError("Invalid topology")
    indices=[remap[i] for i in data["indices"]]
    if len(indices)%3 or any(len(set(indices[i:i+3]))!=3 for i in range(0,len(indices),3)):raise ValueError("Degenerate compacted triangle")
    result={**data,"indices":indices}
    for k in attributes:result[k]=[data[k][i] for i in representatives]
    result["frames"]=[{k:[frame[k][i] for i in representatives] for k in ("positions","normals")} for frame in frames]
    # Reconstruct every original corner at every sample as a correctness witness.
    for k in attributes:
        if any(result[k][remap[i]]!=data[k][i] for i in range(width)):raise ValueError("Compacted attribute mismatch")
    for source,target in zip(frames,result["frames"]):
        for k in ("positions","normals"):
            if any(target[k][remap[i]]!=source[k][i] for i in range(width)):raise ValueError("Compacted animation mismatch")
    return result,{"source_vertices":width,"unique_vertices":len(representatives),"triangles":len(indices)//3,"exact_reconstruction":True,"removed_vertices":width-len(representatives)}

def bake(data,out):
    base=[vec(v) for v in data["vertices"]]
    normals=[vec(v) for v in data["normals"]]
    frames=data["frames"];indices=data["indices"];fps=data["fps"]
    width=len(base);height=len(frames)
    if not 3<=width<=8192 or len(normals)!=width or not 2<=height<=2048 or type(fps) is not int or not 1<=fps<=120:raise ValueError("Invalid texture dimensions or sampling rate")
    if not indices or len(indices)%3 or any(type(i) is not int or not 0<=i<width for i in indices):raise ValueError("Invalid topology")
    if width*height*32>128*1024**2:raise ValueError("VAT pair exceeds 128 MiB")
    positions=bytearray();directions=bytearray();max_delta=0.0
    for frame in frames:
        if len(frame["positions"])!=width or len(frame["normals"])!=width:raise ValueError("Changing topology")
        for i,(p,n) in enumerate(zip(frame["positions"],frame["normals"])):
            p=vec(p);n=vec(n)
            if abs(math.sqrt(sum(x*x for x in n))-1)>0.002:raise ValueError("Non-unit animated normal")
            delta=tuple(p[j]-base[i][j] for j in range(3))
            max_delta=max(max_delta,math.sqrt(sum(x*x for x in delta)))
            positions.extend(struct.pack("<4f",*delta,1.0));directions.extend(struct.pack("<4f",*n,1.0))
    if max_delta<=0:raise ValueError("No animated deformation")
    if any(abs(math.sqrt(sum(x*x for x in n))-1)>0.002 for n in normals):raise ValueError("Non-unit base normal")
    # The last authored sample must close the loop. Drop the duplicate endpoint.
    for a,b in zip(frames[0]["positions"]+frames[0]["normals"],frames[-1]["positions"]+frames[-1]["normals"]):
        if math.dist(a,b)>0.0001:raise ValueError("Animation loop not closed")
    height-=1;positions=positions[:width*height*16];directions=directions[:width*height*16]
    mesh={"vertices":base,"normals":normals,"indices":indices}
    for name,arity in (("uvs",2),("colors",4)):
        if name in data:
            values=data[name]
            if len(values)!=width or any(len(x)!=arity or any(type(n) not in (int,float) or not math.isfinite(n) for n in x) for x in values):raise ValueError("Invalid vertex "+name)
            if name=="colors" and any(not 0<=n<=1 for x in values for n in x):raise ValueError("Invalid linear vertex color")
            mesh[name]=values
    out.mkdir(parents=True,exist_ok=False)
    produce.write_json(out/"mesh.json",mesh)
    (out/"positions.rgba32f").write_bytes(positions);(out/"normals.rgba32f").write_bytes(directions)
    record={"schema":1,"format":"rgba32f-le","width":width,"height":height,"fps":fps,"period_seconds":height/fps,"max_displacement_m":max_delta,"triangles":len(indices)//3,"texture_bytes":len(positions)+len(directions),"files":{n:studio.digest(out/n) for n in ("mesh.json","positions.rgba32f","normals.rgba32f")},"publication_approved":False}
    produce.write_json(out/"vat.json",record);return record

MAP_NAMES={"albedo":"atlas-albedo.png","roughness":"atlas-roughness.png"}
def png_dimensions(path):
    with path.open("rb") as f:header=f.read(33)
    if len(header)!=33 or header[:8]!=b"\x89PNG\r\n\x1a\n" or header[12:16]!=b"IHDR":raise ValueError("Expected PNG atlas")
    w,h=struct.unpack(">II",header[16:24])
    if not 16<=w<=4096 or not 16<=h<=4096 or w&(w-1) or h&(h-1):raise ValueError("Atlas dimensions must be powers of two within 16–4096")
    return [w,h]

def attach_maps(out,albedo,roughness):
    """Bind explicitly authored UV-matched maps; do not silently replace an existing binding."""
    import shutil
    r=verify(out)
    if "surface_maps" in r:raise ValueError("Surface maps already sealed")
    mesh=studio.read(out/"mesh.json")
    if not mesh.get("uvs") or len(mesh["uvs"])!=r["width"]:raise ValueError("Atlas requires complete authored UVs")
    sources={"albedo":albedo,"roughness":roughness}
    dimensions={k:png_dimensions(p) for k,p in sources.items()}
    if dimensions["albedo"]!=dimensions["roughness"]:raise ValueError("Atlas sizes disagree")
    if any((out/n).exists() for n in MAP_NAMES.values()):raise ValueError("Unsealed atlas files; preserve and inspect")
    for k,source in sources.items():
        name=MAP_NAMES[k]
        shutil.copyfile(source,out/name)
        r["files"][name]=studio.digest(out/name)
    r["surface_maps"]={"dimensions":dimensions["albedo"],"albedo_color_space":"sRGB","roughness_channel":"red","mipmaps":True,"normal_map":False}
    produce.write_json(out/"vat.json",r)
    return verify(out)

def verify(out):
    r=studio.read(out/"vat.json")
    if r["schema"]!=1 or r["format"]!="rgba32f-le" or set(r["files"])!=({"mesh.json","positions.rgba32f","normals.rgba32f"} | (set(MAP_NAMES.values()) if "surface_maps" in r else set())):raise ValueError("Invalid VAT contract")
    for n,h in r["files"].items():
        if studio.digest(out/n)!=h:raise ValueError("Changed VAT asset: "+n)
    if any((out/n).stat().st_size!=r["width"]*r["height"]*16 for n in ("positions.rgba32f","normals.rgba32f")):raise ValueError("VAT byte count mismatch")
    if "surface_maps" in r:
        maps=r["surface_maps"]
        if maps.get("albedo_color_space")!="sRGB" or maps.get("roughness_channel")!="red" or maps.get("mipmaps") is not True or maps.get("normal_map") is not False or any(png_dimensions(out/name)!=maps["dimensions"] for name in MAP_NAMES.values()):raise ValueError("Invalid atlas contract")
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--albedo",type=Path);p.add_argument("--roughness",type=Path);a=p.parse_args()
    if bool(a.albedo)!=bool(a.roughness):p.error("Supply both atlas maps")
    result=bake(studio.read(a.input),a.out)
    if a.albedo:result=attach_maps(a.out,a.albedo,a.roughness)
    print(json.dumps(result,indent=2))
