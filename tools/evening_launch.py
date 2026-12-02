"""One manually launched evening queue: sealed 4K excerpt first, independent art second."""
import argparse,datetime,json,os,subprocess,sys,shutil
from pathlib import Path
from zoneinfo import ZoneInfo
import archaeology_night as art

ROOT=Path(__file__).resolve().parents[1]
FROZEN=art.FROZEN
EPISODE="009-teutoburg-forest"
def checkout(path):
    return subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()
def verify_frozen(path):
    if checkout(path)!=FROZEN:raise ValueError("Frozen worktree does not match commissioned revision")
    if subprocess.check_output(["git","-C",str(path),"status","--porcelain","--untracked-files=no"],text=True).strip():raise ValueError("Frozen worktree modified")
def paths(root,prod):
    return {"config":prod/"film-local-verified.json",
            "audio":prod/"teutoburg-editorial-night-002",
            "inputs":prod/"teutoburg-film-pilot-001",
            "forest":prod/"woodland-v3-review-001"/"forest",
            "campaign":prod/"teutoburg-frozen-film-038e42b",
            "out":prod/"teutoburg-frozen-unused-experiments-038e42b",
            "scratch":root.parent/"Historic-Battles-Film-Scratch-038e42b",
            "source":prod/"film-only-unused-human-source"}
