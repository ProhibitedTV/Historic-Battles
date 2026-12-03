"""Post-preview editorial production. Never reruns the frozen film or audio generators."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
import editorial_survey_night as survey
import structure_evidence
import editorial_clock,editorial_assembly as ea,film_pipeline as fp,production_dispatch as dispatch
import gpu_ownership,produce,studio
import character_art_lane, wildlife_intake

FROZEN="038e42bf15f10cf9f0514a168108fb8dbaff5a54"
PROD=Path("/mnt/z/Historic-Battles/Production")
PREVIEW_SHA="e1feb3e0efc762547037fb403c7bcc5bf6ebf0ce1fc15feae884a447e62f40b6"
GIB=1024**3

def frozen_receipt(root):
    root=root.resolve();plan=studio.read(root/"plan.json");receipt=studio.read(root/"complete.json")
    if plan.get("revision")!=FROZEN or receipt.get("state")!="complete-candidate" or receipt.get("publication_approved") is not False:
        raise ValueError("Expected sealed frozen candidate")
    if receipt["files"].get("preview.mp4")!=PREVIEW_SHA:
        raise ValueError("December 1 film bytes do not match")
    for name,digest in receipt["files"].items():
        if studio.digest(ea.resolve(root,name))!=digest:raise ValueError("Changed frozen file: "+name)
    return studio.digest(root/"complete.json")

def stage_config(config,revision):
    c=studio.read(config)
    if c.get("windows_godot"):
        # Never rewrite the original or frozen config. The candidate bridge
        # must come from the exact checked-out candidate, not a stale path.
        c["godot"]=str(studio.ROOT/"tools/godot_wsl_bridge.py")
    return c

def run(a):
    daytime=getattr(a,"editorial_daytime_approved",False)
    uhd=getattr(a,"uhd",False)
    resolution=ea.UHD if uhd else ea.HD
    if daytime and (a.human or a.eyes or getattr(a,"wildlife_inbox",None)):
        raise ValueError("Daytime authorization is editorial-only; no asset-generation lanes")
    revision=fp.tracked_revision();dispatch.check_revision(revision,a.revision)
    if revision==FROZEN:raise ValueError("Frozen checkout cannot run candidate campaign")
    prod=a.production.resolve();scratch=a.scratch.resolve()
    out=prod/("teutoburg-editorial-campaign-"+revision[:12])
    frozen=prod/"teutoburg-frozen-film-038e42b"/"preview"
    config=prod/"film-local-verified.json";audio=prod/"teutoburg-editorial-night-002"
    inputs=prod/"teutoburg-film-pilot-001";forest=prod/"woodland-v3-review-001"/"forest"
    survey.separate([frozen,config,audio,inputs,forest,out,scratch])
    clock=editorial_clock.compile_plan(studio.episode_folder(survey.EPISODE))
    _,voice_sha=survey.sealed_narration(audio,clock)
    pins=survey.source_pins(inputs,forest)
    prior=getattr(a,"reuse_editorial",None)
    if prior:
        prior=prior.resolve();survey.separate([prior,frozen,audio,inputs,forest,out,scratch])
    previous=survey.prior_plan(prior,clock,pins)
    c=stage_config(config,revision)
    graphics_inbox=getattr(a,"graphics_inbox",None)
    if graphics_inbox:
        graphics_inbox=graphics_inbox.resolve()
        survey.separate([graphics_inbox,frozen,config,audio,inputs,forest,out,scratch]+([prior] if prior else []))
        import hosted_graphics_intake
        hosted_graphics_intake.verify(graphics_inbox,clock,c["ffprobe"])
        c["graphics_inbox"]=str(graphics_inbox)
    if bool(a.human)!=bool(a.eyes):raise ValueError("Provide both sealed character source directories")
    character=None
    if a.human:
        survey.separate([a.human.resolve(),a.eyes.resolve(),out,scratch,frozen,audio,inputs,forest])
        character=character_art_lane.source_plan(a.human.resolve(),a.eyes.resolve(),a.blender)
    wildlife=None
    if getattr(a,'wildlife_inbox',None):
        survey.separate([a.wildlife_inbox.resolve(),out,scratch,frozen,audio,inputs,forest])
        wildlife=wildlife_intake.plan(a.wildlife_inbox.resolve())
    structure_policy=structure_evidence.load(studio.episode_folder(survey.EPISODE))
    plan={"structure_policy_sha256":structure_policy["sha256"],"prior_picture":previous,"wildlife":wildlife,"revision":revision,"frozen_receipt_sha256":frozen_receipt(frozen),
          "audio_receipt_sha256":studio.digest(audio/"audio-night-complete.json"),
          "audio_clock_compatibility":editorial_clock.verify_sealed_audio_clock(studio.read(audio/"editorial/film-clock.json"),clock),
          "voice_sha256":voice_sha,"source_pins":pins,"config":c,"character":character,
          "original_config_sha256":studio.digest(config),
          "editorial_sha256":ea.plan_key(clock),"publication_approved":False}
    if uhd:
        plan["resolution"]=list(resolution)
    required=max(survey.scratch_required(r["frames"],resolution) for r in survey.orders(clock))
    print(json.dumps({**plan,"out":str(out),"scratch":str(scratch),
        "survey_scratch_required":required,
        "lanes":["full-duration-survey-and-assembly"]+(["tailored-character-art"] if character else [])+(["wildlife-source-intake"] if wildlife and wildlife["assets"] else [])},indent=2),flush=True)
    if not a.launch:return
    dispatch.require_start(editorial_daytime_approved=daytime)
    if not a.idle_confirmed:raise ValueError("Confirm all other GPU work exited")
    if not os.path.ismount("/mnt/z") or not prod.is_relative_to(Path("/mnt/z")):raise ValueError("NAS unavailable")
    if not scratch.is_dir() or scratch.is_relative_to(Path("/mnt/z")):raise ValueError("Existing local scratch required")
    if shutil.disk_usage(prod).free<20*GIB:raise ValueError("Require 20 GiB free NAS")
    if shutil.disk_usage(scratch).free<required:raise ValueError("Insufficient full-shot local scratch: "+str(required))
    token=gpu_ownership.acquire()
    try:
        survey.gpu_gate(c);dispatch.runtime(c,scratch)
        out.mkdir(exist_ok=True)
        planpath=out/"plan.json"
        if planpath.exists():
            if studio.read(planpath)!=plan:raise ValueError("Campaign plan changed")
        else:
            if any(out.iterdir()):raise ValueError("Unsealed campaign directory")
            produce.write_json(planpath,plan)
        derived=out/"candidate-config.json"
        if derived.exists():
            if studio.read(derived)!=c:raise ValueError("Candidate config changed")
        else:produce.write_json(derived,c)
        if hasattr(os,"sched_getaffinity"):
            cpus=sorted(os.sched_getaffinity(0))
            if len(cpus)>4:os.sched_setaffinity(0,set(cpus[:max(4,len(cpus)//2)]))
        for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[key]="2"
        status={}
        def mark(name,state,**extra):
            status[name]={"state":state,**extra}
            produce.write_json(out/"campaign-status.json",{"stages":status,"publication_approved":False})
        def attempt(name,action):
            dispatch.require_start(editorial_daytime_approved=daytime);gpu_ownership.assert_owned()
            if fp.tracked_revision()!=revision:raise ValueError("Checkout changed")
            mark(name,"running")
            try:mark(name,"complete-candidate",**action())
            except Exception as exc:
                mark(name,"failed",error=str(exc))
                print(name,"FAILED",str(exc),flush=True)
        def editorial():
            local=scratch/("editorial-"+revision[:12]);local.mkdir(exist_ok=True)
            target=out/"editorial"
            survey.main(argparse.Namespace(config=derived,inputs=inputs,forest=forest,audio=audio,
                out=target,scratch=local,revision=revision,launch=True,idle_confirmed=True,
                editorial_daytime_approved=daytime,reuse_editorial=prior,uhd=uhd))
            result=studio.read(target/"editorial-report.json")
            status_record=studio.read(target/"job-status.json")
            if status_record.get("failed_shots") or status_record.get("audio_error") or status_record.get("graphics_error"):
                raise ValueError("Partial editorial review retained: "+str(target/"job-status.json"))
            return {"candidate_frames":result["candidate_frames"],"missing_frames":result["missing_frames"],
                    "report_sha256":studio.digest(target/"editorial-report.json")}
        attempt("full-duration-survey-and-assembly",editorial)
        # Unsupported domestic construction is held, not commissioned.
        if character:
            local=scratch/("character-"+revision[:12]);local.mkdir(exist_ok=True)
            attempt("tailored-character-art",lambda:character_art_lane.run(c,a.human.resolve(),a.eyes.resolve(),a.blender,out/"character",local,revision,character))
        if wildlife and wildlife["assets"]:
            attempt("wildlife-source-intake",lambda:wildlife_intake.run(a.wildlife_inbox.resolve(),out/"wildlife",a.blender,wildlife))
        if frozen_receipt(frozen)!=plan["frozen_receipt_sha256"] or studio.digest(audio/"audio-night-complete.json")!=plan["audio_receipt_sha256"]:
            raise ValueError("Sealed inputs changed")
        if any(v["state"]!="complete-candidate" for v in status.values()):raise RuntimeError("Partial campaign; inspect campaign-status.json")
    finally:gpu_ownership.release(token)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision",required=True)
    p.add_argument("--production",type=Path,default=PROD)
    p.add_argument("--scratch",type=Path,required=True)
    p.add_argument("--human",type=Path);p.add_argument("--eyes",type=Path);p.add_argument("--blender",default="blender")
    p.add_argument("--wildlife-inbox",type=Path)
    p.add_argument("--graphics-inbox",type=Path,help="Explicit extracted, hash-pinned hosted historical graphics artifact")
    p.add_argument("--reuse-editorial",type=Path,help="Explicit prior editorial directory; reuse only verified exact full-shot candidates")
    p.add_argument("--uhd",action="store_true",help="Render new survey shots and the assembled review at 3840×2160")
    p.add_argument("--editorial-daytime-approved",action="store_true",help="Explicit operator authorization: editorial render only, including daytime; skip independent art lanes")
    p.add_argument("--launch",action="store_true");p.add_argument("--idle-confirmed",action="store_true")
    run(p.parse_args())
