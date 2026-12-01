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

def verify(out):
    r=studio.read(out/"vat.json")
    if r["schema"]!=1 or r["format"]!="rgba32f-le" or set(r["files"])!={"mesh.json","positions.rgba32f","normals.rgba32f"}:raise ValueError("Invalid VAT contract")
    for n,h in r["files"].items():
        if studio.digest(out/n)!=h:raise ValueError("Changed VAT asset: "+n)
    if any((out/n).stat().st_size!=r["width"]*r["height"]*16 for n in ("positions.rgba32f","normals.rgba32f")):raise ValueError("VAT byte count mismatch")
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(bake(studio.read(a.input),a.out),indent=2))
