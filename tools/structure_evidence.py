"""Fail-closed episode policy for structures in event reconstruction."""
import hashlib,json
from pathlib import Path
def load(folder):
    path=folder/"research/structure-evidence-policy.json"
    raw=path.read_bytes();p=json.loads(raw)
    if p["schema"]!=1 or p["episode"]!="009-teutoburg-forest" or p["publication_approved"] is not False:raise ValueError("Invalid structure evidence policy")
    if p["approved_event_structures"]!=[]:raise ValueError("No reviewed event structure approvals have been implemented")
    return {"sha256":hashlib.sha256(raw).hexdigest(),"policy":p}
def require_event_structure(folder,asset_id):
    p=load(folder)["policy"]
    if asset_id not in p["approved_event_structures"]:raise ValueError("Structure held for site-specific historical evidence: "+str(asset_id))
