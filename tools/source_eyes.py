"""Independent pinned CC0 MakeHuman eye source; never mutate core source."""
import argparse,tempfile,urllib.request,hashlib
from pathlib import Path
import studio,produce,source_human
FILES={
"makehuman/data/eyes/high-poly/high-poly.obj":"01562a9caf4dca9ebb1fd5c24db083c17e724330",
"makehuman/data/eyes/high-poly/high-poly.mhclo":"22bc5f77f398c59088804f7f4c9bb0e39d38661d",
"makehuman/data/eyes/materials/brown.mhmat":"4935d95e41a628307ed01278908c0fe48220b031",
"makehuman/data/eyes/materials/brown_eye.png":"bda1b4b0d94f4b7b34ca4f58063eab04f05cd2e7"}
def acquire(out):
    if out.exists():
        r=studio.read(out/"eyes.json")
        if r["revision"]!=source_human.REV or r["license"]!="CC0-1.0" or set(r["files"])!={Path(n).name for n in FILES}:raise ValueError("Eye source receipt mismatch")
        for path,pin in FILES.items():
            name=Path(path).name
            if source_human.git_blob((out/name).read_bytes())!=pin or studio.digest(out/name)!=r["files"][name]:raise ValueError("Eye pin mismatch")
        return r
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"eyes";stage.mkdir()
        for path,pin in FILES.items():
            with urllib.request.urlopen("https://raw.githubusercontent.com/makehumancommunity/makehuman/"+source_human.REV+"/"+path,timeout=60) as f:data=f.read(4*1024**2)
            if source_human.git_blob(data)!=pin:raise ValueError("Eye Git blob mismatch")
            (stage/Path(path).name).write_bytes(data)
        r={"revision":source_human.REV,"license":"CC0-1.0","files":{p.name:studio.digest(p) for p in stage.iterdir()},"publication_approved":False}
        produce.write_json(stage/"eyes.json",r);stage.rename(out)
    return acquire(out)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);print(acquire(p.parse_args().out))
