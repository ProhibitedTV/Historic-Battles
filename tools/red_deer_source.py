"""Initial acquisition of a CC0 red deer anatomy candidate; not an approved hero animal."""
import argparse,hashlib,json,struct,tempfile,urllib.request,urllib.parse
from pathlib import Path
import studio,produce
PAGE="https://www.innerscene.com/tools/library/3d-parts/red-deer-stag-9f27e209"
URL="https://www.innerscene.com/api/library/red-deer-stag-9f27e209/download"
LIMIT=32*1024**2
def check(url):
    p=urllib.parse.urlparse(url)
    if p.scheme!="https" or p.hostname not in ("www.innerscene.com","innerscene.com","files.innerscene.com") or p.username or p.password:raise ValueError("Unapproved download host: "+str(p.hostname))
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        check(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def acquire(out):
    if out.exists():raise ValueError("Preserve previous source")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"candidate";stage.mkdir()
        path=stage/"red-deer-stag.glb"
        req=urllib.request.Request(URL,headers={"User-Agent":"HistoricBattles/1.0 (source review)"})
        with urllib.request.build_opener(Redirect()).open(req,timeout=90) as f,path.open("xb") as dst:
            check(f.geturl());resolved_url=f.geturl();size=0
            while True:
                data=f.read(1024**2)
                if not data:break
                size+=len(data)
                if size>LIMIT:raise ValueError("Source exceeds bounded budget")
                dst.write(data)
        raw=path.read_bytes()
        magic,version,total=struct.unpack_from("<4sII",raw)
        if (magic,version,total)!=(b"glTF",2,len(raw)):raise ValueError("Invalid GLB")
        n,kind=struct.unpack_from("<I4s",raw,12)
        if kind!=b"JSON" or not 0<n<=len(raw)-20:raise ValueError("Invalid GLB JSON")
        g=json.loads(raw[20:20+n])
        if not g.get("meshes") or any("uri" in x and not x["uri"].startswith("data:") for x in g.get("buffers",[])+g.get("images",[])):raise ValueError("Missing mesh or external dependency")
        triangles=0
        for m in g["meshes"]:
            for prim in m["primitives"]:
                if prim.get("mode",4)!=4:raise ValueError("Unexpected topology")
                count=g["accessors"][prim.get("indices",prim["attributes"]["POSITION"])]["count"]
                if count%3:raise ValueError("Incomplete triangle")
                triangles+=count//3
        if not 0<triangles<=1000000:raise ValueError("Anatomy review budget")
        produce.write_json(stage/"receipt.json",{"provider":"Innerscene - original model","source":PAGE,"url":URL,"resolved_url":resolved_url,"license":"CC0-1.0","species_candidate":"Cervus elaphus","sha256":studio.digest(path),"bytes":len(raw),"triangles":triangles,"meshes":len(g["meshes"]),"images":len(g.get("images",[])),"skins":len(g.get("skins",[])),"animations":[a.get("name","") for a in g.get("animations",[])],"native_approved":False,"visual_approved":False,"anatomy_approved":False,"historical_approved":False,"publication_approved":False})
        stage.rename(out)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();acquire(a.out)
