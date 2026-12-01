"""Post-preview technical character/crowd campaign, independent of the completed film.
No AI models or historical claims. Stages use a local Windows-visible scratch project.
"""
import argparse,os,shutil,subprocess,sys
from pathlib import Path
import gpu_ownership
import studio,produce,film_pipeline as fp,narrated_preview as preview
import source_human,stage_character,vat,neutral_crowd_fixture as crowd
import survey_cinematic as survey,production_quality as quality

def inventory(folder,ignore_cache=False):
    if folder.is_symlink():raise ValueError("Stage root is a symlink")
    result={}
    for p in sorted(folder.rglob("*")):
        if p.is_symlink():raise ValueError("Symlink in stage inventory: "+str(p))
        if ".godot" in p.relative_to(folder).parts:
            if ignore_cache:continue
            raise ValueError("Unexpected import cache in sealed stage")
        if p.is_file() and p!=folder/"stage-complete.json":
            result[p.relative_to(folder).as_posix()]=studio.digest(p)
        elif not p.is_dir() and not p.is_file():raise ValueError("Unexpected stage entry")
    return result

def completed(folder,key):
    receipt=folder/"stage-complete.json"
    if not receipt.is_file():return False
    r=studio.read(receipt)
    if r.get("key")!=key or r.get("files")!=inventory(folder):raise ValueError("Completed stage altered: "+str(folder))
    return True

def stage(root,scratch,name,key,action,headroom=False):
    dest=root/name
    if completed(dest,key):
        print("REUSE",name,flush=True);return dest
    capture_frames=100 if ("physical" in name or "cinematic47" in name) else 52
    required=max(4*1024**3,3*1024**3+capture_frames*3840*2160*4) if ("portrait" in name or "woodland" in name or "baseline" in name) else 4*1024**3
    if headroom and (shutil.disk_usage(scratch).free<required or shutil.disk_usage(root).free<8*1024**3):raise ValueError("Insufficient stage headroom: "+name)
    recovery=root/"recovery"
    def archive(path,prefix):
        if not path.exists():return
        recovery.mkdir(exist_ok=True);i=1
        while (recovery/f"{prefix}-{i:04d}").exists():i+=1
        target=recovery/f"{prefix}-{i:04d}"
        survey.copy_tree_bytes(path,target)
        if inventory(path,ignore_cache=True)!=inventory(target):raise ValueError("Recovery copy mismatch")
        shutil.rmtree(path)
    archive(dest,name+"-archive")
    local=scratch/name
    archive(local,name+"-local")
    if headroom and (shutil.disk_usage(scratch).free<required or shutil.disk_usage(root).free<8*1024**3):raise ValueError("Recovery exhausted stage headroom: "+name)
    print("STAGE",name,flush=True)
    action(local)
    files=inventory(local)
    if not files:raise ValueError("Empty stage output")
    survey.copy_tree_bytes(local,dest)
    if inventory(dest)!=files:raise ValueError("Stage transfer mismatch")
    produce.write_json(dest/"stage-complete.json",{"key":key,"files":files,"production_approved":False})
    shutil.rmtree(local)
    return dest

