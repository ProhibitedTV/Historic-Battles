"""Bounded first-look art production; local explicit launch, no model installation."""
import argparse,datetime,json,os,re,shutil,subprocess,sys
from pathlib import Path
import studio,produce,art,character_orders,storyboard
EPISODE="009-teutoburg-forest"

def spec(folder):
    data=studio.read(folder/"art"/"first-look.json")
    ids=data["character_ids"]
    jobs={j["id"]:j for j in character_orders.jobs(folder)}
    if data["schema"]!=1 or data["episode"]!=folder.name or len(ids)!=len(set(ids)) or not set(ids)<=set(jobs):
        raise ValueError("Invalid first-look specification")
    return data

def find_sdxl(pin=None):
    from huggingface_hub import snapshot_download
    if pin and not re.fullmatch("[a-f0-9]{40}",pin):raise ValueError("Use exact cached revision")
    path=Path(snapshot_download(art.MODEL,revision=pin,local_files_only=True))
    if not re.fullmatch("[a-f0-9]{40}",path.name) or (pin and path.name!=pin):
        raise ValueError("Cannot resolve exact cached snapshot")
    required=("model_index.json","unet/config.json","vae/config.json","text_encoder/config.json","text_encoder_2/config.json","tokenizer/tokenizer_config.json","tokenizer_2/tokenizer_config.json","scheduler/scheduler_config.json")
    missing=[n for n in required if not (path/n).is_file()]
    for component in ("unet","vae","text_encoder","text_encoder_2"):
        if not list((path/component).glob("*.fp16.safetensors")):missing.append(component+" fp16 weights")
    if missing:raise ValueError("Missing cached SDXL files: "+", ".join(missing))
    return path.name

def run(args):
    folder=studio.episode_folder(EPISODE);batch=spec(folder)
    if args.min_vram<6144:raise ValueError("First-look requires at least 6144 MiB free VRAM")
    if args.launch and not args.idle_confirmed:raise ValueError("Confirm other Anubis GPU jobs are idle")
    if args.sourced and not args.survey:raise ValueError("Sourced materials require the survey lane for now")
    if args.survey and not args.godot:raise ValueError("Survey lane requires existing Godot executable")
    print(json.dumps({"episode":EPISODE,"batch":batch["id"],"base_concepts":len(art.work_orders(folder)),"character_concepts":len(batch["character_ids"]),"survey":args.survey,"sourced":args.sourced,"output":str(args.out),"launch":args.launch},indent=2))
    if not args.launch:return
    import importlib.metadata as md
    for name in ("torch","diffusers","transformers","accelerate","safetensors","Pillow","huggingface-hub"):
        md.version(name)
    if args.survey:
        for name in ("rasterio","numpy"):md.version(name)
        for name in (args.godot,"ffmpeg"):
            if not shutil.which(name):raise ValueError("Missing executable: "+name)
    if not shutil.which("nvidia-smi"):raise ValueError("Missing nvidia-smi")
    out=args.out.resolve()/batch["id"];out.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out).free<10*1024**3:raise RuntimeError("At least 10 GiB free on output volume")
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=out/"night-ledger.jsonl"
    def log(event,stage,**extra):
        with ledger.open("a",encoding="utf-8") as f:
            f.write(json.dumps({"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),"event":event,"stage":stage,**extra})+"\n")
            f.flush();os.fsync(f.fileno())
    def gate():
        rows=subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).splitlines()
        if not rows or int(rows[0].strip())<args.min_vram:raise RuntimeError("GPU 0 VRAM below threshold")
    def stage(name,script,params,gpu=False):
        log("start",name)
        try:
            if gpu:gate()
            subprocess.run([sys.executable,str(studio.ROOT/"tools"/script),*map(str,params)],check=True)
        except BaseException as e:
            log("failed",name,error=str(e));raise
        log("passed",name)
    try:
        pin=find_sdxl(args.sdxl_revision)
        provenance={"episode":EPISODE,"batch":batch,"batch_sha256":studio.digest(folder/"art"/"first-look.json"),"sdxl_revision":pin,
                    "survey":args.survey,"sourced":args.sourced,"revision":subprocess.check_output(["git","-C",str(studio.ROOT),"rev-parse","HEAD"],text=True).strip(),
                    "code_sha256":{name:studio.digest(studio.ROOT/"tools"/name) for name in ("art.py","character_orders.py","material_candidates.py","sound_candidates.py","forest_candidates.py","night_one.py")}}
        if (out/"night-plan.json").exists() and studio.read(out/"night-plan.json")!=provenance:
            raise ValueError("Night plan changed; use a new output root rather than overwriting candidates")
        produce.write_json(out/"night-plan.json",provenance)
        log("passed","preflight",sdxl_revision=pin)
        stage("film-ledger","storyboard.py",[EPISODE,"--film","--out",out/"storyboards"])
        stage("cast-inventory","cast_plan.py",[EPISODE,"--out",out/"cast"])
        stage("character-orders","character_orders.py",[EPISODE,"--out",out/"art"])
        stage("soil-material","material_candidates.py",[EPISODE,"--out",out/"materials","--size",batch["material_size"]])
        if args.sourced:
            stage("sourced-bark","source_materials.py",["--out",out/"sourced","--asset","tree-bark","--download"])
        stage("forest-meshes","forest_candidates.py",["--out",out/"forest"]+(["--bark",out/"sourced"/"tree-bark"] if args.sourced else []))
        stage("ambience","sound_candidates.py",[EPISODE,"--out",out/"sounds","--seconds",batch["sound_seconds"]])
        if args.sourced:
            stage("sourced-ground","source_materials.py",["--out",out/"sourced","--asset","forest-ground","--download"])
        if args.survey:
            survey=out/"survey"
            # Official survey network acquisition is explicit and independent of model downloads.
            if not (survey/"overview"/"terrain.json").exists():
                stage("survey-acquisition","official_survey_fixture.py",["--out",survey])
            else:
                record=studio.read(survey/"overview"/"terrain.json")
                for row in record["tiles"]:
                    if studio.digest(survey/"overview"/row["file"])!=row["sha256"]:raise ValueError("Cached survey mesh mismatch")
                for row in record["source_records"]:
                    if studio.digest(survey/"raw"/row["filename"])!=row["sha256"]:raise ValueError("Cached survey source mismatch")
            stage("survey-cinematic","survey_cinematic.py",["--source",survey/"raw","--out",survey/"render","--godot",args.godot,"--soil",(out/"sourced"/"forest-ground" if args.sourced else out/"materials"/EPISODE/"soil"),"--forest",out/"forest"],True)
        stage("base-concepts","art.py",["concepts",EPISODE,"--out",out/"art","--revision",pin],True)
        stage("base-contact-sheets","art.py",["sheets",EPISODE,"--out",out/"art"])
        stage("pilot-concepts","art.py",["concepts",EPISODE,"--cast-orders","--pilot","--out",out/"art","--revision",pin],True)
        stage("pilot-contact-sheets","art.py",["sheets",EPISODE,"--cast-orders","--pilot","--out",out/"art"])
        stage("review-packet","night_review.py",["--root",out])
        log("passed","batch")
    except BaseException as e:
        log("failed","batch",error=str(e));raise
    finally:lock.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--sdxl-revision");p.add_argument("--min-vram",type=int,default=6144);p.add_argument("--survey",action="store_true")
    p.add_argument("--sourced",action="store_true");p.add_argument("--godot");p.add_argument("--idle-confirmed",action="store_true");p.add_argument("--launch",action="store_true");run(p.parse_args())
