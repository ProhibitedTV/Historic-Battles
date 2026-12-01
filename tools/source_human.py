"""Acquire the pinned CC0 MakeHuman core mesh and rig definitions, not application code."""
import argparse,hashlib,json,shutil,tempfile,urllib.request
from pathlib import Path
import studio,art
REV="a8bc2d54ff0ac92e78ff71431b1023eda42bf482"
FILES={
 "makehuman/data/3dobjs/base.obj":"d26635e9326e3cca30778fd7b9c00062b03cce09",
 "makehuman/data/rigs/default.mhskel":"b02cbecae00143856410d7561adf006d83bf9b3e",
 "makehuman/data/rigs/default_weights.mhw":"66185806afacf87749be8e5cf6dbf66496b2a6b0",
 "LICENSE.ASSETS.md":None
}
def git_blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def acquire(out):
    if (out/"source.json").exists():
        r=studio.read(out/"source.json")
        if r["revision"]!=REV or r["license"]!="CC0-1.0" or set(r["files"])!={Path(n).name for n in FILES}:raise ValueError("Cached human source receipt mismatch")
        for path,pin in FILES.items():
            name=Path(path).name;data=(out/name).read_bytes()
            if hashlib.sha256(data).hexdigest()!=r["files"][name] or (pin and git_blob(data)!=pin):raise ValueError("Cached human source pin mismatch: "+name)
        return r
    if out.exists():raise ValueError("Unsealed human source directory")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/"human";stage.mkdir()
        hashes={}
        for name,pin in FILES.items():
            url="https://raw.githubusercontent.com/makehumancommunity/makehuman/"+REV+"/"+name
            with urllib.request.urlopen(url,timeout=60) as response:raw=response.read(8*1024**2+1)
            if len(raw)>8*1024**2 or (pin and git_blob(raw)!=pin):raise ValueError("Source blob mismatch: "+name)
            dest=stage/Path(name).name;dest.write_bytes(raw);hashes[dest.name]=studio.digest(dest)
        mesh=(stage/"base.obj").read_text(encoding="utf-8")
        vertices=sum(line.startswith("v ") for line in mesh.splitlines())
        faces=sum(line.startswith("f ") for line in mesh.splitlines())
        if vertices<10000 or faces<10000:raise ValueError("Incomplete source topology")
        rig=studio.read(stage/"default.mhskel");weights=studio.read(stage/"default_weights.mhw")
        bones=rig["bones"]
        if len(bones)<30 or not weights:raise ValueError("Incomplete source rig")
        if any(b["parent"] is not None and b["parent"] not in bones for b in bones.values()):raise ValueError("Missing bone parent")
        r={"status":"source-candidate","revision":REV,"source":"https://github.com/makehumancommunity/makehuman","license":"CC0-1.0","files":hashes,"vertices":vertices,"faces":faces,"bones":len(bones),"note":"Core anatomical base with helper topology and rig data, not a finished character or rigged GLB. Use installed MakeHuman/MPFB for correct proxy, morph and skeleton processing."}
        art.record(stage/"source.json",r);stage.rename(out)
    print(json.dumps(r),flush=True);return r
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--download",action="store_true");a=p.parse_args()
    if a.download:acquire(a.out.resolve())
    else:print(json.dumps({"revision":REV,"files":FILES},indent=2))
