"""Explicit acquisition of selected CC0 surface scans. No AI model downloads."""
import argparse, hashlib, json, shutil, tempfile, urllib.request, zipfile
from pathlib import Path
import studio,art,material_pins

SOURCES={
 "forest-ground":{"asset":"Ground053","source":"https://ambientcg.com/view?id=Ground053","license":"CC0-1.0","scope":"modern forest floor scan; not ancient site evidence"},
 "tree-bark":{"asset":"Bark001","source":"https://ambientcg.com/view?id=Bark001","license":"CC0-1.0","scope":"modern bark scan; species identification not asserted"}
}
def acquire(out,key,fetch=urllib.request.urlopen):
    from PIL import Image
    row=SOURCES[key];asset=row["asset"];target=out/key
    record=target/"material.json"
    if record.exists():
        info=studio.read(record)
        material_pins.verify(info,asset)
        if info["source"]!=row or any(studio.digest(target/name)!=h for name,h in info["files"].items()):raise ValueError("Cached scan mismatch")
        if studio.digest(target/"source.zip")!=info["archive_sha256"]:raise ValueError("Cached archive mismatch")
        return info
    if target.exists():raise ValueError("Unsealed source directory; preserve and inspect")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage=Path(tmp)/"asset";stage.mkdir()
        url="https://ambientcg.com/get?file="+asset+"_1K-PNG.zip"
        req=urllib.request.Request(url,headers={"User-Agent":"HistoricBattles/1.0 (small CC0 art production batch)"})
        archive=stage/"source.zip"
        with fetch(req,timeout=120) as src, archive.open("wb") as dst:
            total=0
            while True:
                chunk=src.read(1024*1024)
                if not chunk:break
                total+=len(chunk)
                if total>80*1024**2:raise ValueError("Archive budget exceeded")
                dst.write(chunk)
        if studio.digest(archive)!=material_pins.PINS[asset]["archive_sha256"]:raise ValueError("Upstream photographic archive changed: "+asset)
        maps={"basecolor.png":"Color","normal.png":"NormalGL","roughness.png":"Roughness","height.png":"Displacement"}
        dimensions={}
        with zipfile.ZipFile(archive) as z:
            names=z.infolist()
            for dest,suffix in maps.items():
                found=[n for n in names if Path(n.filename).name==f"{asset}_1K-PNG_{suffix}.png"]
                if len(found)!=1 or found[0].file_size>32*1024**2:raise ValueError("Missing or unexpected map "+suffix)
                with z.open(found[0]) as source, (stage/dest).open("wb") as destfile:shutil.copyfileobj(source,destfile)
                with Image.open(stage/dest) as im:
                    if max(im.size)!=1024 or min(im.size)<128:raise ValueError("Unexpected map resolution: "+str(im.size))
                    dimensions[dest]=list(im.size)
                    im.verify()
        if len({tuple(v) for v in dimensions.values()})!=1:raise ValueError("Map dimensions disagree")
        info={"dimensions":dimensions,"status":"candidate","source":row,"url":url,"archive_sha256":studio.digest(archive),"size":1024,"files":{n:studio.digest(stage/n) for n in maps},"note":"CC0 photogrammetric material; modern surface, not an ancient reconstruction. OpenGL normal map."}
        material_pins.verify(info,asset)
        art.record(stage/"material.json",info)
        stage.rename(target)
    print(json.dumps(info),flush=True);return info

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--asset",choices=list(SOURCES),action="append");p.add_argument("--download",action="store_true");a=p.parse_args()
    keys=a.asset or list(SOURCES)
    if not a.download:print(json.dumps({k:SOURCES[k] for k in keys},indent=2))
    else:
        for k in keys:acquire(a.out.resolve(),k)
