"""Bounded CC0 photographic material acquisition; provider hashes plus local seals."""
import argparse,hashlib,json,re,tempfile
from pathlib import Path
import studio,produce,source_botanical as provider
ASSETS={"forest_leaves_02","tree_bark_03"}
MAPS={"basecolor.png":"diff","normal.png":"nor_gl","roughness.png":"rough","height.png":"disp"}
# Exact image bytes witnessed in successful acquisition CI job 142824168737.
PINS={"forest_leaves_02":{"basecolor.png":"5f572a23d6e4a7c7ea132272945f7dabb301101641083f9f490e89b1f65be4e7","normal.png":"b352e89611239796aa307afd3d34a83aca77b8e2a98244e3458ec3fa5b635af2","roughness.png":"88d0ae62b0ee124a183fcefece544f021125da709ead233717326bcb0d4baebd","height.png":"97a110abde191c2cf1dd30cf93c169c9e4395792568a4a7dd3757571f5a704bd"},"tree_bark_03":{"basecolor.png":"e186e7aee27b1c56a8688adbc237378cf2edc93f49a6148835b532545b7d74f0","normal.png":"15fc8f6b1aa6fab60e7821fab66ba4d4da20b8f97c283c9b35988727e2d030f0","roughness.png":"38780ce4b35b3df6a0147c6d92b65aeceb93282c4602a93af288a48aff4a5802","height.png":"12aa9b0951c402c338e83994694c22490e9d2867c6594bc10cf4ed2a0c3a7cf3"}}
MAX=64*1024**2
def select(metadata):
    files={}
    for name,kind in MAPS.items():
        aliases={"diff":("diff","Diffuse","diffuse"),"nor_gl":("nor_gl","Normal (GL)","normal_gl"),"rough":("rough","Rough","roughness"),"disp":("disp","Displacement","displacement")}
        actual=next((key for key in aliases[kind] if key in metadata),None)
        if actual is None:raise ValueError("Missing map "+kind+"; available metadata keys: "+str(sorted(metadata)))
        row=metadata[actual]["2k"]["png"]
        provider.trusted(row["url"])
        if type(row.get("size")) is not int or row["size"]<=0 or not re.fullmatch("[0-9a-fA-F]{32}",row.get("md5","")):raise ValueError("Missing provider integrity data")
        files[name]=row
    if sum(row["size"] for row in files.values())>MAX:raise ValueError("Photographic acquisition budget exceeded")
    return files
def verify(out,asset=None):
    from PIL import Image
    r=studio.read(out/"scan.json")
    if r["asset"] not in ASSETS or (asset and r["asset"]!=asset) or r["license"]!="CC0-1.0" or set(r["files"])!=set(MAPS):raise ValueError("Unexpected scan receipt")
    if studio.digest(out/"provider.json")!=r["metadata_sha256"]:raise ValueError("Changed source metadata")
    selected=select(studio.read(out/"provider.json"))
    sizes=set()
    for name,row in r["files"].items():
        path=out/name
        if row["sha256"]!=PINS[r["asset"]][name]:raise ValueError("Scan differs from commissioned CI pin: "+name)
        if studio.digest(path)!=row["sha256"] or path.stat().st_size!=selected[name]["size"] or hashlib.md5(path.read_bytes()).hexdigest()!=selected[name]["md5"].lower():raise ValueError("Photographic source changed: "+name)
        with Image.open(path) as im:
            sizes.add(im.size)
            if max(im.size)!=2048 or min(im.size)<256 or list(im.size)!=row["dimensions"]:raise ValueError("Unexpected map dimensions")
            im.verify()
    if len(sizes)!=1:raise ValueError("Map dimensions disagree")
    return r
def acquire(out,asset):
    from PIL import Image
    if asset not in ASSETS:raise ValueError("Unreviewed source")
    if out.exists():return verify(out,asset)
    out.parent.mkdir(parents=True,exist_ok=True)
    metadata=json.loads(provider.request("https://api.polyhaven.com/files/"+asset,2*1024**2))
    files=select(metadata)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"scan";stage.mkdir();records={}
        for name,row in files.items():
            data=provider.request(row["url"],row["size"])
            if len(data)!=row["size"] or hashlib.md5(data).hexdigest()!=row["md5"].lower():raise ValueError("Provider checksum mismatch")
            path=stage/name;path.write_bytes(data)
            with Image.open(path) as im:
                records[name]={"sha256":studio.digest(path),"dimensions":list(im.size)}
                im.verify()
        produce.write_json(stage/"provider.json",metadata)
        produce.write_json(stage/"scan.json",{"asset":asset,"source":"https://polyhaven.com/a/"+asset,"license":"CC0-1.0","credit":"Powered by Poly Haven","files":records,"metadata_sha256":studio.digest(stage/"provider.json"),"visual_approved":False})
        verify(stage,asset);stage.rename(out)
    return verify(out,asset)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--asset",choices=sorted(ASSETS),required=True);p.add_argument("--download",action="store_true");a=p.parse_args();print(json.dumps(acquire(a.out,a.asset) if a.download else verify(a.out,a.asset),indent=2))
