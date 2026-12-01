"""Run the technical native probe then resumable preview using sealed existing assets."""
import argparse,os,shutil
from pathlib import Path
import narrated_preview as preview,film_pipeline as fp,studio,produce,survey_cinematic as survey,production_quality as quality,render_finish

def main(a):
    if not a.idle_confirmed:raise ValueError("Explicit idle confirmation required")
    c=studio.read(a.config)
    if c.get("windows_godot"):os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    for name in ("godot","ffmpeg","ffprobe"):
        value=c.get(name)
        if not isinstance(value,str) or not (Path(value).is_file() or shutil.which(value)):raise ValueError("Missing native dependency: "+name)
    if c.get("windows_godot") and not Path(c["windows_godot"]).is_file():raise ValueError("Missing exact Windows Godot executable")
    revision=fp.tracked_revision()
    out=a.out.resolve();scratch=a.scratch.resolve();src=a.inputs.resolve();forest=a.forest.resolve();audio=a.audio.resolve()
    for path in (src,forest,audio):
        if out==path or out in path.parents or path in out.parents or scratch==path or scratch in path.parents or path in scratch.parents:raise ValueError("Sources must stay separate")
    if out==scratch or out in scratch.parents or scratch in out.parents:raise ValueError("Separate archive and local scratch")
    window,files,brief=preview.sealed_audio(audio)
    if studio.digest(src/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif")!=survey.PIN:raise ValueError("Changed survey tile")
    quality.require_scan(studio.read(src/"sourced/forest-ground/material.json"),"Ground053")
    quality.require_scan(studio.read(forest/"forest.json")["spec"]["bark"],"Bark001")
    for row in studio.read(forest/"forest.json")["trees"]:
        if studio.digest(forest/row["file"])!=row["sha256"]:raise ValueError("Changed tree candidate")
    for name,digest in studio.read(src/"sourced/forest-ground/material.json")["files"].items():
        if studio.digest(src/"sourced/forest-ground"/name)!=digest:raise ValueError("Changed terrain material map")
    if shutil.disk_usage(out.parent).free<8*1024**3:raise ValueError("Require 8 GiB archive headroom")
    render_finish.preflight(c["ffmpeg"])
    available=shutil.disk_usage(scratch.parent).free
    plan={"revision":revision,"policy":quality.POLICY,"audio":files,"score_brief":brief,"window":window,"forest":studio.digest(forest/"forest.json"),"terrain":studio.digest(src/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif"),"soil":studio.digest(src/"sourced/forest-ground/material.json"),"config":studio.digest(a.config)}
    # Fail before the expensive probe if the complete measured narration cannot be staged.
    preview_plan=out/"preview"/"plan.json"
    max_frames=studio.read(preview_plan)["max_frames"] if preview_plan.exists() else min(180,(available-3*1024**3)//(3840*2160*4)-render_finish.WARMUP)
    shots=preview.shot_plan(window["frames"],max_frames)
    print("CAMPAIGN",revision,window["frames"],"frames",len(shots),"shots",flush=True)
    manifest=out/"campaign.json"
    if manifest.exists():
        if studio.read(manifest)!=plan:raise ValueError("Campaign changed; preserve namespace")
    elif out.exists():raise ValueError("Unsealed campaign")
    else:out.mkdir();produce.write_json(manifest,plan)
    scratch.mkdir(exist_ok=True)
    probe=out/"renderer-probe";clip=probe/"survey-study.mp4";key=produce.fingerprint(plan)
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        if not fp.reusable_study(c,clip,key,24,3840,2160):
            fp.preserve_failed_study(out,probe)
            local=scratch/"probe"
            if local.exists():
                recovery=out/"recovery";recovery.mkdir(exist_ok=True);i=1
                while (recovery/f"local-probe-{i:04d}").exists():i+=1
                survey.copy_tree_bytes(local,recovery/f"local-probe-{i:04d}");shutil.rmtree(local)
            preview.gpu_gate(c)
            survey.main(src/"survey/raw",local,c["godot"],src/"sourced/forest-ground",forest,24,3840,2160,2,True)
            quality.verify(local/"survey-study.mp4",24,3840,2160)
            probe.mkdir()
            for item in local.iterdir():
                if item.is_file():
                    shutil.copyfile(item,probe/item.name)
                    if studio.digest(item)!=studio.digest(probe/item.name):raise ValueError("Probe transfer mismatch")
            produce.seal(clip,key)
            if not fp.reusable_study(c,clip,key,24,3840,2160):raise ValueError("Probe acceptance failed")
            shutil.rmtree(local)
        print("TECHNICAL PROBE PASSED; SUBJECTIVE REVIEW STILL REQUIRED",flush=True)
    finally:lock.unlink()
    if fp.tracked_revision()!=revision:raise ValueError("Campaign revision changed")
    preview.run(argparse.Namespace(config=a.config,audio=audio,inputs=src,forest=forest,out=out/"preview",scratch=scratch/"preview",idle_confirmed=True))
    produce.write_json(out/"campaign-complete.json",{"revision":revision,"probe_sha256":studio.digest(clip),"preview_receipt_sha256":studio.digest(out/"preview/complete.json"),"publication_approved":False})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","audio","inputs","forest","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--idle-confirmed",action="store_true")
    main(p.parse_args())
