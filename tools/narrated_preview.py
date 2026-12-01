"""Resumable native 4K narrated landscape excerpt from sealed draft audio.
Never claims final film, historical reconstruction, score approval or publication approval.
"""
import argparse,array,math,os,re,shutil,subprocess,wave
from pathlib import Path
import gpu_ownership
import film_pipeline as fp
import picture_integrity,produce,production_quality as quality,render_finish,studio,survey_cinematic

RATE=48000
SPF=1600
LINE="survey-return-line-1"
VIEWS=(0,2,3,1,4)
WIDTH,HEIGHT=3840,2160
AUDIO_FILES=("editorial/film-clock.json","editorial/draft-voice.json","editorial/narration.wav","editorial/draft-en.srt","music/master.wav","music/master.json")

def make_window(clock,draft):
    if (clock["fps"],clock["sample_rate"],clock["samples_per_frame"])!=(30,RATE,SPF) or draft["samples"]!=clock["samples"]:
        raise ValueError("Incompatible editorial clock")
    matches=[r for r in draft["placements"] if r["id"]==LINE and r["status"]=="measured-english"]
    if len(matches)!=1:raise ValueError("Expected one measured survey narration")
    row=matches[0]
    shots=[s for s in clock["shots"] if s["shot"]==row["shot"]]
    if len(shots)!=1:raise ValueError("Narration shot mismatch")
    shot=shots[0];a,b=row["start_sample"],row["end_sample_exclusive"]
    if not shot["start_sample"]<=a<b<=shot["end_sample_exclusive"]:raise ValueError("Narration outside editorial shot")
    start=max(shot["start_frame"],a//SPF-45)
    end=min(shot["end_frame_exclusive"],(b+SPF-1)//SPF+45)
    for other in draft["placements"]:
        if other is not row and other["start_sample"]<end*SPF and other["end_sample_exclusive"]>start*SPF:
            raise ValueError("Excerpt overlaps unrelated dialogue or reserve")
    if end-start<12:raise ValueError("Excerpt too short")
    return {"start_frame":start,"end_frame_exclusive":end,"frames":end-start,"line":LINE,"line_sha256":row["sha256"],"caption_timing":row["caption_timing"]}

def shot_plan(frames,max_frames=180):
    if type(frames)is not int or type(max_frames)is not int or frames<12 or not 12<=max_frames<=180:raise ValueError("Invalid shot budget")
    count=max(min(3,frames//12),math.ceil(frames/max_frames))
    if count>len(VIEWS):raise ValueError("Need more local scratch or authored camera views; never repeat footage")
    sizes=[frames//count+(i<frames%count) for i in range(count)]
    if min(sizes)<12 or max(sizes)>max_frames:raise ValueError("Invalid shot partition")
    return [{"id":f"preview-{i+1:02d}","frames":n,"view":VIEWS[i]} for i,n in enumerate(sizes)]

def millis(value):
    h,m,s,ms=map(int,re.fullmatch(r"(\d{2,}):(\d{2}):(\d{2}),(\d{3})",value).groups())
    if m>=60 or s>=60:raise ValueError("Invalid SRT timestamp")
    return ((h*60+m)*60+s)*1000+ms

def excerpt_captions(srt,start_frame,end_frame):
    start=round(start_frame*1000/30);end=round(end_frame*1000/30)
    cues=[]
    for block in re.split(r"\n\s*\n",srt.strip()):
        lines=block.splitlines()
        if len(lines)<3 or not lines[0].isdigit():raise ValueError("Invalid source captions")
        a,b=map(millis,lines[1].split(" --> "))
        if b<=a:raise ValueError("Invalid caption interval")
        if b<=start or a>=end:continue
        if a<start-1 or b>end+1:raise ValueError("Refuse truncated caption")
        lo,hi=max(0,a-start),min(end-start,b-start)
        cues.append((lo,hi,"\n".join(lines[2:])))
    if not cues or any(a>=b for a,b,_ in cues) or any(x[1]>y[0] for x,y in zip(cues,cues[1:])):raise ValueError("Missing or overlapping excerpt captions")
    return "\n".join(f"{i}\n{produce.timestamp(a/1000)} --> {produce.timestamp(b/1000)}\n{text}\n" for i,(a,b,text) in enumerate(cues,1))

def sealed_audio(audio):
    receipt=studio.read(audio/"audio-night-complete.json")
    if receipt["status"]!="full-draft-audio-candidates" or receipt["publication_approved"] is not False:raise ValueError("Expected unapproved completed audio candidates")
    files=receipt["files"]
    if not set(AUDIO_FILES)<=set(files):raise ValueError("Incomplete audio receipt")
    for name,digest in files.items():
        path=(audio/name).resolve()
        path.relative_to(audio.resolve())
        if studio.digest(path)!=digest:raise ValueError("Audio candidate bytes changed: "+name)
    clock=studio.read(audio/"editorial/film-clock.json")
    folder=studio.episode_folder(clock["episode"])
    for name in ("research/film-storyboard.json","research/screenplay.json","art/cast.json"):
        if studio.digest(folder/name)!=clock["source_hashes"][name]:raise ValueError("Editorial source changed: "+name)
    draft=studio.read(audio/"editorial/draft-voice.json")
    master=studio.read(audio/"music/master.json")
    if master["sha256"]!=files["music/master.wav"] or master["status"]!="candidate":raise ValueError("Music master mismatch")
    return make_window(clock,draft),files,clock["source_hashes"]["audio/score.json"]

def gpu_gate(c):
    free=int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).splitlines()[0])
    if free<max(6144,c["min_vram"]):raise ValueError("Insufficient free VRAM")

def cache_ok(c,clip,row,key):
    if not fp.reusable_study(c,clip,key,row["frames"],WIDTH,HEIGHT):return False
    report=studio.read(clip.parent/"acceptance.json")
    return report.get("preview_pacing") is True and report["composition"].get("paced") is True

def render_shots(c,src,forest,out,scratch,plan):
    for row in plan["shots"]:
        ident=row["id"];key=produce.fingerprint([plan,row]);dest=out/"studies"/ident;clip=dest/"survey-study.mp4"
        if cache_ok(c,clip,row,key):continue
        fp.preserve_failed_study(out,dest)
        local=scratch/ident
        if local.exists():
            # Keep failed diagnostics on the archive volume, not the active scratch drive.
            recovery=out/"recovery";recovery.mkdir(exist_ok=True)
            index=1
            while (recovery/f"local-{ident}-{index:04d}").exists():index+=1
            archive=recovery/f"local-{ident}-{index:04d}"
            survey_cinematic.copy_tree_bytes(local,archive)
            shutil.rmtree(local)
        produce.write_json(out/"job-status.json",{"state":"running","stage":ident,"publication_approved":False})
        gpu_ownership.assert_owned()
        gpu_gate(c)
        needed=max(2*1024**3,(row["frames"]+render_finish.WARMUP)*WIDTH*HEIGHT*4)+1024**3
        if shutil.disk_usage(out).free<8*1024**3:raise ValueError("Archive headroom exhausted before shot")
        if shutil.disk_usage(scratch).free<needed:raise ValueError("Insufficient local scratch for planned shot")
        print("RENDER",ident,row["frames"],"frames",flush=True)
        survey_cinematic.main(src/"survey/raw",local,c["godot"],src/"sourced/forest-ground",forest,row["frames"],WIDTH,HEIGHT,row["view"],True,title=(ident=="preview-01"),paced=True)
        fp.video_only(c,local/"survey-study.mp4",row["frames"],WIDTH,HEIGHT)
        quality.verify(local/"survey-study.mp4",row["frames"],WIDTH,HEIGHT)
        dest.mkdir(parents=True)
        for path in sorted(local.iterdir()):
            if path.is_file():
                shutil.copyfile(path,dest/path.name)
                if studio.digest(path)!=studio.digest(dest/path.name):raise ValueError("Transfer mismatch")
        quality.verify(clip,row["frames"],WIDTH,HEIGHT)
        report=studio.read(dest/"acceptance.json")
        if report.get("preview_pacing") is not True or report["composition"].get("paced") is not True:raise ValueError("Missing preview camera pacing evidence")
        produce.seal(clip,key)
        if not cache_ok(c,clip,row,key):raise ValueError("Sealed shot cache failed")
        shutil.rmtree(local)

def mix(c,audio,out,window):
    start=window["start_frame"]*SPF;end=window["end_frame_exclusive"]*SPF;n=end-start
    with wave.open(str(audio/"editorial/narration.wav"),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,RATE) or f.getnframes()<end:raise ValueError("Narration PCM mismatch")
        f.setpos(start);pcm=f.readframes(n)
    if len(pcm)!=n*2:raise ValueError("Truncated narration")
    with wave.open(str(out/"narration.wav"),"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"));f.writeframes(pcm)
    master=audio/"music/master.wav"
    with wave.open(str(master),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(2,2,RATE) or f.getnframes()<end:raise ValueError("Master PCM coverage mismatch")
    seconds=n/RATE
    fade=min(.8,seconds/4)
    filters=(f"[1:a]atrim=start_sample={start}:end_sample={end},asetpts=PTS-STARTPTS,loudnorm=I=-32:TP=-9:LRA=7,aresample=48000,afade=t=in:d={fade},afade=t=out:st={seconds-fade}:d={fade}[m];"
             "[0:a]pan=stereo|c0=c0|c1=c0,asplit=2[v][s];[m][s]sidechaincompress=threshold=0.045:ratio=3:attack=80:release=550[d];"
             f"[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false:latency=true,apad,atrim=end_sample={n}[a]")
    fp.command([c["ffmpeg"],"-nostdin","-v","error","-y","-i",out/"narration.wav","-i",master,"-filter_complex",filters,"-map","[a]","-c:a","pcm_s16le","-ar","48000",out/"mix.wav"])
    with wave.open(str(out/"mix.wav"),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(2,2,RATE,n):raise ValueError("Mix not frame exact")

def mux_preview(c,out,rows,frames,width,height):
    listing=out/"concat.txt";listing.write_text("".join("file 'studies/"+r["id"]+"/survey-study.mp4'\n" for r in rows),encoding="utf-8")
    candidate=out/"preview.tmp.mp4"
    fp.command([c["ffmpeg"],"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",listing,"-i",out/"mix.wav","-i",out/"captions.srt","-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","copy","-c:a","aac","-b:a","192k","-c:s","mov_text","-metadata:s:s:0","language=eng","-metadata","title=Historic Battles | Teutoburg Forest: Landscape and Evidence","-disposition:s:0","default","-movflags","+faststart",candidate])
    info=produce.check_video(argparse.Namespace(ffprobe=c["ffprobe"]),candidate,frames,width,height)
    render_finish.verify_color(next(s for s in info["streams"] if s["codec_type"]=="video"))
    if len([s for s in info["streams"] if s["codec_type"]=="subtitle" and s["codec_name"]=="mov_text"])!=1:raise ValueError("Embedded subtitles missing")
    picture=picture_integrity.verify(candidate,out,rows,c["ffmpeg"])
    # Decode embedded SRT rather than trusting only the stream inventory.
    extracted=subprocess.check_output([c["ffmpeg"],"-nostdin","-v","error","-i",str(candidate),"-map","0:s:0","-f","srt","-"],text=True,encoding="utf-8")
    def cue_rows(text):
        return [tuple(b.splitlines()[1:]) for b in re.split(r"\n\s*\n",text.strip()) if b]
    expected=cue_rows((out/"captions.srt").read_text(encoding="utf-8"))
    actual=cue_rows(extracted)
    if len(actual)!=len(expected):raise ValueError("Subtitle cue count changed")
    for a,b in zip(actual,expected):
        if a[1:]!=b[1:] or any(abs(millis(x)-millis(y))>2 for x,y in zip(a[0].split(" --> "),b[0].split(" --> "))):raise ValueError("Embedded subtitle timing or text changed")
    with wave.open(str(out/"mix.wav"),"rb") as f:
        pcm=array.array("h",f.readframes(f.getnframes()))
    if not pcm or math.sqrt(sum(v*v for v in pcm)/len(pcm))<100:raise ValueError("Silent PCM mix")
    fp.command([c["ffmpeg"],"-nostdin","-v","error","-xerror","-i",candidate,"-map","0:v:0","-map","0:a:0","-f","null","-"])
    return candidate,picture

def run(a):
    c=studio.read(a.config);audio=a.audio.resolve();src=a.inputs.resolve();forest=a.forest.resolve();out=a.out.resolve();scratch=a.scratch.resolve()
    if not a.idle_confirmed:raise ValueError("Confirm GPU idle")
    if out==scratch or out in scratch.parents or scratch in out.parents:raise ValueError("Separate output and scratch")
    if c.get("windows_godot"):os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    revision=fp.tracked_revision()
    window,audio_files,old_brief=sealed_audio(audio)
    # V4 adds runtime strata and material/lighting witnesses; retain the sealed V3 tree meshes.
    forest_meta=studio.read(forest/"forest.json")
    if forest_meta["spec"]["geometry_policy"]!="dense-twig-crown-v3":raise ValueError("Need current woodland candidate")
    for row in forest_meta["trees"]:
        if studio.digest(forest/row["file"])!=row["sha256"]:raise ValueError("Changed forest GLB")
    for dest in (out,scratch):
        for source in (audio,src,forest):
            if dest==source or dest in source.parents or source in dest.parents:raise ValueError("Destination must not overlap source assets")
    if not scratch.parent.is_dir() or not out.parent.is_dir():raise ValueError("Missing volume parent")
    if not Path(c["godot"]).is_file() and not shutil.which(c["godot"]):raise ValueError("Godot executable missing")
    for name in ("ffmpeg","ffprobe"):
        if not shutil.which(c[name]):raise ValueError("Missing executable: "+name)
    lock=gpu_ownership.acquire()
    try:
        plan_path=out/"plan.json"
        if plan_path.exists():
            max_frames=studio.read(plan_path)["max_frames"]
        else:
            available=shutil.disk_usage(scratch.parent).free
            max_frames=min(180,(available-3*1024**3)//(WIDTH*HEIGHT*4)-render_finish.WARMUP)
            if max_frames<12:raise ValueError("Insufficient local scratch even for minimum native shot")
        rows=shot_plan(window["frames"],max_frames)
        plan={"revision":revision,"visual_policy":quality.POLICY,"window":window,"shots":rows,"max_frames":max_frames,"audio_files":audio_files,"audio_brief_sha256":old_brief,"forest_sha256":studio.digest(forest/"forest.json"),"soil_sha256":studio.digest(src/"sourced/forest-ground/material.json"),"terrain_sha256":studio.digest(src/"survey/raw/dgm1_32_438_5804_1_ni_2017.tif"),"resolution":[WIDTH,HEIGHT],"audio_historical_approved":False,"publication_approved":False}
        if plan_path.exists():
            if studio.read(plan_path)!=plan:raise ValueError("Changed preview plan; use fresh namespace")
        elif out.exists() or scratch.exists():raise ValueError("Unsealed output or scratch; preserve and choose new paths")
        else:
            out.mkdir();produce.write_json(plan_path,plan)
        scratch.mkdir(exist_ok=True)
        completion=out/"complete.json"
        if completion.exists():
            complete=studio.read(completion)
            if complete.get("plan_sha256")!=studio.digest(plan_path) or complete.get("state")!="complete-candidate":raise ValueError("Completed plan mismatch")
            for name,h in complete["files"].items():
                if studio.digest(out/name)!=h:raise ValueError("Completed delivery bytes changed")
            print("EXISTING PREVIEW:",out/"preview.mp4",flush=True);return
        if shutil.disk_usage(out).free<8*1024**3:raise ValueError("Require 8 GiB archive headroom")
        render_finish.preflight(c["ffmpeg"])
        print("PREVIEW PLAN",window["frames"],"frames",len(rows),"unique shots",flush=True)
        render_shots(c,src,forest,out,scratch,plan)
        produce.write_json(out/"job-status.json",{"state":"running","stage":"assembly","publication_approved":False})
        mix(c,audio,out,window)
        captions=excerpt_captions((audio/"editorial/draft-en.srt").read_text(encoding="utf-8"),window["start_frame"],window["end_frame_exclusive"])
        (out/"captions.srt").write_text(captions,encoding="utf-8")
        candidate,picture=mux_preview(c,out,rows,window["frames"],WIDTH,HEIGHT)
        if fp.tracked_revision()!=revision:raise ValueError("Checkout changed during preview")
        candidate.replace(out/"preview.mp4")
        fp.command([c["ffmpeg"],"-nostdin","-v","error","-y","-ss",str(window["frames"]/60),"-i",out/"preview.mp4","-frames:v","1","-q:v","2",out/"thumbnail.jpg"])
        (out/"review.txt").write_text("UNAPPROVED DOCUMENTARY EXCERPT. Modern measured terrain and illustrative woodland. Existing synthetic English narration and candidate score. No cast, ancient dialogue or reconstruction of historical action. Visual, linguistic, historical and rights review required.\n",encoding="utf-8")
        produce.write_json(out/"acceptance.json",{"status":"technical-preview-candidate","picture_integrity":picture,"frames":window["frames"],"resolution":[WIDTH,HEIGHT],"visual_approved":False,"publication_approved":False})
        produce.write_json(completion,{"state":"complete-candidate","plan_sha256":studio.digest(plan_path),"files":{n:studio.digest(out/n) for n in ("preview.mp4","captions.srt","thumbnail.jpg","review.txt","acceptance.json","mix.wav","narration.wav")},"publication_approved":False})
        produce.write_json(out/"job-status.json",{"state":"complete-candidate","video":"preview.mp4","publication_approved":False})
        print("NARRATED 4K PREVIEW:",out/"preview.mp4",flush=True)
    except BaseException as exc:
        if (out/"plan.json").exists():produce.write_json(out/"job-status.json",{"state":"failed","error":str(exc),"publication_approved":False})
        raise
    finally:gpu_ownership.release(lock)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","audio","inputs","forest","out","scratch"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--idle-confirmed",action="store_true")
    run(p.parse_args())
