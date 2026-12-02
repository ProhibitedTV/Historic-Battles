"""Acquire artist-authored anatomy without starting a procedural generator."""
import json,struct,zipfile,tempfile
from pathlib import Path
import argparse,studio,produce
import external_source_acquisition as ext
LEDGER=ext.CAT.with_name("cast-source-orders.json")
def run(out):
    ext.HOSTS.update({"mirror.blender.org","download.blender.org","www.innerscene.com","files.innerscene.com"})
    out.mkdir(parents=True,exist_ok=True);results={};errors={}
    for row in studio.read(LEDGER)["orders"]:
        dest=out/row["id"]
        try:
            if dest.exists():raise ValueError("Preserve existing source; use new audition namespace")
            with tempfile.TemporaryDirectory(dir=out) as td:
                stage=Path(td)/"source";stage.mkdir()
                path=stage/row["file"];ext.fetch(row["url"],path,96*1024**2)
                if row.get("sha256") and studio.digest(path)!=row["sha256"]:raise ValueError("Changed authored source bytes")
                if path.suffix==".zip":
                    with zipfile.ZipFile(path) as z:
                        inventory=[{"name":i.filename,"bytes":i.file_size} for i in z.infolist()]
                        if not any(x["name"].endswith(".blend") for x in inventory):raise ValueError("No authored Blender anatomy")
                        summary={"archive_inventory":inventory}
                else:
                    with path.open("rb") as f:
                        magic,version,n=struct.unpack("<4sII",f.read(12));size,typ=struct.unpack("<I4s",f.read(8))
                        if (magic,version,n)!=(b"glTF",2,path.stat().st_size) or typ!=b"JSON" or size>16*1024**2:raise ValueError("Invalid GLB")
                        g=json.loads(f.read(size))
                    if not g.get("skins") or not g.get("meshes"):raise ValueError("Missing authored rig")
                    if any("uri" in x and not x["uri"].startswith("data:") for x in g.get("images",[])+g.get("buffers",[])):raise ValueError("External glTF dependency")
                    summary={"joints":[len(x["joints"]) for x in g["skins"]],"meshes":len(g["meshes"]),"images":len(g.get("images",[])),"animations":len(g.get("animations",[]))}
                receipt={"source":row,"sha256":studio.digest(path),"summary":summary,"visual_approved":False,"production_approved":False}
                produce.write_json(stage/"receipt.json",receipt);stage.rename(dest);results[row["id"]]=receipt
        except Exception as exc:errors[row["id"]]=str(exc)
    produce.write_json(out/"report.json",{"acquired":results,"failed":errors})
    if errors:raise RuntimeError("Partial cast source acquisition")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);run(p.parse_args().out)
