"""Acquire original authorized asset packs, bounded and non-executing. No automatic import."""
import argparse,json,hashlib,zipfile,urllib.request,urllib.parse,shutil,tempfile
from pathlib import Path,PurePosixPath
import studio,produce
LEDGER=studio.ROOT/"battles/rome/009-teutoburg-forest/art/modular-surface-orders.json"
MAX=96*1024**2
HOSTS={"files.makehumancommunity.org","ambientcg.com","www.ambientcg.com","download.ambientcg.com","cdn.ambientcg.com","ambientcg-downloads.s3.eu-central-1.amazonaws.com"}
def url_ok(url):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https" or u.hostname not in HOSTS or u.username or u.password:raise ValueError("Unapproved download host: "+str(u.hostname))
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        url_ok(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def download(url,path):
    url_ok(url)
    req=urllib.request.Request(url,headers={"User-Agent":"HistoricBattles/1.0 (https://github.com/ProhibitedTV/Historic-Battles; source asset acquisition)"})
    with urllib.request.build_opener(Redirect()).open(req,timeout=90) as f,path.open("xb") as dst:
        url_ok(f.geturl());size=0
        while True:
            data=f.read(1024**2)
            if not data:break
            size+=len(data)
            if size>MAX:raise ValueError("Archive too large")
            dst.write(data)
def archive_inventory(path):
    result={};total=0
    with zipfile.ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)>4000:raise ValueError("Archive inventory exceeds budget")
        for e in entries:
            p=PurePosixPath(e.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in e.filename or ":" in e.filename or ((e.external_attr>>16)&0o170000)==0o120000:raise ValueError("Unsafe member")
            if e.is_dir():continue
            if e.filename in result or e.file_size>MAX:raise ValueError("Duplicate or oversized member")
            total+=e.file_size
            if total>256*1024**2:raise ValueError("Expanded archive too large")
            h=hashlib.sha256()
            with z.open(e) as f:
                for block in iter(lambda:f.read(1024**2),b""):h.update(block)
            result[e.filename]={"bytes":e.file_size,"sha256":h.hexdigest()}
    return result
def acquire(root,group):
    root.mkdir(parents=True,exist_ok=True);success=[];failed={}
    for row in studio.read(LEDGER)["orders"]:
        if (row["provider"]=="ambientCG")!=(group=="architecture"):continue
        name=row["id"];dest=root/name
        try:
            if dest.exists():raise ValueError("Preserve original source directory")
            with tempfile.TemporaryDirectory(dir=root) as td:
                stage=Path(td)/"entry";stage.mkdir()
                archive=stage/"original.zip";download(row["url"],archive)
                inventory=archive_inventory(archive)
                if group=="architecture":
                    for suffix in ("_Color.png","_NormalGL.png","_Roughness.png"):
                        if sum(x.endswith(suffix) for x in inventory)!=1:raise ValueError("Missing PBR map: "+suffix)
                else:
                    extensions={"male-skins":(".mhmat",),"beards":(".mhclo",),"nose-morphs":(".target",)}[name]
                    if not any(x.endswith(extensions) for x in inventory):raise ValueError("Missing expected authored asset type")
                produce.write_json(stage/"receipt.json",{"source":row,"archive_sha256":studio.digest(archive),"members":inventory,"uv_approved":False,"topology_approved":False,"historical_approved":False,"visual_approved":False,"publication_approved":False})
                stage.rename(dest);success.append(name)
        except Exception as exc:failed[name]=str(exc);print(name,str(exc),flush=True)
    produce.write_json(root/"report.json",{"acquired":success,"failed":failed,"publication_approved":False})
    if failed:raise RuntimeError("Partial acquisition; keep successful source bytes")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--group",choices=("cast","architecture"),required=True);a=p.parse_args();acquire(a.out,a.group)
