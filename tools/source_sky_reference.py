"""Separate higher-resolution and storm reference intake, never a render source."""
import hashlib,json,re,argparse
from pathlib import Path
import source_botanical as provider,studio,produce
CANDIDATES={"overcast-soil-8k":("overcast_soil_puresky","8k",8192,4096,"26570377f6ce8eec5ee6d0d789527b6d"),"approaching-storm-reference":("approaching_storm","4k",4096,2048,None)}
def acquire(out,name):
    asset,res,w,h,pin=CANDIDATES[name]
    meta=json.loads(provider.request("https://api.polyhaven.com/files/"+asset,2*1024**2))
    row=meta["hdri"][res]["hdr"];provider.trusted(row["url"])
    if not 0<row["size"]<=128*1024**2 or not re.fullmatch("[a-fA-F0-9]{32}",row["md5"]) or (pin and pin!=row["md5"].lower()):raise ValueError("Unexpected higher-resolution reference")
    data=provider.request(row["url"],row["size"])
    if len(data)!=row["size"] or hashlib.md5(data).hexdigest()!=row["md5"].lower() or not data.startswith(b"#?RADIANCE") or not re.search(rb"(?m)^-Y "+str(h).encode()+rb" \+X "+str(w).encode()+rb"\r?$",data[:8192]):raise ValueError("Invalid reference bytes")
    out.mkdir(parents=True);(out/"reference.hdr").write_bytes(data);produce.write_json(out/"provider.json",meta)
    r={"asset":asset,"dimensions":[w,h],"provider_md5":row["md5"],"sha256":studio.digest(out/"reference.hdr"),"license":"CC0-1.0","reference_only":True,"visual_approved":False,"production_approved":False,"modern_horizon_review_required":name=="approaching-storm-reference"}
    produce.write_json(out/"reference.json",r);return r
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--name",choices=CANDIDATES,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();print(acquire(a.out,a.name))
