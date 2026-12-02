"""Source-first wildlife intake. Only explicit authorized, locally acquired bytes.
No source download, generated anatomy, catalog approval, or scene promotion.
"""
import argparse,json,math,re,shutil,subprocess,tempfile,os,struct
from pathlib import Path
import studio,produce
LEDGER=studio.ROOT/"battles/rome/009-teutoburg-forest/art/wildlife-sources.json"
LICENSES={"CC0-1.0":"https://creativecommons.org/publicdomain/zero/1.0/",
          "CC-BY-4.0":"https://creativecommons.org/licenses/by/4.0/"}
MAX_BYTES=512*1024**2
def inspect_glb(path):
    # Reject mislabeled containers and network/external texture dependencies.
    with path.open("rb") as f:
        magic,version,total=struct.unpack("<4sII",f.read(12))
        if (magic,version,total)!=(b"glTF",2,path.stat().st_size):raise ValueError("Invalid GLB header")
        size,kind=struct.unpack("<I4s",f.read(8))
        if kind!=b"JSON" or not 0<size<=min(16*1024**2,total-20):raise ValueError("Invalid GLB JSON chunk")
        g=json.loads(f.read(size))
        if g.get("asset",{}).get("version")!="2.0" or not g.get("meshes") or not g.get("skins") or not g.get("animations"):
            raise ValueError("Expected glTF2 rigged animated model")
        for row in g.get("buffers",[])+g.get("images",[]):
            if "uri" in row and not row["uri"].startswith("data:"):raise ValueError("External glTF reference rejected")
    return g

def plan(inbox):
    records=studio.read(inbox/"intake.json")
    if records.get("schema")!=1 or not isinstance(records.get("assets"),list) or len(records["assets"])>12:raise ValueError("Bounded intake manifest required")
    ledger=studio.read(LEDGER);species={x["id"]:x for x in ledger["species"]}
    result=[];seen=set()
    for row in records["assets"]:
        ident=row["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}",ident) or ident in seen:raise ValueError("Invalid source ID")
        seen.add(ident)
        if row["species"] not in species or row["taxon"]!=species[row["species"]]["taxon"]:raise ValueError("Uncommissioned taxon")
        if row["license"] not in LICENSES or row.get("license_url")!=LICENSES[row["license"]]:raise ValueError("License not preapproved for intake")
        for k in ("creator","source_url","license_evidence_url","reviewer","acquisition_method"):
            if not isinstance(row.get(k),str) or not row[k].strip():raise ValueError("Missing provenance: "+k)
        if not all(row[k].startswith("https://") for k in ("source_url","license_evidence_url")):raise ValueError("Require original source and license URLs")
        if row.get("authorized_download") is not True or row.get("source_identity_reviewed") is not True or row.get("appearance")!="realistic-candidate":raise ValueError("Require authorized acquisition and explicit identity/appearance review")
        name=row["file"]
        if Path(name).name!=name or not name.lower().endswith(".glb"):raise ValueError("Use self-contained GLB; preserve original archives separately")
        file=inbox/name
        if file.is_symlink() or not file.is_file() or not 20<=file.stat().st_size<=MAX_BYTES or studio.digest(file)!=row["sha256"]:raise ValueError("Source bytes changed")
        inspect_glb(file)
        if not isinstance(row.get("landmarks"),dict):raise ValueError("Missing anatomical landmarks")
        expected={"ground","shoulder","nose","rump"} if species[row["species"]]["metric"]=="shoulder_height" else {"ground","nose","rump"}
        if species[row["species"]]["metric"]=="bill_tail_length":expected={"ground","bill_tip","tail_tip"}
        if set(row["landmarks"])!=expected:raise ValueError("Wrong anatomical landmark inventory")
        for item in row["landmarks"].values():
            if not isinstance(item.get("mesh"),str) or type(item.get("vertex")) is not int or item["vertex"]<0:raise ValueError("Landmarks must name actual mesh vertices")
        forward=row.get("forward")
        if forward not in ("+X","-X","+Y","-Y"):raise ValueError("Explicit Blender-space horizontal forward axis required")
        result.append({"source":row,"scale":species[row["species"]]})
    return {"ledger_sha256":studio.digest(LEDGER),"intake_sha256":studio.digest(inbox/"intake.json"),"assets":result}

def run(inbox,out,blender,expected):
    if plan(inbox)!=expected:raise ValueError("Intake changed")
    exe=shutil.which(blender)
    if not exe:raise ValueError("Existing Blender required")
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ)
    for k in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(k,None)
    for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS"):env[k]="2"
    results=[]
    for job in expected["assets"]:
        row=job["source"];key=produce.fingerprint({"job":job,"normalizer":studio.digest(studio.ROOT/"tools/blender_wildlife_normalize.py"),"blender":subprocess.check_output([exe,"--version"],env=env,text=True,timeout=30).splitlines()[0]})
        dest=out/key
        def verify():
            rec=studio.read(dest/"receipt.json")
            if rec.get("key")!=key or rec.get("source")!=row or rec.get("publication_approved") is not False:raise ValueError("Changed wildlife receipt")
            for name,sha in rec["files"].items():
                if Path(name).name!=name or studio.digest(dest/name)!=sha:raise ValueError("Changed wildlife output")
            return {"id":row["id"],"receipt":str(dest/"receipt.json"),"receipt_sha256":studio.digest(dest/"receipt.json")}
        if dest.exists():
            results.append(verify());continue
        if shutil.disk_usage(out).free<3*1024**3:raise ValueError("Insufficient wildlife storage")
        with tempfile.TemporaryDirectory(prefix=".wildlife-",dir=out) as td:
            stage=Path(td)/"entry";stage.mkdir();source=stage/"original.glb"
            shutil.copyfile(inbox/row["file"],source)
            if studio.digest(source)!=row["sha256"]:raise ValueError("Source changed during copy")
            produce.write_json(stage/"order.json",job)
            with (stage/"blender.log").open("w") as log:
                subprocess.run([exe,"--background","--threads","4","--python-exit-code","1","--python",str(studio.ROOT/"tools/blender_wildlife_normalize.py"),"--",str(stage)],env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=1800,check=True)
            measured=studio.read(stage/"measurement.json")
            if measured["publication_approved"] is not False or measured["output_sha256"]!=studio.digest(stage/"normalized.glb"):raise ValueError("Missing normalized witness")
            produce.write_json(stage/"receipt.json",{"key":key,"source":row,"files":{p.name:studio.digest(p) for p in stage.iterdir() if p.is_file()},"visual_approved":False,"historical_approved":False,"publication_approved":False})
            stage.rename(dest)
        results.append(verify())
    return {"candidates":results,"production_approved":0}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--inbox",type=Path,required=True);p.add_argument("--out",type=Path);p.add_argument("--blender",default="blender");p.add_argument("--launch",action="store_true");a=p.parse_args()
    expected=plan(a.inbox);print(json.dumps(expected,indent=2))
    if a.launch:
        if a.out is None:raise ValueError("Output required")
        if a.inbox.resolve() in a.out.resolve().parents or a.out.resolve() in a.inbox.resolve().parents or a.out.resolve()==a.inbox.resolve():raise ValueError("Separate output required")
        print(run(a.inbox,a.out,a.blender,expected))
