"""Bounded official downloads for review only. No automatic scene or catalog promotion."""
import argparse,hashlib,json,struct,tempfile,urllib.request,urllib.parse,shutil
from pathlib import Path
import studio,produce
ROOT=studio.ROOT
CAT=ROOT/"battles/rome/009-teutoburg-forest/art/external-source-orders.json"
PINS=CAT.with_name("external-source-pins.json")
LIMIT=96*1024**2
AGENT="HistoricBattles/1.0 (https://github.com/ProhibitedTV/Historic-Battles)"
HOSTS={"tevy.dev","api.polyhaven.com","dl.polyhaven.org","dl.polyhaven.com","cdn.polyhaven.com"}
def url_ok(url):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.hostname not in HOSTS or u.username or u.password:raise ValueError("Unapproved source URL")
def fetch(url,path,limit=LIMIT):
    url_ok(url);req=urllib.request.Request(url,headers={"User-Agent":AGENT})
    with urllib.request.urlopen(req,timeout=90) as f:
        url_ok(f.geturl())
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as o:
            n=0
            while True:
                b=f.read(1024**2)
                if not b:break
                n+=len(b)
                if n>limit:raise ValueError("Source exceeds bounded size")
                o.write(b)
    if not n:raise ValueError("Empty source")
def safe(root,name):
    p=Path(name)
    if p.is_absolute() or ".." in p.parts or "\\" in name or ":" in name or not p.parts:raise ValueError("Unsafe dependency")
    dest=(root/p).resolve()
    if root.resolve() not in dest.parents:raise ValueError("Source path escaped")
    return dest
def inventory(root):
    return {p.relative_to(root).as_posix():studio.digest(p) for p in sorted(root.rglob("*")) if p.is_file() and p.name!="receipt.json"}
def glb_summary(path):
    with path.open("rb") as f:
        magic,version,n=struct.unpack("<4sII",f.read(12))
        if (magic,version,n)!=(b"glTF",2,path.stat().st_size):raise ValueError("Invalid GLB")
        size,typ=struct.unpack("<I4s",f.read(8))
        if typ!=b"JSON" or not 0<size<=min(n-20,16*1024**2):raise ValueError("Invalid GLB chunk")
        g=json.loads(f.read(size))
    if not g.get("meshes") or not g.get("skins") or not g.get("animations"):raise ValueError("No rigged animated mesh inventory")
    if any("uri" in x and not x["uri"].startswith("data:") for x in g.get("buffers",[])+g.get("images",[])):raise ValueError("External reference")
    return {"mesh_count":len(g["meshes"]),"skin_count":len(g["skins"]),"animations":[x.get("name","") for x in g["animations"]],"images":len(g.get("images",[])),"extensions":g.get("extensionsRequired",[])}
def checked(row,path):
    fetch(row["url"],path)
    if row.get("size") is not None and row["size"]!=path.stat().st_size:raise ValueError("Provider size mismatch")
    if row.get("md5") and hashlib.md5(path.read_bytes()).hexdigest()!=row["md5"]:raise ValueError("Provider checksum mismatch")
def acquire(order,stage):
    if order["provider"]=="tevy":
        result={}
        for row in order["files"]:
            p=safe(stage,row["name"]);fetch(row["url"],p);result[row["name"]]=glb_summary(p)
        return result
    # Public API access is permitted for commercial use; identify this application.
    meta=stage/"provider-files.json";fetch("https://api.polyhaven.com/files/"+order["id"],meta,4*1024**2)
    info=stage/"provider-info.json";fetch("https://api.polyhaven.com/info/"+order["id"],info,4*1024**2)
    row=studio.read(meta)["gltf"][order["resolution"]]["gltf"]
    model=stage/"model.gltf";checked(row,model)
    deps=row.get("include",{})
    if not isinstance(deps,dict) or len(deps)>24:raise ValueError("Invalid dependency inventory")
    for name,dep in sorted(deps.items()):checked(dep,safe(stage,name))
    g=studio.read(model)
    for x in g.get("buffers",[])+g.get("images",[]):
        uri=x.get("uri")
        if uri and not uri.startswith("data:") and not safe(stage,urllib.parse.unquote(uri)).is_file():raise ValueError("Missing model dependency")
    if not g.get("meshes"):raise ValueError("Missing model geometry")
    return {"mesh_count":len(g["meshes"]),"images":len(g.get("images",[])),"source_author_metadata":"provider-info.json"}
def run(out,group):
    catalog=studio.read(CAT);pins=studio.read(PINS)["assets"];out.mkdir(parents=True,exist_ok=True)
    failures={};success=[]
    for order in catalog[group]:
        ident=order["id"];dest=out/ident
        try:
            if dest.exists():
                old=studio.read(dest/"receipt.json")
                if old["order"]!=order or old["files"]!=inventory(dest) or old["files"]!=pins[ident]:raise ValueError("Existing source changed; retain for inspection")
                success.append(ident);continue
            if shutil.disk_usage(out).free<2*1024**3:raise ValueError("Insufficient storage")
            with tempfile.TemporaryDirectory(dir=out,prefix=".download-") as t:
                stage=Path(t)/"asset";stage.mkdir();summary=acquire(order,stage)
                if inventory(stage)!=pins[ident]:raise ValueError("Acquired source differs from reviewed exact bytes")
                produce.write_json(stage/"receipt.json",{"order":order,"license":"CC0-1.0","files":inventory(stage),"summary":summary,"visual_approved":False,"anatomy_approved":False,"historical_approved":False,"publication_approved":False})
                stage.rename(dest);success.append(ident)
        except Exception as e:failures[ident]=str(e);print(ident,str(e),flush=True)
    produce.write_json(out/"acquisition-report.json",{"acquired":success,"failed":failures,"publication_approved":False})
    if failures:raise RuntimeError("Partial source acquisition; retain successful files")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--group",choices=("animals","environment"),required=True);a=p.parse_args();run(a.out,a.group)
