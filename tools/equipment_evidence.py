"""Validate archaeological visual-reference metadata; never approve assets automatically."""
import json,re,argparse,hashlib
from pathlib import Path

HEX=re.compile(r"[0-9a-f]{64}\Z")
def validate(data):
    if data.get("schema")!=1 or data.get("episode")!="009-teutoburg-forest" or data.get("publication_approved") is not False:
        raise ValueError("Invalid episode evidence ledger")
    sources={}
    for s in data["sources"]:
        ident=s["id"]
        if not ident or ident in sources or not s["url"].startswith("https://") or not s["institution"] or not s["title"] or not s["access"]:
            raise ValueError("Invalid or duplicate institutional source")
        if "receipt" in s:
            receipt=s["receipt"]
            if not HEX.fullmatch(receipt["sha256"]) or type(receipt["bytes"]) is not int or receipt["bytes"]<=0 or type(receipt["pdf_pages"]) is not int or receipt["pdf_pages"]<=0 or not receipt["rights"]:
                raise ValueError("Invalid source receipt")
        sources[ident]=s
    seen=set()
    for ref in data.get("reviewed_visual_references",[]):
        if ref["id"] in seen or ref["source"] not in sources or "receipt" not in sources[ref["source"]]:
            raise ValueError("Missing reviewed source receipt or duplicate reference")
        if not all(isinstance(ref.get(k),str) and ref[k].strip() for k in ("locator","observation","interpretation_limit")):
            raise ValueError("Missing source locator or interpretation limit")
        if ref.get("state")!="reference-reviewed" or ref.get("production_approved") is not False:
            raise ValueError("Reference review does not approve an asset")
        seen.add(ref["id"])
    if data.get("approved_assets")!=[]:
        raise ValueError("No production approval contract implemented")
    return {"sources":len(sources),"reviewed_visual_references":len(seen),"approved_assets":0}

def verify_original(data,source_id,path):
    validate(data)
    source=next(s for s in data["sources"] if s["id"]==source_id)
    receipt=source["receipt"]
    if path.stat().st_size!=receipt["bytes"]:raise ValueError("Original size mismatch")
    with path.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024**2),b""):h.update(block)
    if h.hexdigest()!=receipt["sha256"]:raise ValueError("Original hash mismatch")
    return receipt["sha256"]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path);p.add_argument("--source");p.add_argument("--original",type=Path)
    a=p.parse_args();data=json.loads(a.ledger.read_text(encoding="utf-8"))
    print(json.dumps(validate(data)))
    if bool(a.source)!=bool(a.original):p.error("Provide both --source and --original")
    if a.original:print(verify_original(data,a.source,a.original))
