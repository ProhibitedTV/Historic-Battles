"""Serial native 4K candidate reviews. No simulated historical action or crowd escalation."""
import argparse,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
import archaeology_night as art
import gpu_ownership,studio,produce,production_quality as quality
import supplemental_campaign as stages
import historical_weather as weather,film_readiness,stage_character

ROOT=studio.ROOT
ARTIFACT=15542737443
ARCHIVE_SHA="345362bbaf784b06923d273c9e697b7959f66a199aae1e2956b58fb90b377a7b"
ACTOR_SHA="8d6bb5ee65509ef1df22f7a9a9e163a45f34fa358257b4606f7d544518c3c4e1"
WIDTH,HEIGHT=3840,2160

def limited_environment():
    env=dict(os.environ)
    for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        env[key]="2"
    return env

def require_space(archive,scratch,frames=36):
    # Worst-case uncompressed RGBA plus warmup; reserve 3 GiB local
    # for OS and imports and leave at least 8 GiB on archive.
    needed=3*1024**3+(frames+16)*WIDTH*HEIGHT*4
    if shutil.disk_usage(scratch).free<needed:raise RuntimeError("Insufficient local scratch for full-quality native capture")
    if shutil.disk_usage(archive).free<8*1024**3:raise RuntimeError("Insufficient archive headroom")

def acquire_actor(archive,source,allow_gh):
    if not archive.is_file():
        if not allow_gh or not shutil.which("gh"):
            raise ValueError("Sealed drape archive unavailable; provide existing archive or authenticated gh")
        tmp=archive.with_suffix(".partial")
        if tmp.exists():raise ValueError("Previous partial artifact retained: "+str(tmp))
        with tmp.open("xb") as f:
            subprocess.run(["gh","api","repos/ProhibitedTV/Historic-Battles/actions/artifacts/"+str(ARTIFACT)+"/zip"],stdout=f,check=True,stdin=subprocess.DEVNULL,timeout=600)
        if art.digest(tmp)!=ARCHIVE_SHA:raise ValueError("Artifact archive checksum mismatch")
        tmp.rename(archive)
    if art.digest(archive)!=ARCHIVE_SHA:raise ValueError("Sealed drape archive checksum mismatch")
    source.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for name in ("tunic.glb","tunic.json"):
            info=z.getinfo("draped/"+name)
            if info.file_size>512*1024**2:raise ValueError("Unexpected sealed source size")
            target=source/name
            if not target.exists():
                tmp=target.with_suffix(".partial")
                with z.open(info) as src,tmp.open("xb") as dst:shutil.copyfileobj(src,dst,1024*1024)
                tmp.rename(target)
            with z.open(info) as f:
                import hashlib
                h=hashlib.sha256()
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            if h.hexdigest()!=art.digest(target):raise ValueError("Extracted source changed")
    if art.digest(source/"tunic.glb")!=ACTOR_SHA:raise ValueError("Unexpected original character geometry")
    return source/"tunic.glb"

