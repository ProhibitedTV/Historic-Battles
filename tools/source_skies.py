"""Bounded CC0 sky-only HDR panorama intake. First intake is not production approval."""
import argparse,hashlib,json,re,tempfile
from pathlib import Path
import studio,produce,source_botanical as provider
ASSETS=("overcast_soil_puresky","kloofendal_overcast_puresky")
LIMIT=96*1024**2
PINS={"overcast_soil_puresky":"717958e9dfd092fcead82ff4691f3d615088803dd1888bb638ba948669021140","kloofendal_overcast_puresky":"77ade807bd208195073a51b970dea574fa70cd80cf666aeedf5cd416ab5c8abd"}
def select(metadata):
    row=metadata["hdri"]["4k"]["hdr"]
    provider.trusted(row["url"])
    if type(row.get("size")) is not int or not 0<row["size"]<=LIMIT or not re.fullmatch(r"[0-9a-fA-F]{32}",row.get("md5","")):raise ValueError("Invalid provider HDR record")
    return row
def dimensions(data):
    if not data.startswith((b"#?RADIANCE",b"#?RGBE")):raise ValueError("Expected Radiance HDR, not tone-mapped JPEG")
    match=re.search(rb"(?m)^-Y (\d+) \+X (\d+)\r?$",data[:8192])
    if not match:raise ValueError("Unsupported panorama orientation")
    height,width=map(int,match.groups())
    if (width,height)!=(4096,2048):raise ValueError("Expected native 4K equirectangular HDR")
    return [width,height]
def verify(out,asset):
    if asset not in ASSETS:raise ValueError("Uncommissioned pure-sky asset")
    r=studio.read(out/"sky.json");meta=out/"provider.json";path=out/"sky.hdr"
    if r["asset"]!=asset or r["license"]!="CC0-1.0" or r["production_approved"] is not False or studio.digest(meta)!=r["metadata_sha256"]:raise ValueError("Changed sky receipt")
    row=select(studio.read(meta));data=path.read_bytes()
    if len(data)!=row["size"] or hashlib.md5(data).hexdigest()!=row["md5"].lower() or hashlib.sha256(data).hexdigest()!=r["sha256"] or dimensions(data)!=r["dimensions"]:raise ValueError("Changed sky bytes")
    if r['sha256']!=PINS[asset]:raise ValueError('HDR differs from independently reviewed 4K source')
    return r
def acquire(out,asset):
    if asset not in ASSETS:raise ValueError("Uncommissioned sky asset")
    if out.exists():return verify(out,asset)
    out.parent.mkdir(parents=True,exist_ok=True)
    metadata=json.loads(provider.request("https://api.polyhaven.com/files/"+asset,2*1024**2))
    row=select(metadata);data=provider.request(row["url"],row["size"])
    if len(data)!=row["size"] or hashlib.md5(data).hexdigest()!=row["md5"].lower():raise ValueError("Provider checksum mismatch")
    size=dimensions(data)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"sky";stage.mkdir()
        produce.write_json(stage/"provider.json",metadata);(stage/"sky.hdr").write_bytes(data)
        produce.write_json(stage/"sky.json",{"asset":asset,"source":"https://polyhaven.com/a/"+asset,"license":"CC0-1.0","provider_md5":row["md5"].lower(),"sha256":hashlib.sha256(data).hexdigest(),"metadata_sha256":studio.digest(stage/"provider.json"),"dimensions":size,"visual_approved":False,"historical_approved":False,"production_approved":False})
        verify(stage,asset);stage.rename(out)
    return verify(out,asset)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--asset",choices=ASSETS,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();print(json.dumps(acquire(a.out,a.asset)))
