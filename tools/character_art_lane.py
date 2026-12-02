"""Commission the existing independently validated tailored Blender character lane.
Use only explicit existing sealed human and eye sources; do not download or mutate VAT.
Native reviews are technical candidates, not approved storyboard footage.
"""
import os, shutil, subprocess, sys
from pathlib import Path
import source_human,source_eyes,studio,produce,archaeology_night as art
import editorial_survey_night as survey, gpu_ownership, production_dispatch as dispatch
import stage_character
GIB=1024**3

def source_plan(human,eyes,blender):
    if not human.is_dir() or not (human/"source.json").is_file():raise ValueError("Existing sealed human source required")
    if not eyes.is_dir() or not (eyes/"eyes.json").is_file():raise ValueError("Existing sealed eyes required")
    source_human.acquire(human);source_eyes.acquire(eyes)
    exe=shutil.which(blender)
    if not exe:raise ValueError("Existing Blender executable required")
    env=dict(os.environ)
    for k in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(k,None)
    version=subprocess.check_output([exe,"--version"],env=env,text=True,timeout=30).splitlines()[0]
    return {"human_sha256":studio.digest(human/"source.json"),"eyes_sha256":studio.digest(eyes/"eyes.json"),
            "blender":exe,"blender_version":version}

def run(c,human,eyes,blender,out,scratch,revision,expected):
    survey.separate([human.resolve(),eyes.resolve(),out.resolve(),scratch.resolve()])
    if source_plan(human,eyes,blender)!=expected:raise ValueError("Changed character source or Blender")
    dispatch.require_start();gpu_ownership.assert_owned();art.verify_checkout(revision)
    key=produce.fingerprint({"revision":revision,"sources":expected,"config":c,"lane":"tailored-character-v1"})
    out.mkdir(exist_ok=True);target=out/key;local=scratch/key
    def verify():
        receipt=studio.read(target/"complete.json")
        if receipt.get("key")!=key or receipt.get("files")!=art.inventory(target) or receipt.get("publication_approved") is not False:
            raise ValueError("Changed character stage")
        return {"receipt":str(target/"complete.json"),"receipt_sha256":studio.digest(target/"complete.json")}
    if target.exists():
        try:return verify()
        except (ValueError,OSError,KeyError,TypeError):survey.recover(target,out/"recovery")
    if local.exists():survey.recover(local,scratch/"recovery")
    if shutil.disk_usage(scratch).free<5*GIB or shutil.disk_usage(out).free<15*GIB:raise ValueError("Insufficient character staging space")
    local.mkdir()
    env=dict(os.environ)
    for k in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(k,None)
    for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):env[k]="2"
    cmd=[expected["blender"],"--background","--threads","4","--python-exit-code","1",
         "--python",str(studio.ROOT/"tools/blender_panel_tunic.py"),"--","--source",str(human),"--eyes",str(eyes),
         "--out",str(local/"tailored"),"--draped","--tailored"]
    with (local/"blender.log").open("w",encoding="utf-8") as log:
        subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=7200,check=True)
    stage_character.split(local/"tailored/tunic.glb",local/"staged",fine_textile=True)
    for name,closeup in (("full",False),("detail",True)):
        dispatch.require_start();survey.gpu_gate(c)
        cmd=[sys.executable,str(studio.ROOT/"tools/character_fixture.py"),"--source",str(local/"staged"),
             "--out",str(local/name),"--godot",c["godot"]]
        if closeup:cmd.append("--closeup")
        subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,timeout=1800,check=True)
        row=studio.read(local/name/"acceptance.json")
        if row["frames"]!=36 or row["video_sha256"]!=studio.digest(local/name/"character-study.mp4"):
            raise ValueError("Changed native character review")
    art.verify_checkout(revision)
    # Transfer exact bytes without POSIX metadata to a new NAS directory.
    import tempfile
    with tempfile.TemporaryDirectory(prefix=".character-",dir=out) as td:
        stage=Path(td)/"entry";art.stage_bytes(local,stage)
        if art.inventory(local)!=art.inventory(stage):raise ValueError("Character transfer mismatch")
        produce.write_json(stage/"complete.json",{"key":key,"files":art.inventory(stage),
            "source_revision":revision,"sources":expected,"native_reviews":2,"publication_approved":False})
        stage.rename(target)
    result=verify();shutil.rmtree(local);return result
