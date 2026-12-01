"""Run in the existing Afterhours ACE-Step environment; generate unapproved score takes."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import studio, score, art

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--afterhours-tools",type=Path,required=True)
    p.add_argument("--runner-sha256",required=True)
    p.add_argument("--checkpoint-record",type=Path,required=True,help="Existing reviewed Afterhours checkpoint.json")
    p.add_argument("--profile",choices=["legacy","studio","studio-4b-cpu"],default="studio")
    p.add_argument("--cue",action="append",help="Only generate selected cue IDs")
    p.add_argument("--takes",type=int,default=2);p.add_argument("--launch",action="store_true")
    a=p.parse_args()
    folder=studio.episode_folder(a.episode);brief=score.read_brief(folder)
    cues=[c for c in brief["cues"] if not a.cue or c["id"] in a.cue]
    if not cues or (a.cue and set(a.cue)!={c["id"] for c in cues}):p.error("Unknown cue")
    if not 1<=a.takes<=4:p.error("Takes must be 1–4")
    if not a.launch:
        print(json.dumps(brief,indent=2));return
    a.checkpoint_record=a.checkpoint_record.resolve()
    runner=a.afterhours_tools.resolve()/"nightgrid_music_batch.py"
    if studio.digest(runner)!=a.runner_sha256:raise ValueError("Afterhours runner hash mismatch")
    if not os.environ.get("ANUBIS_MUSIC_HOME"):raise ValueError("Set ANUBIS_MUSIC_HOME to existing ACE-Step checkout")
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    # Existing WSL runner imports fcntl; coordinate with its music lock.
    import fcntl
    lock=(Path.home()/".nightgrid-music.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    sys.path.insert(0,str(runner.parent))
    import nightgrid_music_batch as backend
    profile=backend.PROFILES[a.profile]
    if not backend.HOME.is_dir():raise ValueError("Existing ACE-Step checkout missing")
    out=a.out.resolve()/a.episode;out.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out).free<10*1024**3:raise ValueError("Insufficient music scratch")
    pins=studio.read(a.checkpoint_record)
    if backend.checkpoint_record(profile,a.profile)!=pins:raise ValueError("Existing checkpoint record mismatch; no downloads")
    backend.check_profile_ram(a.profile)
    used,total=backend.gpu_guard()
    if total-used<8192:raise RuntimeError("Need 8 GiB free VRAM")
    os.chdir(backend.HOME);sys.path.insert(0,str(backend.HOME))
    models=None
    for cue in cues:
        for take in range(a.takes):
            spec={"brief_sha256":studio.digest(folder/"audio"/"score.json"),"cue":cue,"seed":cue["seed"]+take,
                  "profile":profile,"checkpoint_sha256":studio.digest(a.checkpoint_record),"runner_sha256":a.runner_sha256}
            name=f"{cue['id']}-take-{take+1:02d}"
            wav=out/(name+".wav");meta=out/(name+".json")
            if wav.exists() or meta.exists():
                if wav.exists() and meta.exists():
                    old=studio.read(meta)
                    if old["spec"]==spec and old["sha256"]==studio.digest(wav):
                        print("Cached",name);continue
                raise ValueError("Existing candidate mismatch: "+name)
            if models is None:
                models=backend.load_models(profile,a.profile)
                if backend.checkpoint_record(profile,a.profile)!=pins:raise ValueError("Checkpoint changed during initialization")
            dit,lm,Params,Config,generate=models
            backend.gpu_guard()
            with tempfile.TemporaryDirectory(dir=out) as temp:
                params=Params(task_type="text2music",caption=brief["direction"]+" "+cue["direction"],lyrics="[Instrumental]",instrumental=True,thinking=True,bpm=cue["bpm"],keyscale=cue["key"],timesignature="4",duration=cue["seconds"],seed=spec["seed"],inference_steps=profile["steps"],guidance_scale=profile["guidance"],shift=3.0)
                config=Config(batch_size=1,use_random_seed=False,seeds=[spec["seed"]],audio_format=backend.source_format(a.profile))
                result=generate(dit,lm,params,config,save_dir=temp)
                if not result.success or len(result.audios)!=1:raise RuntimeError("ACE-Step generation failed")
                source=Path(result.audios[0]["path"])
                if a.profile!="legacy":backend.verify_studio_source(source)
                partial=Path(temp)/"master.wav"
                score.command(["ffmpeg","-nostdin","-v","error","-y","-i",source,"-ac","2","-ar","48000","-c:a","pcm_s24le",partial])
                seconds=score.inspect_audio(partial)
                if abs(seconds-cue["seconds"])>max(4,cue["seconds"]*.12):raise RuntimeError("Unexpected score duration")
                partial.replace(wav)
                art.record(meta,{"spec":spec,"sha256":studio.digest(wav),"seconds":seconds,"status":"candidate","rights":"Unreviewed model/output rights; do not publish"})
            print("Candidate",wav,flush=True)
if __name__=="__main__":main()
