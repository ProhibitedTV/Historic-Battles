"""Render a fresh woodland comparison using existing local assets; no audio generation."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
import forest_candidates,film_pipeline,studio,survey_cinematic,production_quality,produce
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True)
    p.add_argument("--inputs",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--scratch",type=Path,required=True)
    p.add_argument("--idle-confirmed",action="store_true")
    a=p.parse_args()
    if not a.idle_confirmed:raise ValueError("Confirm GPU idle")
    c=studio.read(a.config);src=a.inputs.resolve();out=a.out.resolve();scratch=a.scratch.resolve()
    revision=film_pipeline.tracked_revision()
    if out.exists() or scratch.exists():raise ValueError("Preserve previous review; use fresh output and scratch")
    if not src.is_dir() or not scratch.parent.is_dir():raise ValueError("Missing input or scratch parent")
    if shutil.disk_usage(scratch.parent).free<4*1024**3:raise ValueError("Require 4 GiB free scratch")
    if c.get("windows_godot"):os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    free=int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).splitlines()[0])
    if free<max(6144,c["min_vram"]):raise ValueError("Insufficient free VRAM")
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        out.mkdir(parents=True);scratch.mkdir()
        produce.write_json(out/"job-status.json",{"state":"running","stage":"forest","revision":revision})
        print("Building six dense crown variants",flush=True)
        forest_candidates.build(out/"forest",6,7200,src/"sourced"/"tree-bark")
        produce.write_json(out/"job-status.json",{"state":"running","stage":"render","revision":revision})
        print("Rendering native 4K woodland candidate",flush=True)
        local=scratch/"render"
        survey_cinematic.main(src/"survey"/"raw",local,c["godot"],src/"sourced"/"forest-ground",out/"forest",24,3840,2160,2,True)
        production_quality.verify(local/"survey-study.mp4",24,3840,2160)
        dest=out/"render";dest.mkdir()
        files={}
        for item in local.iterdir():
            if item.is_file():
                shutil.copyfile(item,dest/item.name)
                if studio.digest(item)!=studio.digest(dest/item.name):raise ValueError("Transferred bytes differ")
                files[item.name]=studio.digest(item)
        acceptance=production_quality.verify(dest/"survey-study.mp4",24,3840,2160)
        if film_pipeline.tracked_revision()!=revision:raise ValueError("Checkout changed")
        produce.write_json(out/"complete.json",{"revision":revision,"policy":production_quality.POLICY,"files":files,"visual_acceptance":acceptance,"historical_approved":False,"visual_approved":False})
        produce.write_json(out/"job-status.json",{"state":"complete-candidate","revision":revision,"visual_approved":False})
        print("NATIVE 4K REVIEW CANDIDATE",dest,flush=True)
    except BaseException as exc:
        if out.exists():produce.write_json(out/"job-status.json",{"state":"failed","revision":revision,"error":str(exc)})
        raise
    finally:lock.unlink()
if __name__=="__main__":main()
