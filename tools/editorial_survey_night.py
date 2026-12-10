"""Sequential, resumable editorial picture lane; never touches the frozen campaign.
Render exact storyboard survey shots, source graphics and sealed draft English narration.
No automatic downloads, model generation, historical approval or local launch by CI.
"""
import argparse, json, os, re, shutil, subprocess, tempfile, wave
from pathlib import Path
import editorial_clock, editorial_assembly as ea, historical_graphics, film_pipeline as fp
import gpu_ownership, production_dispatch as dispatch, production_quality as quality
import editorial_stereo, editorial_ambience
import narrated_preview as preview, survey_cinematic as survey, render_finish, studio, produce

EPISODE="009-teutoburg-forest"
FROZEN="038e42bf15f10cf9f0514a168108fb8dbaff5a54"
VIEWS={"opening-relief":0,"survey-return":4,"regional-landscape":1,"quiet-landscape":3,"storm-world":2}
# The latter two are illustrative environment candidates only. The separate
# ecology/asset readiness gate is unchanged; no ancient ecology is asserted.
CONTRACTS={
 "opening-relief":("survey-overview",["survey-terrain"],"overcast-day","overcast"),
 "survey-return":("survey-overview",["survey-terrain"],"overcast-day","overcast"),
 "regional-landscape":("environment",["survey-terrain","regional-ecology-review"],"overcast-day","overcast"),
 "quiet-landscape":("environment",["survey-terrain","regional-ecology-review"],"soft-day",None),
 "storm-world":("environment",["survey-terrain","weather-materials","regional-ecology-review"],"rain-overcast","storm")
}
GIB=1024**3

def orders(clock):
    result=[]
    for row in clock["shots"]:
        ident=row["shot"]
        if ident not in VIEWS:continue
        kind,assets,lighting,weather=CONTRACTS[ident]
        if row["kind"]!=kind or row["required_assets"]!=assets or row["camera"]["lighting"]!=lighting or row["camera"]["motion"]!="camera-only":
            raise ValueError("Survey storyboard contract changed: "+ident)
        result.append({"shot":ident,"frames":row["end_frame_exclusive"]-row["start_frame"],
                       "view":VIEWS[ident],"weather":weather,"ecology_approved":False,"evidence_label":row["evidence_label"],"sources":row["sources"]})
    if len(result)!=len(VIEWS):raise ValueError("Incomplete survey shot orders")
    return result

def scratch_required(frames,resolution=ea.HD):
    width,height=resolution
    return 3*GIB+max(2*GIB,(frames+render_finish.WARMUP)*width*height*4)

def sealed_narration(audio,clock):
    _,files,_=preview.sealed_audio(audio)
    compatibility=editorial_clock.verify_sealed_audio_clock(studio.read(audio/"editorial/film-clock.json"),clock)
    print("SEALED AUDIO COMPATIBILITY",json.dumps(compatibility),flush=True)
    path=audio/"editorial/narration.wav"
    if files["editorial/narration.wav"]!=studio.digest(path):raise ValueError("Changed narration")
    with wave.open(str(path),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,48000,clock["samples"]):
            raise ValueError("Incorrect narration sample clock")
    return path,files["editorial/narration.wav"]

def source_pins(inputs,forest=None):
    raw=inputs/"survey/raw";soil=inputs/"sourced/forest-ground"
    tile=raw/"dgm1_32_438_5804_1_ni_2017.tif"
    if studio.digest(tile)!=survey.PIN:raise ValueError("Survey source changed")
    pins={"terrain":survey.PIN,"acquisition":studio.digest(raw/"acquisition.json"),
          "soil":studio.digest(soil/"material.json")}
    record=studio.read(soil/"material.json");quality.require_scan(record,"Ground053")
    for name,digest in record["files"].items():
        if studio.digest(ea.resolve(soil,name))!=digest:raise ValueError("Changed soil map")
    if forest is None:return pins
    pins["forest"]=studio.digest(forest/"forest.json")
    record=studio.read(forest/"forest.json");quality.require_scan(record["spec"]["bark"],"Bark001")
    for row in record["trees"]:
        if studio.digest(ea.resolve(forest,row["file"]))!=row["sha256"]:raise ValueError("Changed tree mesh")
    return pins

def separate(paths):
    for i,p in enumerate(paths):
        for q in paths[i+1:]:
            if p==q or p in q.parents or q in p.parents:raise ValueError("Source/output or scratch overlap")

def recover(path,recovery):
    if not path.exists():return
    recovery.mkdir(parents=True,exist_ok=True)
    n=1
    while (recovery/f"{path.name}-{n:04d}").exists():n+=1
    path.rename(recovery/f"{path.name}-{n:04d}")

