"""Explicit LGLN STAC acquisition; no downloads without --download."""
import argparse,datetime,json,os,re,urllib.parse,urllib.request
from pathlib import Path
import studio
API="https://dgm.stac.lgln.niedersachsen.de/search"

def get_json(url):
    with urllib.request.urlopen(url,timeout=60) as f:return json.load(f)

def discover(bbox,fetch=get_json):
    west,south,east,north=bbox
    if not (6.6115607<=west<east<=11.6103578 and 51.2869533<=south<north<=53.8960576):raise ValueError("Bounds outside Lower Saxony catalog extent")
    url=API+"?"+urllib.parse.urlencode({"collections":"dgm1","bbox":",".join(map(str,bbox)),"limit":100})
    seen=set();items={}
    while url:
        if url in seen or len(seen)>=20:raise ValueError("Unexpected catalog pagination")
        seen.add(url)
        data=fetch(url)
        for item in data["features"]:
            if item.get("collection")!="dgm1":raise ValueError("Unexpected collection")
            assets=[(key,a) for key,a in item["assets"].items() if "geotiff" in a.get("type","").lower() or urllib.parse.urlparse(a["href"]).path.lower().endswith((".tif",".tiff"))]
            if len(assets)!=1:raise ValueError("Ambiguous raster asset: "+item["id"])
            key,asset=assets[0]
            ident=item["id"]
            if not re.fullmatch(r"[A-Za-z0-9_.-]+",ident) or ident in (".",".."):raise ValueError("Unsafe tile ID")
            if urllib.parse.urlparse(asset["href"]).scheme!="https":raise ValueError("Non-HTTPS raster URL")
            row={"id":ident,"href":asset["href"],"asset":key,"bbox":item.get("bbox"),"datetime":item["properties"].get("datetime"),"filename":ident+".tif"}
            if ident in items and items[ident]!=row:raise ValueError("Conflicting tile ID")
            items[ident]=row
        links=[l for l in data.get("links",[]) if l["rel"]=="next"]
        if not links:url=None
        else:
            if len(links)!=1 or links[0].get("method","GET")!="GET":raise ValueError("Unsupported pagination")
            url=urllib.parse.urljoin(API,links[0]["href"])
            if urllib.parse.urlparse(url).netloc!=urllib.parse.urlparse(API).netloc:raise ValueError("Unexpected pagination host")
    if not items:raise ValueError("No survey items found")
    return [items[k] for k in sorted(items)]

def download(rows,out):
    out.mkdir(parents=True,exist_ok=True)
    manifest=out/"acquisition.json"
    prior={}
    if manifest.exists():prior={r["id"]:r for r in studio.read(manifest)["tiles"]}
    records=[]
    for row in rows:
        path=out/row["filename"]
        if path.exists():
            if row["id"] not in prior or prior[row["id"]]["href"]!=row["href"] or prior[row["id"]]["sha256"]!=studio.digest(path):raise ValueError("Existing unverified tile: "+str(path))
            records.append(prior[row["id"]]);continue
        tmp=path.with_suffix(".partial")
        with urllib.request.urlopen(row["href"],timeout=120) as source,tmp.open("wb") as f:
            while True:
                chunk=source.read(1024*1024)
                if not chunk:break
                f.write(chunk)
        import rasterio
        with rasterio.open(tmp) as ds:
            if ds.crs.to_epsg()!=25832 or ds.count!=1 or ds.dtypes[0]!="float32" or ds.res!=(1,1):raise ValueError("Downloaded asset is not native DGM1")
        record={**row,"sha256":studio.digest(tmp),"accessed":datetime.date.today().isoformat()}
        tmp.replace(path)
        records.append(record)
        # Preserve records of earlier tiles, including those not in this request.
        prior[row["id"]]=record
        temp=manifest.with_suffix(".tmp");temp.write_text(json.dumps({"source":API,"license":"CC BY 4.0","tiles":list(prior.values())},indent=2)+"\n",encoding="utf-8");temp.replace(manifest)
    return records

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--bbox",type=float,nargs=4,required=True,metavar=("WEST","SOUTH","EAST","NORTH"));p.add_argument("--out",type=Path,required=True);p.add_argument("--download",action="store_true");a=p.parse_args()
    studio.episode_folder(a.episode)
    rows=discover(a.bbox)
    print(json.dumps(rows,indent=2))
    if a.download:download(rows,a.out.resolve()/a.episode)
