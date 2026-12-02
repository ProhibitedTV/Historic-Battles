"""One unattended entry point: sealed narrated PNG preview before optional studies."""
import argparse,datetime,shutil,subprocess,importlib,os,re
from pathlib import Path
from zoneinfo import ZoneInfo
import gpu_ownership,preview_campaign,supplemental_campaign,studio,film_pipeline as fp
import narrated_preview as preview,render_finish

def require_start(now=None, *, editorial_daytime_approved=False):
    now=now or datetime.datetime.now(ZoneInfo("America/Denver"))
    if now.tzinfo is None:raise ValueError("Timezone-aware clock required")
    local=now.astimezone(ZoneInfo("America/Denver"))
    # Overnight continuation is allowed until 07:00; no new daytime execution.
    if 7<=local.hour<19 and editorial_daytime_approved is not True:raise ValueError("Anubis production is withheld until 19:00 Mountain")

def check_revision(actual,expected):
    if not re.fullmatch(r"[0-9a-f]{40}",expected or "") or actual!=expected:
        raise ValueError("Exact commissioned Git revision required")

def runtime(c,scratch):
    # The survey renderer calls ffmpeg/ffprobe by PATH; refuse mixed binaries.
    for name in ("ffmpeg","ffprobe"):
        configured=shutil.which(c[name]);implicit=shutil.which(name)
        if not configured or not implicit or Path(configured).resolve()!=Path(implicit).resolve():
            raise ValueError("Configured and PATH dependency differ: "+name)
    render_finish.preflight(c["ffmpeg"])
    if c.get("windows_godot"):
        os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=str(Path(c["windows_godot"]).resolve())
        if not Path(c["windows_godot"]).is_file():raise ValueError("Missing Windows Godot executable")
        if not shutil.which("wslpath"):raise ValueError("Missing Windows path translation")
        windows_path=subprocess.check_output(["wslpath","-w",str(scratch)],text=True).strip()
        if not re.match(r"^[A-Za-z]:",windows_path):
            raise ValueError("Windows renderer scratch must be drive-backed")
    version=subprocess.check_output([c["godot"],"--version"],text=True,timeout=30).strip()
    if not re.match(r"^4\.7\.2[.-]stable(?:[.\s(]|$)",version):raise ValueError("Unexpected native Godot version: "+version)
    return version

def check_source_paths(a,campaign,scratch,out):
    for dest in (campaign,scratch,out):
        for src in (a.inputs.resolve(),a.forest.resolve(),a.audio.resolve(),a.source.resolve()):
            if dest==src or dest in src.parents or src in dest.parents:raise ValueError("Source/output overlap: "+str(src))
    for dest in (campaign,out):
        if not dest.parent.is_dir():raise ValueError("Missing archive parent: "+str(dest.parent))

def require_scratch(available,shots):
    needed=max(max(2*1024**3,(row["frames"]+render_finish.WARMUP)*3840*2160*4)+1024**3 for row in shots)
    if available<needed:raise ValueError("Insufficient scratch for sealed shot plan")
    return needed