def copy_verified(src,dest):
    shutil.copyfile(src,dest)
    if studio.digest(src)!=studio.digest(dest):raise ValueError("Transfer mismatch: "+str(src))

def verify_survey(dest,row,key,c,resolution=ea.HD):
    clip=dest/"survey-study.mp4"; receipt=studio.read(dest/"receipt.json")
    if receipt.get("cache_key")!=key or receipt.get("shot")!=row["shot"] or receipt.get("video_sha256")!=studio.digest(clip):
        raise ValueError("Wrong survey cache receipt")
    native=studio.read(dest/"acceptance.json")
    if studio.digest(dest/"acceptance.json")!=receipt["native_receipt_sha256"]:
        raise ValueError("Changed native receipt")
    fp.video_only(c,clip,row["frames"],*resolution)
    quality.validate(native,clip,row["frames"],*resolution,weather_review=row["weather"] is not None,
                     tree_review=row.get("irregular_trees",False))
    if native.get("editorial_landscape_look")!=row.get("editorial_look"):
        raise ValueError("Incorrect editorial landscape look")
    if native.get("view_preset")!=row["view"] or native.get("character_candidate") is not None or not native.get("preview_pacing"):
        raise ValueError("Incorrect survey camera")
    if (native.get("historical_weather") or {}).get("id")!=row["weather"]:raise ValueError("Wrong candidate lighting")
    return receipt

