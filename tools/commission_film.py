"""Commission an existing WSL-based pilot without downloads or speculative paths."""
import argparse,json,shutil,subprocess,sys,re
from pathlib import Path
import studio,produce,asr,film_pipeline

def executable(value):
    path=shutil.which(value)
    if not path:raise ValueError("Existing executable missing: "+value)
    return str(Path(path).absolute())

def cached_revision(python,model,requested):
    code="import sys; from huggingface_hub import snapshot_download; print(snapshot_download(sys.argv[1],revision=sys.argv[2] or None,local_files_only=True))"
    out=subprocess.check_output([python,"-c",code,model,requested or ""],text=True).strip().splitlines()[-1]
    sha=Path(out).name
    if not re.fullmatch("[a-f0-9]{40}",sha):raise ValueError("Cache did not resolve exact revision: "+model)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    for k in ("gis-python","voice-python","music-python","asr-python","afterhours-tools","music-home","music-checkpoint"):
        p.add_argument("--"+k,required=True)
    engine=p.add_mutually_exclusive_group(required=True);engine.add_argument("--godot");engine.add_argument("--windows-godot",help="Existing Windows console EXE using WSL path, e.g. /mnt/c/.../Godot_console.exe")
    p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe")
    p.add_argument("--music-profile",choices=["legacy","studio","studio-4b-cpu"],default="studio")
    p.add_argument("--tts-revision");p.add_argument("--asr-revision");p.add_argument("--resolution",choices=["1080p","4k"],default="4k")
    p.add_argument("--job-id",default="teutoburg-film-pilot-001")
    p.add_argument("--idle-confirmed",action="store_true");p.add_argument("--launch",action="store_true")
    p.add_argument("--render-probe-only",action="store_true",help="Commission and run the mandatory native renderer probe without voice/music inference")
    a=p.parse_args()
    if a.render_probe_only and not a.launch:p.error("--render-probe-only requires --launch --idle-confirmed")
    c={"schema":1,"episode":film_pipeline.EPISODE,"resolution":a.resolution,"music_profile":a.music_profile,"min_vram":6144}
    c["visual_policy"]=film_pipeline.production_quality.POLICY
    for k in ("gis_python","voice_python","music_python","asr_python","ffmpeg","ffprobe"):c[k]=executable(getattr(a,k))
    if a.windows_godot:
        c["windows_godot"]=str(Path(a.windows_godot).expanduser().resolve(strict=True));c["godot"]=executable(str(studio.ROOT/"tools"/"godot_wsl_bridge.py"))
    else:c["godot"]=executable(a.godot)
    for k in ("afterhours_tools","music_home","music_checkpoint"):c[k]=str(Path(getattr(a,k)).expanduser().resolve(strict=True))
    c["tts_revision"]=cached_revision(c["voice_python"],produce.MODEL,a.tts_revision)
    c["asr_revision"]=cached_revision(c["asr_python"],asr.MODEL,a.asr_revision)
    if a.config.exists():
        if film_pipeline.resolve_config(a.config)!=c:raise ValueError("Existing local config differs; use a new config path")
    else:
        a.config.parent.mkdir(parents=True,exist_ok=True);produce.write_json(a.config,c)
    cmd=[sys.executable,str(studio.ROOT/"tools"/"film_pipeline.py"),"--config",str(a.config.resolve()),"--out",str(a.out.resolve()),"--job-id",studio.slug(a.job_id)]
    if a.launch:
        if not a.idle_confirmed:p.error("Confirm local GPU is idle")
        cmd+=["--launch","--idle-confirmed"]
        if a.render_probe_only:cmd+=["--render-probe-only"]
    else:cmd+=["--preflight"]
    subprocess.run(cmd,check=True,stdin=subprocess.DEVNULL)
if __name__=="__main__":main()