def validate_paths(p):
    for key in ("config","audio","inputs","forest"):
        if not p[key].exists():raise ValueError("Missing recorded "+key+" path: "+str(p[key]))
    required=[p["audio"]/"audio-night-complete.json",p["inputs"]/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif",p["inputs"]/"sourced/forest-ground/material.json",p["forest"]/"forest.json"]
    for file in required:
        if not file.is_file():raise ValueError("Missing sealed input: "+str(file))
    # --source is an unused required argument of the frozen dispatcher in
    # film-only mode. Do not acquire human models or create a fake source.
    if not p["scratch"].parent.is_dir():raise ValueError("Missing local scratch parent")
def film_command(frozen,p):
    cmd=[sys.executable,str(frozen/"tools/production_dispatch.py"),"--expected-revision",FROZEN,"--film-only","--idle-confirmed"]
    for k in ("config","audio","inputs","forest","campaign","out","scratch","source"):
        cmd.extend(["--"+k,str(p[k])])
    return cmd
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision",required=True)
    parser.add_argument("--original",type=Path,required=True)
    parser.add_argument("--production",type=Path,default=Path("/mnt/z/Historic-Battles/Production"))
    parser.add_argument("--launch",action="store_true")
    parser.add_argument("--idle-confirmed",action="store_true")
    parser.add_argument("--film-only",action="store_true",help="Skip independent review lanes after the sealed excerpt")
    parser.add_argument("--acquire-sealed",action="store_true",help="Permit authenticated gh download of exact existing character artifact")
    args=parser.parse_args()
    art.verify_checkout(args.revision)
    original=args.original.resolve();prod=args.production.resolve();p=paths(original,prod)
    frozen=original.parent/"Historic-Battles-Frozen-038e42b"
    print(json.dumps({"candidate":args.revision,"frozen":FROZEN,"paths":{k:str(v) for k,v in p.items()},"frozen_worktree":str(frozen),"launch":args.launch,"full_documentary_approved":False},indent=2),flush=True)
    validate_paths(p)
    config=json.loads(p["config"].read_text(encoding="utf-8"))
    if config.get("episode")!=EPISODE or config.get("min_vram",0)<6144:raise ValueError("Verified config required")
    if not args.launch:return
    # WSL child processes inherit conservative CPU affinity and priority.
    # Windows Godot remains subject to its native GPU/driver scheduling.
    if hasattr(os,"sched_getaffinity"):
        cpus=sorted(os.sched_getaffinity(0))
        if len(cpus)>4:os.sched_setaffinity(0,set(cpus[:max(4,len(cpus)//2)]))
    if hasattr(os,"nice"):os.nice(10)
    for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[name]="2"
    if not args.idle_confirmed:raise ValueError("Confirm all other GPU jobs idle")
    if 7<=datetime.datetime.now(ZoneInfo("America/Denver")).hour<19:raise ValueError("Launch after 19:00 Mountain")
    if not os.path.ismount("/mnt/z") or not prod.is_relative_to(Path("/mnt/z")):raise ValueError("NAS mount required")
    if shutil.disk_usage(prod).free<8*1024**3:raise ValueError("At least 8 GiB archive headroom")
    # Create the frozen worktree using WSL Git, never Windows Git worktree
    # metadata that would contain a drive-letter gitdir path.
    if not frozen.exists():
        subprocess.run(["git","-C",str(original),"-c","core.autocrlf=false","-c","core.filemode=false","worktree","add","--detach",str(frozen),FROZEN],check=True)
    verify_frozen(frozen)
    original_config=p["config"]
    if config.get("windows_godot"):
        bridge=frozen/"tools/godot_wsl_bridge.py"
        if not bridge.is_file() or not os.access(bridge,os.X_OK):raise ValueError("Frozen bridge not executable on WSL worktree")
        if not Path(config["windows_godot"]).is_file():raise ValueError("Configured Windows Godot executable missing")
        # Only the bridge path changes. Preserve the original verified config
        # and all of its model, executable and quality settings.
        derived=dict(config,godot=str(bridge))
        target=prod/"film-local-frozen-038e42b.json"
        if target.exists():
            if json.loads(target.read_text(encoding="utf-8"))!=derived:raise ValueError("Existing frozen configuration differs; preserve prior campaign")
        else:art.write(target,derived)
        p["config"]=target
    p["scratch"].mkdir(exist_ok=True)
    status=prod/("evening-"+args.revision[:12]+".json")
    def mark(state,**extra):
        art.write(status,{"state":state,"candidate_revision":args.revision,"frozen_revision":FROZEN,"publication_approved":False,**extra})
    try:
        mark("preflight")
        cmd=film_command(frozen,p)
        subprocess.run(cmd+["--preflight-only"],check=True)
        mark("rendering-sealed-excerpt")
        subprocess.run(cmd,check=True)
        receipt=p["campaign"]/"preview/complete.json"
        result=json.loads(receipt.read_text(encoding="utf-8"))
        if result.get("state")!="complete-candidate" or "preview.mp4" not in result.get("files",{}):raise ValueError("No sealed excerpt")
        for name,sha in result["files"].items():
            path=(receipt.parent/name).resolve()
            path.relative_to(receipt.parent.resolve())
            if art.digest(path)!=sha:raise ValueError("Changed excerpt bytes: "+name)
        mark("sealed-excerpt-complete",video=str(receipt.parent/"preview.mp4"))
        if args.film_only:return
        # Each independent lane acquires the shared lock after the previous
        # child exits. A normal failure retains evidence and does not invalidate
        # the already sealed film. Interruptions still abort the queue.
        errors={}
        review=prod/("teutoburg-quality-"+args.revision[:12])
        local=ROOT.parent/("Historic-Battles-Quality-Scratch-"+args.revision[:12])
        cmd=[sys.executable,str(ROOT/"tools/quality_night.py"),"--config",str(original_config),"--inputs",str(p["inputs"]),"--forest",str(p["forest"]),"--campaign",str(p["campaign"]),"--out",str(review),"--scratch",str(local),"--revision",args.revision,"--idle-confirmed"]
        if args.acquire_sealed:cmd.append("--acquire-sealed")
        mark("native-quality-review",video=str(receipt.parent/"preview.mp4"))
        try:
            subprocess.run(cmd,check=True)
            result=json.loads((review/"quality-night-complete.json").read_text(encoding="utf-8"))
            if result["state"]!="complete-candidate-review":errors["quality"]="Partial quality review; see review-status.json"
        except subprocess.CalledProcessError as exc:errors["quality"]=str(exc)
        mark("archaeology-review",video=str(receipt.parent/"preview.mp4"),errors=errors)
        try:
            subprocess.run([sys.executable,str(ROOT/"tools/archaeology_night.py"),"--config",str(original_config),"--out",str(prod),"--revision",args.revision,"--launch","--idle-confirmed"],check=True)
        except subprocess.CalledProcessError as exc:errors["archaeology"]=str(exc)
        mark("partial-candidate-queue" if errors else "candidate-queue-complete",video=str(receipt.parent/"preview.mp4"),errors=errors)
        if errors:raise SystemExit(2)
    except Exception as exc:
        mark("failed",error=str(exc),sealed_excerpt_receipt=str(p["campaign"]/"preview/complete.json"))
        raise
if __name__=="__main__":main()