def gpu_gate(c):
    gpu_ownership.assert_owned()
    rows=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.free","--format=csv,noheader"],text=True,timeout=30).strip().splitlines()
    if len(rows)!=1 or "RTX 3060" not in rows[0]:raise ValueError("Expected one dedicated RTX 3060")
    processes=subprocess.check_output(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader"],text=True,timeout=30).strip()
    if processes and processes.lower()!="no running processes found":raise ValueError("GPU already in use")
    preview.gpu_gate(c)

def prior_plan(root,clock,pins):
    """An explicitly chosen earlier editorial namespace, never a mutable latest alias."""
    if root is None:return None
    planpath=root/"campaign-plan.json"
    p=studio.read(planpath)
    if p["editorial_sha256"]!=ea.plan_key(clock) or p["sources"]!=pins:
        raise ValueError("Prior picture clock or exact terrain sources changed")
    if p.get("publication_approved") is not False or not re.fullmatch(r"[a-f0-9]{40}",p["revision"]):
        raise ValueError("Invalid prior candidate namespace")
    if not re.fullmatch(r"[a-f0-9]{64}",p["config_sha256"]):raise ValueError("Invalid prior config pin")
    size=p.get("resolution",list(ea.HD))
    if size not in (list(ea.HD),list(ea.UHD)):
        raise ValueError("Invalid prior picture resolution")
    return {"path":str(root),"plan_sha256":studio.digest(planpath),"revision":p["revision"],
            "config_sha256":p["config_sha256"],"orders":p["orders"]}

def reuse_picture(previous,row,clock,pins,c,out,resolution=ea.HD):
    if not previous or row not in previous["orders"]:return None
    root=Path(previous["path"])
    if studio.digest(root/"campaign-plan.json")!=previous["plan_sha256"]:raise ValueError("Prior plan changed")
    # The sealed prior plan is authoritative; legacy plans were HD-only.
    prior_size=studio.read(root/"campaign-plan.json").get("resolution",list(ea.HD))
    if prior_size!=list(resolution):return None
    # Reconstruct the old cache identity from its original renderer revision.
    key=produce.fingerprint({"revision":previous["revision"],"sources":pins,"order":row,
        "config":previous["config_sha256"],"clock":ea.plan_key(clock),"policy":quality.POLICY,"size":resolution})
    source=root/"survey"/key
    if not source.is_dir():return None
    expected={"source_revision":previous["revision"],"source_pins":pins,"editorial_sha256":ea.plan_key(clock),
              "frames":row["frames"],"fps":30,"resolution":list(resolution),"sources":row["sources"],
              "evidence_label":row["evidence_label"],"ecology_approved":False,"historical_approved":False,
              "visual_approved":False,"publication_approved":False}
    def check(path):
        receipt=verify_survey(path,row,key,c,resolution)
        if any(receipt.get(k)!=v for k,v in expected.items()):raise ValueError("Prior picture provenance mismatch")
        return receipt
    receipt=check(source)
    cache=out/"survey";cache.mkdir(exist_ok=True);dest=cache/key
    if dest.exists():
        if check(dest)!=receipt:raise ValueError("Changed transferred picture receipt")
    else:
        with tempfile.TemporaryDirectory(prefix=".prior-picture-",dir=cache) as td:
            stage=Path(td)/"entry";stage.mkdir()
            for f in sorted(source.iterdir()):
                if f.is_file():copy_verified(f,stage/f.name)
            if check(stage)!=receipt or check(source)!=receipt:raise ValueError("Prior picture changed during transfer")
            stage.rename(dest)
    print("REUSED VERIFIED PICTURE",row["shot"],row["frames"],"frames from",previous["revision"],flush=True)
    return dest,receipt

def render_one(c,row,clock,pins,revision,inputs,forest,out,scratch,config_sha,*,editorial_daytime_approved=False,previous=None,resolution=ea.HD):
    if previous:
        try:
            reused=reuse_picture(previous,row,clock,pins,c,out,resolution)
            if reused:return reused
        except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
            print("Prior picture not reusable:",row["shot"],str(exc),flush=True)
    key=produce.fingerprint({"revision":revision,"sources":pins,"order":row,"config":config_sha,
                            "clock":ea.plan_key(clock),"policy":quality.POLICY,"size":resolution})
    cache=out/"survey";cache.mkdir(exist_ok=True);dest=cache/key
    if dest.exists():
        try:return dest,verify_survey(dest,row,key,c,resolution)
        except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError):
            recover(dest,out/"recovery")
    local=scratch/key
    if local.exists():recover(local,scratch/"recovery")
    dispatch.require_start(editorial_daytime_approved=editorial_daytime_approved);gpu_gate(c)
    if shutil.disk_usage(scratch).free<scratch_required(row["frames"],resolution):raise ValueError("Insufficient full-shot scratch")
    if shutil.disk_usage(out).free<15*GIB:raise ValueError("Insufficient archive headroom")
    # Preserve original measured source, mandatory finishing and native PNG capture.
    # Camera duration is the editorial shot itself, never looped or padded.
    print("RENDER",row["shot"],row["frames"],"frames at",f"{resolution[0]}x{resolution[1]}",flush=True)
    survey.main(inputs/"survey/raw",local,c["godot"],inputs/"sourced/forest-ground",forest,
                row["frames"],*resolution,row["view"],True,paced=True,historical_weather=row["weather"],
                editorial_look=row.get("editorial_look"))
    clip=local/"survey-study.mp4"
    fp.video_only(c,clip,row["frames"],*resolution)
    quality.validate(studio.read(local/"acceptance.json"),clip,row["frames"],*resolution,
                     weather_review=row["weather"] is not None,tree_review=row.get("irregular_trees",False))
    with tempfile.TemporaryDirectory(prefix=".publish-",dir=cache) as td:
        stage=Path(td)/"entry";stage.mkdir()
        for path in sorted(local.iterdir()):
            if path.is_file():copy_verified(path,stage/path.name)
        receipt={"shot":row["shot"],"cache_key":key,"source_revision":revision,
                 "video_sha256":studio.digest(clip),"frames":row["frames"],"fps":30,
                 "editorial_sha256":ea.plan_key(clock),"native_receipt_sha256":studio.digest(local/"acceptance.json"),
                 "source_pins":pins,"sources":row["sources"],"evidence_label":row["evidence_label"],
                 "resolution":list(resolution),"ecology_approved":False,"historical_approved":False,"visual_approved":False,
                 "publication_approved":False}
        produce.write_json(stage/"receipt.json",receipt)
        verify_survey(stage,row,key,c,resolution)
        stage.rename(dest)
    verified=verify_survey(dest,row,key,c,resolution)
    shutil.rmtree(local)
    return dest,verified

def bind(out,dest,receipt,clipname):
    video=dest/clipname;rec=dest/"receipt.json"
    return {"shot":receipt["shot"],"status":"unapproved-candidate",
            "path":str(video.relative_to(out)),"sha256":receipt["video_sha256"],
            "source_revision":receipt["source_revision"],"receipt_path":str(rec.relative_to(out)),
            "receipt_sha256":studio.digest(rec)}

def publish_manifest(clock,manifest,out):
    """Validate complete prospective manifest before publishing any reference."""
    report=ea.schedule(clock,manifest,out)
    produce.write_json(out/"media.json",manifest)
    produce.write_json(out/"editorial-report.json",report)
    return report

def publish_clip(clock,manifest,out,shot,entry):
    # A failed shot must not poison independent downstream shots. Copy the
    # clip map rather than mutate the currently accepted manifest in place.
    candidate={**manifest,"clips":{**manifest["clips"],shot:entry}}
    report=publish_manifest(clock,candidate,out)
    manifest["clips"]=candidate["clips"]
    return report

