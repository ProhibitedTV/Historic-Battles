"""Audit exact acquired cast sources, without executing assets or assuming compatibility."""
import argparse,json,zipfile,re,math
from pathlib import Path
import studio,produce
from modular_surface_sources import archive_inventory
PINS={"beards":"262bba42246f85b2a91f493dd920296b258a3b4544eb495c91c4d08e57c528fd","male-skins":"1613f1ef3afca53094511d26620ed7cf1d2dedc29ed3d384d60bdebe250698ae","nose-morphs":"21ab5bbd05ec3f1ccad44ff2d7a679cf8f2d8e8b368f5b7367ba00c7701db906"}
def audit(root,out):
    result={}
    for name,pin in PINS.items():
        p=root/name/"original.zip";receipt=studio.read(p.parent/"receipt.json")
        if studio.digest(p)!=pin or receipt["archive_sha256"]!=pin or archive_inventory(p)!=receipt["members"]:raise ValueError("Changed acquired archive: "+name)
        with zipfile.ZipFile(p) as z:
            names=z.namelist();rows=[]
            for n in names:
                if not n.endswith((".mhmat",".mhclo",".target")):continue
                raw=z.read(n).decode("utf-8-sig",errors="strict")
                row={"member":n,"sha256":receipt["members"][n]["sha256"],"compatible":False,"historical_approved":False,"publication_approved":False}
                if n.endswith(".mhmat"):
                    maps={}
                    for line in raw.splitlines():
                        parts=line.strip().split(maxsplit=1)
                        if len(parts)==2 and parts[0] in ("diffuseTexture","normalmapTexture","specularTexture"):
                            target=(Path(n).parent/parts[1]).as_posix()
                            if target not in receipt["members"]:raise ValueError("Missing referenced texture: "+target)
                            maps[parts[0]]={"member":target,"sha256":receipt["members"][target]["sha256"]}
                    row["maps"]=maps
                    row["modern_style_hold"]=any(s in n.lower() for s in ("tattoo","eyeliner","emo","goth","viking","faun"))
                elif n.endswith(".mhclo"):
                    row["embedded_license_headers"]=[line.strip() for line in raw.splitlines() if re.match(r"^\s*#\s*(license|author)\b",line,re.I)]
                    row["base_mesh"]=[line for line in raw.splitlines() if line.startswith("basemesh ")]
                    row["license_review_required"]=True
                else:
                    indices=[]
                    for line in raw.splitlines():
                        if not line.strip() or line.lstrip().startswith("#"):continue
                        i,*v=line.split()
                        if len(v)!=3 or not all(math.isfinite(float(x)) for x in v) or int(i)<0:raise ValueError("Invalid morph delta")
                        indices.append(int(i))
                    if not indices or len(set(indices))!=len(indices):raise ValueError("Invalid morph indices")
                    row["delta_count"]=len(indices);row["max_source_index"]=max(indices)
                rows.append(row)
            result[name]={"archive_sha256":pin,"members":len(receipt["members"]),"components":rows}
    produce.write_json(out,{"sources":result,"application_approved":False,"note":"Archive integrity and references only; require native UV correspondence or exact source index mapping before use. Conflicting embedded license metadata must be resolved."})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();audit(a.source,a.out)