def run(a):
    art.verify_checkout(a.revision)
    import datetime
    from zoneinfo import ZoneInfo
    if not a.idle_confirmed or 7<=datetime.datetime.now(ZoneInfo("America/Denver")).hour<19:raise ValueError("Evening GPU idle confirmation required")
    out=a.out.resolve();scratch=a.scratch.resolve()
    if not os.path.ismount("/mnt/z") or not out.is_relative_to(Path("/mnt/z")):raise ValueError("NAS archive mount required")
    if not scratch.parent.is_dir() or not out.parent.is_dir():raise ValueError("Missing archive or scratch parent")
    for path in (a.inputs,a.forest,a.config,a.campaign):
        src=path.resolve()
        for dest in (out,scratch):
            if dest==src or dest in src.parents or src in dest.parents:raise ValueError("Source/output overlap")
    if out==scratch or out in scratch.parents or scratch in out.parents:raise ValueError("Separate archive and scratch")
    c=studio.read(a.config)
    if type(c.get("min_vram")) is not int or c["min_vram"]<6144:raise ValueError("Invalid VRAM gate")
    env=limited_environment()
    godot=c["godot"]
    if c.get("windows_godot"):
        exe=Path(c["windows_godot"])
        if not exe.is_file():raise ValueError("Windows Godot unavailable")
        env["HISTORIC_BATTLES_WINDOWS_GODOT"]=str(exe)
        godot=str(ROOT/"tools/godot_wsl_bridge.py")
    if not shutil.which(godot):raise ValueError("Godot executable unavailable")
    if not subprocess.check_output([godot,"--version"],env=env,text=True,timeout=30).strip().startswith("4.7.2.stable"):raise ValueError("Wrong native engine")
    for name in ("ffmpeg","ffprobe"):
        if not shutil.which(name) or Path(shutil.which(name)).resolve()!=Path(c[name]).resolve():raise ValueError("Configured/PATH dependency mismatch: "+name)
    receipt=a.campaign/"preview/complete.json"
    sealed=studio.read(receipt)
    if sealed.get("state")!="complete-candidate" or "preview.mp4" not in sealed.get("files",{}):raise ValueError("Complete frozen excerpt first")
    for name,sha in sealed["files"].items():
        path=(receipt.parent/name).resolve();path.relative_to(receipt.parent.resolve())
        if art.digest(path)!=sha:raise ValueError("Frozen excerpt changed")
    soil=a.inputs/"sourced/forest-ground";terrain=a.inputs/"survey/raw"
    from survey_cinematic import PIN
    if art.digest(terrain/"dgm1_32_438_5804_1_ni_2017.tif")!=PIN:raise ValueError("Changed terrain")
    material=studio.read(soil/"material.json")
    quality.require_scan(material,"Ground053")
    for name,sha in material["files"].items():
        if art.digest(soil/name)!=sha:raise ValueError("Changed soil map")
    forest=studio.read(a.forest/"forest.json")
    quality.require_scan(forest["spec"]["bark"],"Bark001")
    for row in forest["trees"]:
        path=(a.forest/row["file"]).resolve();path.relative_to(a.forest.resolve())
        if art.digest(path)!=row["sha256"]:raise ValueError("Changed forest geometry")
    plan={"revision":a.revision,"config_sha256":art.digest(a.config),"preview_sha256":art.digest(receipt),"forest_sha256":art.digest(a.forest/"forest.json"),"soil_sha256":art.digest(soil/"material.json"),"terrain_sha256":PIN,"resolution":[WIDTH,HEIGHT],"actor_source_sha256":ACTOR_SHA,"publication_approved":False}
    token=gpu_ownership.acquire()
    try:
        out.mkdir(exist_ok=True);scratch.mkdir(exist_ok=True)
        manifest=out/"plan.json"
        if manifest.exists() and studio.read(manifest)!=plan:raise ValueError("Review plan differs; preserve existing namespace")
        if not manifest.exists():art.write(manifest,plan)
        art.write(out/"full-film-readiness.json",film_readiness.inspect(studio.episode_folder("009-teutoburg-forest")))
        status={}
        def record(name,state,**extra):
            status[name]={"state":state,**extra}
            art.write(out/"review-status.json",{"stages":status,"full_documentary_approved":False,"publication_approved":False})
        def attempt(name,frames,action,extra=None):
            gpu_ownership.assert_owned();art.verify_checkout(a.revision)
            # Resource failures abort before any new GPU work; an artistic
            # failure is isolated and its bytes survive subsequent attempts.
            require_space(out,scratch,frames)
            art.gpu_gate(c)
            key=produce.fingerprint([plan,name,frames,extra])
            record(name,"running")
            try:
                dest=stages.stage(out,scratch,name,key,action)
                record(name,"complete-candidate",receipt_sha256=art.digest(dest/"stage-complete.json"))
                return dest
            except Exception as exc:
                local=scratch/name
                if local.exists():
                    recovery=out/"failed";recovery.mkdir(exist_ok=True);i=1
                    while (recovery/f"{name}-{i:04d}").exists():i+=1
                    target=recovery/f"{name}-{i:04d}"
                    from survey_cinematic import copy_tree_bytes
                    copy_tree_bytes(local,target)
                    if stages.inventory(local,ignore_cache=True)!=stages.inventory(target):raise RuntimeError("Failed evidence transfer mismatch")
                    shutil.rmtree(local)
                record(name,"failed",error=str(exc));print("REVIEW FAILED",name,str(exc),flush=True)
                return None
        def capture(local,frames=24,weather_name=None,actor=None,full=False):
            cmd=[sys.executable,str(ROOT/"tools/survey_cinematic.py"),"--source",str(terrain),"--soil",str(soil),"--forest",str(a.forest),"--godot",godot,"--out",str(local),"--width",str(WIDTH),"--height",str(HEIGHT),"--frames",str(frames),"--view","2","--enhanced","--paced"]
            if weather_name:cmd.extend(["--historical-weather",weather_name])
            if actor:
                cmd.extend(["--character",str(actor),"--directed-continuity"])
                if full:cmd.append("--full-body")
            subprocess.run(cmd,env=env,check=True,stdin=subprocess.DEVNULL)
            report=studio.read(local/"acceptance.json")
            quality.validate(report,local/"survey-study.mp4",frames,WIDTH,HEIGHT,weather_review=bool(weather_name))
            if weather_name:weather.validate_native(report["historical_weather"],report["historical_weather_native"])
            if actor and report["character_candidate"]["original_sha256"]!=ACTOR_SHA:raise ValueError("Changed native character source")
        baseline=attempt("woodland-baseline",24,lambda local:capture(local))
        for name in ("overcast","storm"):
            def render(local,name=name):
                capture(local,weather_name=name)
                if baseline:weather.compare(baseline,local,name)
            attempt("woodland-"+name,24,render,{"baseline":art.digest(baseline/"stage-complete.json") if baseline else None})
        # Reuse the exact existing artifact, never regenerate a VAT or model.
        try:
            require_space(out,scratch)
            raw=acquire_actor(out/"sealed-tunic.zip",out/"sealed-tunic",a.acquire_sealed)
            key=produce.fingerprint([plan,"staged-actor",ACTOR_SHA])
            actor=stages.stage(out,scratch,"staged-actor",key,lambda local:stage_character.split(raw,local,fine_textile=True))
        except Exception as exc:
            record("staged-actor","blocked",error=str(exc));actor=None
        if actor:
            record("staged-actor","complete-candidate",receipt_sha256=art.digest(actor/"stage-complete.json"))
            for name,full in (("character-full-body",True),("character-portrait",False)):
                attempt(name,36,lambda local,full=full:capture(local,36,"overcast",actor,full),{"actor_stage":art.digest(actor/"stage-complete.json")})
        else:
            for name in ("character-full-body","character-portrait"):record(name,"blocked",error="Exact staged character unavailable")
        art.verify_checkout(a.revision)
        art.write(out/"quality-night-complete.json",{"revision":a.revision,"stages":status,"state":"complete-candidate-review" if all(v["state"]=="complete-candidate" for v in status.values()) else "partial-candidate-review","full_documentary_approved":False,"publication_approved":False})
    finally:gpu_ownership.release(token)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","inputs","forest","campaign","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--revision",required=True);p.add_argument("--idle-confirmed",action="store_true");p.add_argument("--acquire-sealed",action="store_true")
    run(p.parse_args())