def publish_graphics(c,clock,folder,out,prior,manifest):
    graphics=out/"graphics"
    if not graphics.exists():
        # Reuse unchanged individual scenes, then render only missing graphics.
        # This admits the pinned original three-scene package without claiming
        # it contains the two new educational scenes.
        candidates=([Path(c["graphics_inbox"])] if c.get("graphics_inbox") else [])+([prior/"graphics"] if prior else [])+[out.parent.parent/("teutoburg-editorial-campaign-"+editorial_stereo.RECOVERY_REVISION[:12])/"editorial"/"graphics"]
        historical_graphics.generate(folder,graphics,c["ffmpeg"],c["ffprobe"],historical_graphics.FONTROOT,
                                     reuse_roots=[p for p in candidates if p.is_dir() and p.resolve()!=graphics.resolve()])
    gm=studio.read(graphics/"media.json")
    ea.schedule(clock,gm,graphics)
    if set(gm["clips"])!=set(historical_graphics.PAGES):raise ValueError("Incomplete graphics inventory")
    candidate={**manifest,"clips":dict(manifest["clips"])}
    for ident,entry in gm["clips"].items():
        if ident in candidate["clips"]:raise ValueError("Graphics conflicts with native shot")
        candidate["clips"][ident]={**entry,"path":"graphics/"+entry["path"],"receipt_path":"graphics/"+entry["receipt_path"]}
    publish_manifest(clock,candidate,out)
    manifest["clips"]=candidate["clips"]

def prepare_audio(c,audio,clock,folder,out,voice_sha,manifest):
    """A missing or failed mix never replaces sealed narration or blocks review."""
    manifest.pop("mix",None)
    try:
        manifest["mix"]=editorial_stereo.generate(c,audio,clock,out,voice_sha)
    except Exception as exc:
        print("Stereo failed; retaining sealed narration-only review",str(exc),flush=True)
        return "stereo: "+str(exc)
    try:
        manifest["mix"]=editorial_ambience.derive(c,clock,folder,out,manifest)
    except Exception as exc:
        print("Ambience failed; retaining verified base stereo mix",str(exc),flush=True)
        return "ambience: "+str(exc)
    return None