def run(a):
    if not a.idle_confirmed:raise ValueError("GPU idle confirmation required")
    c=studio.read(a.config)
    if c.get("windows_godot"):os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    revision=fp.tracked_revision()
    preview_receipt=a.campaign/"preview/complete.json"
    if not preview_receipt.is_file() or studio.read(preview_receipt).get("state")!="complete-candidate":raise ValueError("Complete narrated preview first")
    for name,h in studio.read(preview_receipt)["files"].items():
        if studio.digest(preview_receipt.parent/name)!=h:raise ValueError("Preview receipt mismatch")
    out=a.out.resolve();scratch=a.scratch.resolve();source=a.source.resolve()
    if out==scratch or out in scratch.parents or scratch in out.parents:raise ValueError("Separate archive and scratch")
    for path in (out,scratch):
        for original in (a.campaign.resolve(),source,a.inputs.resolve(),a.forest.resolve(),*[p.resolve() for p in (a.botanical,a.photographic,a.eyes,a.diversity,a.raw_delivery) if p]):
            if path==original or path in original.parents or original in path.parents:raise ValueError("Overlapping source/output")
    if shutil.disk_usage(scratch.parent).free<4*1024**3 or shutil.disk_usage(out.parent).free<8*1024**3:raise ValueError("Insufficient stage headroom")
    lock=gpu_ownership.acquire()
    try:
        out.mkdir(exist_ok=True);scratch.mkdir(exist_ok=True)
        soil=a.inputs/"sourced/forest-ground"
        quality.require_scan(studio.read(soil/"material.json"),"Ground053")
        for name,pin in studio.read(soil/"material.json")["files"].items():
            if studio.digest(soil/name)!=pin:raise ValueError("Changed soil map")
        forest_record=studio.read(a.forest/"forest.json")
        quality.require_scan(forest_record["spec"]["bark"],"Bark001")
        for row in forest_record["trees"]:
            if studio.digest(a.forest/row["file"])!=row["sha256"]:raise ValueError("Changed tree asset")
        if studio.digest(a.inputs/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif")!=survey.PIN:raise ValueError("Changed survey tile")
        plan={"revision":revision,"source_path":str(source),"acquire_human":a.acquire_human,"preview":studio.digest(preview_receipt),"config":studio.digest(a.config),"forest":studio.digest(a.forest/"forest.json"),"terrain":studio.digest(a.inputs/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif"),"soil":studio.digest(soil/"material.json"),"count_ceiling":a.max_count,"lighting47":a.lighting47,"relaxed_portrait":a.relaxed_portrait,"strand_hair":a.strand_hair,"eye_path":str(a.eyes.resolve()) if a.eyes else None,"acquire_eyes":a.acquire_eyes,"botanical_path":str(a.botanical.resolve()) if a.botanical else None,"acquire_botanical":a.acquire_botanical,"photographic_path":str(a.photographic.resolve()) if a.photographic else None,"acquire_photographic":a.acquire_photographic,"diversity_path":str(a.diversity.resolve()) if a.diversity else None,"acquire_diversity":a.acquire_diversity,"natural_groves":a.natural_groves,"raw_delivery":str(a.raw_delivery.resolve()) if a.raw_delivery else None}
        manifest=out/"plan.json"
        if manifest.exists() and studio.read(manifest)!=plan:raise ValueError("Changed supplemental plan")
        if not manifest.exists():produce.write_json(manifest,plan)
        def key(name,extra=None):return produce.fingerprint([plan,name,extra])
        def commission(root,scratch,name,key,action):
            gpu_ownership.assert_owned()
            return stage(root,scratch,name,key,action,headroom=True)
        errors={}
        def attempt(name,action):
            gpu_ownership.assert_owned()
            if fp.tracked_revision()!=revision:raise ValueError("Checkout changed before "+name)
            try:
                return action()
            except Exception as exc:
                errors[name]=str(exc)
                produce.write_json(out/"stage-failures.json",errors)
                print("OPTIONAL STAGE FAILED",name,str(exc),flush=True)
                return None
        def botanical_study():
            import source_botanical
            botanical=source_botanical.acquire(a.botanical,"fern_02") if a.acquire_botanical else source_botanical.verify(a.botanical)
            def botanical_render(local):
                preview.gpu_gate(c)
                survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,botanical=a.botanical)
                quality.verify(local/"survey-study.mp4",24,3840,2160)
                report=studio.read(local/"acceptance.json")
                if report["botanical_source"]!=botanical or report["botanical_native"]["instances"]!=700:raise ValueError("Incomplete botanical comparison")
            return commission(out,scratch,"sourced-fern-woodland",key("sourced-fern-woodland",studio.digest(a.botanical/"source.json")),botanical_render)
        if a.botanical:attempt("sourced-fern-woodland",botanical_study)
        if a.photographic:
            def photographic_study():
                import source_photo_scans as scans,photographic_review
                records={asset:scans.acquire(a.photographic/asset,asset) if a.acquire_photographic else scans.verify(a.photographic/asset,asset) for asset in sorted(scans.ASSETS)}
                def baseline(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True)
                    quality.verify(local/"survey-study.mp4",24,3840,2160)
                reference=commission(out,scratch,"photographic-baseline",key("photographic-baseline"),baseline)
                def alternative(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,photographic=a.photographic)
                    photographic_review.compare(reference,local,a.photographic)
                return commission(out,scratch,"photographic-woodland",key("photographic-woodland",records),alternative)
            attempt("photographic-woodland",photographic_study)
        if a.diversity:
            def diversity_study():
                import source_botanical,diversity_review
                species=("shrub_04","shrub_03","grass_medium_02")
                records={name:source_botanical.acquire(a.diversity/name,name) if a.acquire_diversity else source_botanical.verify(a.diversity/name) for name in species}
                def baseline(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True)
                    quality.verify(local/"survey-study.mp4",24,3840,2160)
                reference=commission(out,scratch,"photographic-baseline",key("photographic-baseline"),baseline)
                def candidate(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,diversity=a.diversity)
                    diversity_review.compare(reference,local,records)
                return commission(out,scratch,"botanical-diversity-woodland",key("botanical-diversity-woodland",records),candidate)
            attempt("botanical-diversity-woodland",diversity_study)
        if a.natural_groves:
            def grove_study():
                import grove_review
                def baseline(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True)
                    quality.verify(local/"survey-study.mp4",24,3840,2160)
                reference=commission(out,scratch,"photographic-baseline",key("photographic-baseline"),baseline)
                def candidate(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,natural_groves=True)
                    grove_review.compare(reference,local)
                return commission(out,scratch,"organic-grove-woodland",key("organic-grove-woodland"),candidate)
            attempt("organic-grove-woodland",grove_study)
        if a.natural_groves and a.photographic and a.diversity:
            def combined_woodland():
                import source_botanical,source_photo_scans,combined_woodland_review
                scans={n:source_photo_scans.verify(a.photographic/n,n) for n in sorted(source_photo_scans.ASSETS)}
                plants={n:source_botanical.verify(a.diversity/n) for n in ("shrub_04","shrub_03","grass_medium_02")}
                baseline=out/"photographic-baseline"
                if not completed(baseline,key("photographic-baseline")):raise ValueError("Matched baseline unavailable")
                def render(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,photographic=a.photographic,diversity=a.diversity,natural_groves=True)
                    combined_woodland_review.compare(baseline,local,scans,plants)
                return commission(out,scratch,"combined-organic-woodland",key("combined-organic-woodland",[scans,plants]),render)
            attempt("combined-organic-woodland",combined_woodland)
        if a.natural_groves and a.photographic and a.diversity:
            def historical_weather_study():
                import historical_weather as hw
                reference=out/"combined-organic-woodland"
                if not (reference/"stage-complete.json").is_file():raise ValueError("Combined woodland reference unavailable")
                for name in ("overcast","storm"):
                    profile=hw.load(name)
                    def render(local):
                        preview.gpu_gate(c)
                        survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,24,3840,2160,2,True,photographic=a.photographic,diversity=a.diversity,natural_groves=True,historical_weather=name)
                        hw.compare(reference,local,name)
                    attempt("historical-"+name+"-woodland",lambda:commission(out,scratch,"historical-"+name+"-woodland",key("historical-"+name+"-woodland",[profile,studio.digest(reference/"stage-complete.json")]),render))
            attempt("historical-weather-comparisons",historical_weather_study)
        def build(local):
            local.mkdir()
            env=os.environ.copy()
            for var in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(var,None)
            fp.logged_command([a.blender,"--background","--python-exit-code","1","--python",studio.ROOT/"tools/blender_human_core.py","--","--source",source,"--out",local/"clothed.glb","--animated","--clothed","--vat-out",local/"ambient-vat"],local/"blender.log",env)
            stage_character.split(local/"clothed.glb",local/"staged")
            vat.verify(local/"ambient-vat")
            crowd.verify_foreground(local/"staged")
        def acquire_character():
            if not shutil.which(a.blender):raise ValueError("Existing Blender required")
            if not (source/"source.json").exists() and not a.acquire_human:raise ValueError("Pinned human source absent; explicitly authorize acquisition")
            source_human.acquire(source)
            return commission(out,scratch,"character-assets",key("character-assets",studio.digest(source/"source.json")),build)
        rig=attempt("character-assets",acquire_character)
        if rig is not None:
            staged=rig/"staged";v=rig/"ambient-vat"

            def portrait(local):
                preview.gpu_gate(c)
                survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=staged)
                quality.verify(local/"survey-study.mp4",36,3840,2160)
            portrait_path=None if a.strand_hair else attempt("woodland-portrait",lambda:commission(out,scratch,"woodland-portrait",key("woodland-portrait",studio.digest(staged/"stage.json")),portrait))
            if a.lighting47 and portrait_path is not None:
                import cinematic47_review
                def lighting(local):
                    preview.gpu_gate(c)
                    survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=staged,cinematic47=True)
                    cinematic47_review.verify(local,36,3840,2160,True)
                    cinematic47_review.compare(portrait_path,local)
                attempt("cinematic47-portrait",lambda:commission(out,scratch,"cinematic47-portrait",key("cinematic47-portrait",studio.digest(staged/"stage.json")),lighting))
            elif a.lighting47 and not a.strand_hair:
                errors["cinematic47-portrait"]="Baseline portrait unavailable"
            if a.eyes:
                def eyes_study():
                    import source_eyes
                    if not a.eyes.exists() and not a.acquire_eyes:raise ValueError("Pinned eye source absent")
                    eye_source=source_eyes.acquire(a.eyes)
                    def build_eyes(local):
                        local.mkdir()
                        env=os.environ.copy()
                        for var in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(var,None)
                        fp.logged_command([a.blender,"--background","--python-exit-code","1","--python",studio.ROOT/"tools/blender_human_core.py","--","--source",source,"--out",local/"eyes.glb","--animated","--clothed","--relaxed-cloth","--expressive-neutral","--eyes",a.eyes]+(["--strand-hair"] if a.strand_hair else []),local/"blender.log",env)
                        report=stage_character.split(local/"eyes.glb",local/"staged")
                        if report["eyes"]["sha256"]!=eye_source["files"]["brown_eye.png"]:raise ValueError("Eye texture differs from pinned source")
                        if a.strand_hair and (report.get("hair_witness",{}).get("strands")!=9000 or report["hair_witness"]["triangles"]!=504000 or report.get("brow_witness",{}).get("fibers")!=640 or not report["eyes"]["source_witness"].get("fit_survey")):raise ValueError("Missing validated full-detail facial inventory")
                    rig_path=commission(out,scratch,"eye-character-assets",key("eye-character-assets",eye_source),build_eyes)
                    alternative=rig_path/"staged"
                    def eyes_portrait(local):
                        preview.gpu_gate(c)
                        survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=alternative)
                        quality.verify(local/"survey-study.mp4",36,3840,2160)
                    name="full-quality-woodland-portrait" if a.strand_hair else "eye-woodland-portrait"
                    baseline=commission(out,scratch,name,key(name,studio.digest(alternative/"stage.json")),eyes_portrait)
                    if a.lighting47:
                        import cinematic47_review
                        def physical(local):
                            preview.gpu_gate(c)
                            survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=alternative,cinematic47=True)
                            cinematic47_review.verify(local,36,3840,2160,True)
                            cinematic47_review.compare(baseline,local)
                        attempt(name+"-physical",lambda:commission(out,scratch,name+"-physical",key(name+"-physical",studio.digest(alternative/"stage.json")),physical))
                    if a.strand_hair and a.natural_groves:
                        import historical_weather as hw
                        def storm_portrait(local):
                            preview.gpu_gate(c)
                            survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=alternative,historical_weather="storm")
                            hw.compare(baseline,local,"storm",36,3840,2160)
                        attempt("historical-storm-portrait",lambda:commission(out,scratch,"historical-storm-portrait",key("historical-storm-portrait",[studio.digest(alternative/"stage.json"),hw.load("storm")]),storm_portrait))
                    return baseline
                attempt("eye-woodland-portrait",eyes_study)
            if a.relaxed_portrait and not a.strand_hair:
                def build_relaxed(local):
                    local.mkdir()
                    env=os.environ.copy()
                    for var in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(var,None)
                    fp.logged_command([a.blender,"--background","--python-exit-code","1","--python",studio.ROOT/"tools/blender_human_core.py","--","--source",source,"--out",local/"relaxed.glb","--animated","--clothed","--relaxed-cloth","--expressive-neutral"],local/"blender.log",env)
                    report=studio.read(local/"relaxed.json")
                    if not report["cloth_witness"]["relaxed_fold_candidate"] or not report["animation_witness"]["expressive_neutral"] or len(report["animation_witness"]["authored_motion_bones"])<7:raise ValueError("Missing relaxed character witnesses")
                    stage_character.split(local/"relaxed.glb",local/"staged")
                    crowd.verify_foreground(local/"staged")
                relaxed=attempt("relaxed-character-assets",lambda:commission(out,scratch,"relaxed-character-assets",key("relaxed-character-assets"),build_relaxed))
                if relaxed is not None:
                    alternate=relaxed/"staged"
                    def relaxed_portrait(local):
                        preview.gpu_gate(c)
                        survey.main(a.inputs/"survey/raw",local,c["godot"],a.inputs/"sourced/forest-ground",a.forest,36,3840,2160,2,True,character=alternate)
                        quality.verify(local/"survey-study.mp4",36,3840,2160)
                    attempt("relaxed-woodland-portrait",lambda:commission(out,scratch,"relaxed-woodland-portrait",key("relaxed-woodland-portrait",studio.digest(alternate/"stage.json")),relaxed_portrait))
            def population():
                for count in (1024,10000):
                    if count>a.max_count:break
                    def render(local):
                        preview.gpu_gate(c)
                        result=crowd.run(v,local,c["godot"],count,1920,1080,16.0,c["ffmpeg"],foreground=staged)
                        if result["repeated_candidate_meshes"]!=count:raise ValueError("Native crowd count mismatch")
                    target=commission(out,scratch,f"mixed-{count}",key(f"mixed-{count}",studio.digest(v/"vat.json")),render)
                    report=studio.read(target/"acceptance.json")
                    # Measured gate for the next experiment, not a production scene budget.
                    if count==1024 and (report["median_frame_interval_ms"]>1500 or report["metrics"]["video_memory_bytes"]>6*1024**3):
                        errors["mixed-10000"]="Withheld by 1024 native headroom gate" if a.max_count>=10000 else "1024 headroom limit exceeded"
                        print("Escalation withheld: 1024 study exceeded experimental headroom",flush=True);break
            def distant_population():
                if a.max_count==38720:
                    def distant_build(local):
                        local.mkdir()
                        env=os.environ.copy()
                        for var in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH"):env.pop(var,None)
                        fp.logged_command([a.blender,"--background","--python-exit-code","1","--python",studio.ROOT/"tools/blender_human_core.py","--","--source",source,"--out",local/"clothed.glb","--animated","--clothed","--vat-out",local/"distant-vat","--vat-triangles","160"],local/"blender.log",env)
                        if vat.verify(local/"distant-vat")["triangles"]!=147:raise ValueError("Distant representation differs from validated 147-triangle candidate")
                    distant=commission(out,scratch,"distant-assets",key("distant-assets"),distant_build)/"distant-vat"
                    def distant_render(local,count):
                        preview.gpu_gate(c)
                        return crowd.run(distant,local,c["godot"],count,1920,1080,32.0,c["ffmpeg"],foreground=staged)
                    # Independently verify each representation before increasing population.
                    for count in (1024,10000,38720):
                        target=commission(out,scratch,f"distant-{count}",key(f"distant-{count}",studio.digest(distant/"vat.json")),lambda local:distant_render(local,count))
                        report=studio.read(target/"acceptance.json")
                        if report["asset_triangle_inventory"]!=count*147:raise ValueError("Distant budget witness mismatch")
                        if count<38720 and (report["median_frame_interval_ms"]>1500 or report["metrics"]["video_memory_bytes"]>6*1024**3):
                            errors["distant-escalation"]="Withheld after "+str(count)+" instances by native headroom gate"
                            print("Distant escalation withheld by measured headroom",flush=True);break
            attempt("mixed-population",population)
            if a.max_count==38720:attempt("distant-population",distant_population)
        else:
            errors['character-dependent-stages']='Character source/build unavailable; woodland studies retained'
        produce.write_json(out/"stage-failures.json",errors)
        if fp.tracked_revision()!=revision:raise ValueError("Checkout changed during supplemental campaign")
        produce.write_json(out/"complete.json",{"revision":revision,"stages":[p.name for p in out.iterdir() if p.is_dir() and (p/"stage-complete.json").exists()],"historical_approved":False,"publication_approved":False,"optional_failures":errors,"state":"partial-candidate" if errors else "complete-candidate"})
    except BaseException as exc:
        if out.exists():produce.write_json(out/"failure.json",{"error":str(exc),"preview_preserved":True})
        raise
    finally:gpu_ownership.release(lock)
    if a.raw_delivery:
        try:
            import raw_capture_after_preview
            pin=studio.read(studio.ROOT/"experimental/raw_capture/windows-delivery-commission.json")
            delivery=a.raw_delivery.resolve()
            raw_capture_after_preview.run(argparse.Namespace(config=a.config,campaign=a.campaign,out=out/"raw-experiment",scratch=scratch/"raw-experiment",library=delivery/pin["library"],delivery=delivery/"delivery.json",library_sha256=pin["library_sha256"],idle_confirmed=True))
            produce.write_json(out/"raw-experiment-status.json",{"state":"complete-candidate","production_approved":False})
        except Exception as exc:
            produce.write_json(out/"raw-experiment-status.json",{"state":"withheld","error":str(exc),"production_approved":False})
            print("OPTIONAL RAW EXPERIMENT WITHHELD",str(exc),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","campaign","inputs","forest","source","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--blender",default="/usr/bin/blender");p.add_argument("--max-count",type=int,choices=(1024,10000,38720),default=10000)
    p.add_argument("--natural-groves",action="store_true");p.add_argument("--raw-delivery",type=Path);p.add_argument("--diversity",type=Path);p.add_argument("--acquire-diversity",action="store_true");p.add_argument("--strand-hair",action="store_true");p.add_argument("--eyes",type=Path);p.add_argument("--acquire-eyes",action="store_true");p.add_argument("--photographic",type=Path);p.add_argument("--acquire-photographic",action="store_true");p.add_argument("--relaxed-portrait",action="store_true");p.add_argument("--botanical",type=Path);p.add_argument("--acquire-botanical",action="store_true");p.add_argument("--lighting47",action="store_true");p.add_argument("--acquire-human",action="store_true");p.add_argument("--idle-confirmed",action="store_true")
    a=p.parse_args()
    if a.strand_hair and not a.eyes:p.error("--strand-hair requires --eyes source")
    run(a)