def preflight_sources(a, c, campaign, scratch):
    import production_quality as quality,survey_cinematic as survey
    src=a.inputs.resolve();forest=a.forest.resolve()
    window,files,brief=preview.sealed_audio(a.audio.resolve())
    if studio.digest(src/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif")!=survey.PIN:raise ValueError("Changed survey tile")
    soil=src/"sourced/forest-ground";record=studio.read(soil/"material.json")
    quality.require_scan(record,"Ground053")
    for name,pin in record["files"].items():
        if studio.digest(soil/name)!=pin:raise ValueError("Changed terrain material")
    record=studio.read(forest/"forest.json")
    quality.require_scan(record["spec"]["bark"],"Bark001")
    for row in record["trees"]:
        path=(forest/row["file"]).resolve();path.relative_to(forest)
        if studio.digest(path)!=row["sha256"]:raise ValueError("Changed tree candidate")
    available=shutil.disk_usage(scratch).free
    plan=campaign/"preview/plan.json"
    max_frames=studio.read(plan)["max_frames"] if plan.is_file() else min(180,(available-3*1024**3)//(3840*2160*4)-render_finish.WARMUP)
    shots=preview.shot_plan(window["frames"],max_frames)
    needed=require_scratch(available,shots)
    if shutil.disk_usage(campaign.parent).free<8*1024**3:raise ValueError("Insufficient archive headroom")
    return {"preview_frames":window["frames"],"shots":len(shots),"scratch_free_bytes":available,"scratch_required_bytes":needed,"audio_files":len(files),"tree_variants":len(record["trees"])}

def run(a):
    require_start()
    if not a.idle_confirmed:raise ValueError("Explicit GPU idle confirmation required")
    campaign=a.campaign.resolve();scratch=a.scratch.resolve();out=a.out.resolve()
    for x,y in ((campaign,scratch),(out,scratch),(campaign,out)):
        if x==y or x in y.parents or y in x.parents:raise ValueError("Separate film, experiments and scratch")
    if not scratch.is_dir():raise ValueError("Existing scratch parent required")
    check_source_paths(a,campaign,scratch,out)
    c=studio.read(a.config)
    for name in ("numpy","rasterio","PIL"):
        try:importlib.import_module(name)
        except ImportError as exc:raise ValueError("Missing production Python dependency: "+name) from exc
    for exe in (c["godot"],c["ffmpeg"],c["ffprobe"],"nvidia-smi"):
        if not shutil.which(exe):raise ValueError("Missing executable dependency: "+exe)
    revision=fp.tracked_revision()
    check_revision(revision,a.expected_revision)
    token=gpu_ownership.acquire()
    try:
        rows=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.free","--format=csv,noheader"],text=True).strip().splitlines()
        if len(rows)!=1 or "RTX 3060" not in rows[0]:raise ValueError("Expected one dedicated RTX 3060")
        processes=subprocess.check_output(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader"],text=True).strip()
        if processes and processes.lower()!="no running processes found":raise ValueError("GPU compute processes active or query unavailable: "+processes)
        preview.gpu_gate(c)
        print("PRODUCTION GPU",rows[0],"ENGINE",runtime(c,scratch),flush=True)
        print("PREFLIGHT VERIFIED",preflight_sources(a,c,campaign,scratch),flush=True)
        if a.preflight_only:return
        preview_campaign.main(argparse.Namespace(config=a.config,audio=a.audio,inputs=a.inputs,forest=a.forest,out=campaign,scratch=scratch/"film",idle_confirmed=True))
        receipt=campaign/"preview/complete.json"
        record=studio.read(receipt)
        if record.get("state")!="complete-candidate" or "preview.mp4" not in record.get("files",{}):
            raise ValueError("No sealed narrated video")
        for name,digest in record["files"].items():
            if studio.digest(receipt.parent/name)!=digest:raise ValueError("Changed film delivery")
        if fp.tracked_revision()!=revision:raise ValueError("Checkout changed after film")
        gpu_ownership.assert_owned()
        if a.film_only:return
        a.scratch=scratch/"experiments"
        supplemental_campaign.run(a)
    finally:gpu_ownership.release(token)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","audio","campaign","inputs","forest","source","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    for name in ("eyes","botanical","photographic","diversity","raw-delivery"):p.add_argument("--"+name,type=Path)
    for flag in ("natural-groves","strand-hair","relaxed-portrait","lighting47","acquire-human","acquire-eyes","acquire-botanical","acquire-photographic","acquire-diversity","idle-confirmed"):p.add_argument("--"+flag,action="store_true")
    p.add_argument("--expected-revision",required=True)
    p.add_argument("--film-only",action="store_true")
    p.add_argument("--preflight-only",action="store_true",help="Verify evening machine and primary inputs without capture")
    p.add_argument("--blender",default="/usr/bin/blender")
    p.add_argument("--max-count",type=int,choices=(1024,10000,38720),default=10000)
    a=p.parse_args()
    if a.strand_hair and not a.eyes:p.error("--strand-hair requires --eyes")
    run(a)