def main(a):
    daytime=getattr(a,"editorial_daytime_approved",False)
    resolution=ea.UHD if getattr(a,"uhd",False) else ea.HD
    folder=studio.episode_folder(EPISODE);clock=editorial_clock.compile_plan(folder);rows=orders(clock)
    revision=fp.tracked_revision();dispatch.check_revision(revision,a.revision)
    if revision==FROZEN:raise ValueError("Do not run in frozen checkout")
    paths=[a.inputs,a.forest,a.audio,a.out,a.scratch]
    inputs,forest,audio,out,scratch=[p.resolve() for p in paths];separate([inputs,forest,audio,out,scratch])
    c=studio.read(a.config);config_sha=studio.digest(a.config)
    if c.get("episode")!=EPISODE or type(c.get("min_vram")) is not int or c["min_vram"]<6144:
        raise ValueError("Verified Teutoburg config required")
    pins=source_pins(inputs,forest);voice,voice_sha=sealed_narration(audio,clock)
    prior=getattr(a,"reuse_editorial",None)
    if prior:
        prior=prior.resolve();separate([prior,inputs,forest,audio,out,scratch])
    previous=prior_plan(prior,clock,pins)
    plan={"prior_picture":previous,"revision":revision,"editorial_sha256":ea.plan_key(clock),"config_sha256":config_sha,
          "sources":pins,"voice_sha256":voice_sha,"orders":rows,"publication_approved":False}
    if resolution==ea.UHD:
        plan["resolution"]=list(resolution)
    print(json.dumps({**plan,"scratch_bytes":{r["shot"]:scratch_required(r["frames"],resolution) for r in rows}},indent=2),flush=True)
    if not a.launch:return
    dispatch.require_start(editorial_daytime_approved=daytime)
    if not a.idle_confirmed:raise ValueError("Confirm all GPU jobs are idle")
    if not os.path.ismount("/mnt/z") or not out.is_relative_to(Path("/mnt/z")) or not out.parent.is_dir():
        raise ValueError("Mounted NAS archive required")
    if not scratch.is_dir() or scratch.is_relative_to(Path("/mnt/z")):raise ValueError("Existing separate local scratch required")
    if shutil.disk_usage(out.parent).free<15*GIB:raise ValueError("Insufficient NAS headroom")
    token=gpu_ownership.acquire()
    try:
        gpu_gate(c);dispatch.runtime(c,scratch)
        if hasattr(os,"nice"):os.nice(10)
        for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[name]="2"
        out.mkdir(exist_ok=True)
        planpath=out/"campaign-plan.json"
        if planpath.exists():
            if studio.read(planpath)!=plan:raise ValueError("Campaign changed; use new output namespace")
        else:
            if any(out.iterdir()):raise ValueError("Unsealed campaign output")
            produce.write_json(planpath,plan)
        manifest={"schema":1,"editorial_sha256":ea.plan_key(clock),"clips":{}}
        # Retain a complete 26-slot manifest even if a subsequent native shot fails.
        voice_copy=out/"narration.wav"
        if not voice_copy.exists():
            tmp=out/"narration.tmp";copy_verified(voice,tmp);tmp.replace(voice_copy)
        if studio.digest(voice_copy)!=voice_sha:raise ValueError("Changed staged narration")
        manifest["narration"]={"path":"narration.wav","sha256":voice_sha}
        def publish():
            return publish_manifest(clock,manifest,out)
        publish()
        failures={}
        # Modern terrain orders first; one failed independent shot does not
        # prevent other safe orders or the incomplete review from publishing.
        for row in sorted(rows,key=lambda r: (r["shot"] not in ("opening-relief","survey-return"),r["view"])):
            dispatch.require_start(editorial_daytime_approved=daytime);gpu_ownership.assert_owned()
            if fp.tracked_revision()!=revision:raise ValueError("Checkout changed")
            produce.write_json(out/"job-status.json",{"state":"running","shot":row["shot"],"failures":failures,"publication_approved":False})
            try:
                dest,receipt=render_one(c,row,clock,pins,revision,inputs,forest,out,scratch,config_sha,
                                        editorial_daytime_approved=daytime,previous=previous,resolution=resolution)
                publish_clip(clock,manifest,out,row["shot"],bind(out,dest,receipt,"survey-study.mp4"))
            except Exception as exc:
                failures[row["shot"]]=str(exc)
                print("Independent shot failed",row["shot"],str(exc),flush=True)
        # Render picture first: expensive audio/graphics work cannot block the GPU queue.
        graphics_error=None
        try:
            publish_graphics(c,clock,folder,out,prior,manifest)
        except Exception as exc:
            graphics_error=str(exc)
            print("Graphics failed; retaining verified native picture",graphics_error,flush=True)
        audio_error=prepare_audio(c,audio,clock,folder,out,voice_sha,manifest)
        report=publish()
        if fp.tracked_revision()!=revision:raise ValueError("Checkout changed")
        # Reuse segment cache but keep each completed assembled review immutable.
        prefix="review-4k-" if resolution==ea.UHD else "review-"
        review=out/(prefix+produce.fingerprint(manifest)[:16])
        print("ASSEMBLING",review,flush=True)
        if not review.exists():
            ea.assemble(report,manifest,out,review,c["ffmpeg"],c["ffprobe"],out/"segment-cache",resolution=resolution)
        else:
            existing=studio.read(review/"editorial-report.json")
            if existing["resolution"]!=list(resolution) or existing["editorial_sha256"]!=report["editorial_sha256"] or existing["shots"]!=report["shots"] or existing["narration_sha256"]!=voice_sha or existing.get("mix_sha256")!=(manifest.get("mix") or {}).get("sha256") or studio.digest(review/"editorial-review.mp4")!=existing["video_sha256"]:
                raise ValueError("Changed assembled review")
        produce.write_json(out/"job-status.json",{"state":"complete-partial-editorial-candidate",
                           "candidate_frames":report["candidate_frames"],"missing_frames":report["missing_frames"],
                           "failed_shots":failures,"graphics_error":graphics_error,"audio_error":audio_error,
                           "review":str(review/"editorial-review.mp4"),"resolution":list(resolution),
                           "audio_mode":"draft-stereo" if manifest.get("mix") else "sealed-narration-only",
                           "publication_approved":False})
    except BaseException as exc:
        if (out/"campaign-plan.json").exists():
            produce.write_json(out/"job-status.json",{"state":"failed","error":str(exc),"publication_approved":False})
        raise
    finally:gpu_ownership.release(token)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","inputs","forest","audio","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--reuse-editorial",type=Path)
    p.add_argument("--uhd",action="store_true",help="Render new survey shots and the assembled review at 3840×2160")
    p.add_argument("--revision",required=True);p.add_argument("--launch",action="store_true");p.add_argument("--idle-confirmed",action="store_true")
    main(p.parse_args())
