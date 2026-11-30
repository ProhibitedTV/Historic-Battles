"""Local-first documentary proof of pipeline. Python 3.11+."""
import argparse, hashlib, importlib.metadata, json, math, os, re, shutil, subprocess, sys, wave
from pathlib import Path

import studio
ROOT=Path(__file__).resolve().parents[1]
MODEL="Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"
FPS=30
ID=re.compile(r"[a-z0-9][a-z0-9-]{0,70}\Z")

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):
            h.update(b)
    return h.hexdigest()

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def write_json(path,obj):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    tmp.replace(path)

def run(args):
    print("RUN",*map(str,args),flush=True)
    subprocess.run(list(map(str,args)),check=True)

def capture(args):
    return subprocess.check_output(list(map(str,args)),text=True).strip()

def episodes():
    result={}
    for path in sorted((ROOT/"battles").glob("*/*/episode.json")):
        data=json.loads(path.read_text(encoding="utf-8"))
        ident=data["id"]
        if data["schema"]!=1 or not ID.fullmatch(ident) or path.parent.name!=ident or ident in result:
            raise ValueError(f"Invalid episode {path}")
        sources={s["id"] for s in data["sources"]}
        if len(sources)!=len(data["sources"]) or not sources or not data["shots"]:
            raise ValueError("Missing or duplicate sources")
        seen=set()
        for shot in data["shots"]:
            if not ID.fullmatch(shot["id"]) or shot["id"] in seen or (shot.get("visual") not in {"frontier","column","forest","evidence"} and not shot.get("scene")):
                raise ValueError(f"Invalid shot {shot}")
            if not shot["sources"] or not set(shot["sources"])<=sources:
                raise ValueError("Missing source mapping")
            validate_audio_treatment(shot)
            seen.add(shot["id"])
        result[ident]=data
    if not result:
        raise ValueError("No episodes")
    return result

def validate_audio_treatment(shot):
    mode=shot.get("audio_mode","narrated")
    if mode not in {"ambient","sparse","narrated"} or not shot["heading"].strip() or not shot["direction"].strip():
        raise ValueError("Invalid shot audio treatment")
    hold=shot.get("hold_seconds",0)
    if isinstance(hold,bool) or not isinstance(hold,(int,float)) or not math.isfinite(hold) or not 0<=hold<=120:
        raise ValueError("Invalid editorial hold")
    if mode=="ambient":
        if shot["text"].strip() or hold<1 or not shot.get("sound_bed"):
            raise ValueError("Ambient shot needs empty narration, duration and reviewed sound bed")
    elif not shot["text"].strip() or len(shot["text"])>700:
        raise ValueError("Empty or excessively long line")

def shot_frames(shot,narration_seconds,smoke=False):
    if smoke:return math.ceil((narration_seconds+0.5)*FPS)
    hold=shot.get("hold_seconds",0)
    if shot.get("audio_mode")=="ambient":return math.ceil(hold*FPS)
    return math.ceil(max(narration_seconds+0.5,hold)*FPS)

def output_name(ident,profile,smoke,resolution="1080p"):
    return ident+("-cinematic" if profile=="cinematic" else "")+("-smoke" if smoke else "")+("-4k" if resolution=="4k" else "")

def write_silence(path,seconds):
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,48000,0,"NONE","not compressed"))
        f.writeframes(b"\0"*int(seconds*96000))

def valid(path,key):
    try:
        record=json.loads(path.with_suffix(path.suffix+".json").read_text(encoding="utf-8"))
        return record["key"]==key and record["sha256"]==sha(path)
    except (OSError,ValueError,KeyError):
        return False

def seal(path,key):
    write_json(path.with_suffix(path.suffix+".json"),{"key":key,"sha256":sha(path)})

def duration(path):
    with wave.open(str(path),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,48000) or not f.getnframes():
            raise ValueError("Expected 48kHz mono PCM16")
        return f.getnframes()/48000

def voice(args,data,work):
    # Called in a separate process; CUDA allocations released before rendering.
    import torch, soundfile as sf
    from huggingface_hub import snapshot_download
    from qwen_tts import Qwen3TTSModel
    if args.device=="cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; choose --device cpu explicitly")
    if args.revision and not re.fullmatch("[a-f0-9]{40}",args.revision):
        raise ValueError("Use an exact checkpoint SHA")
    path=Path(snapshot_download(MODEL,revision=args.revision,local_files_only=True))
    if not re.fullmatch("[a-f0-9]{40}",path.name):
        raise ValueError("Could not resolve exact cached revision")
    settings={"model":MODEL,"revision":path.name,"device":args.device,
              "packages":{n:importlib.metadata.version(n) for n in ("qwen-tts","torch","soundfile","transformers")},
              "ffmpeg":capture([args.ffmpeg,"-version"]).splitlines()[0],"code":sha(Path(__file__))}
    model=None
    for shot in data["shots"]:
        dest=work/"audio"/(shot["id"]+".wav")
        key=fingerprint([settings,data["voice"],data["seed"],shot["text"],shot["direction"],shot.get("audio_mode","narrated")])
        if shot.get("audio_mode")=="ambient":
            if not valid(dest,key):
                tmp=dest.with_suffix(".tmp.wav");write_silence(tmp,1);tmp.replace(dest);seal(dest,key)
            continue
        if valid(dest,key):
            duration(dest)
            continue
        if model is None:
            model=Qwen3TTSModel.from_pretrained(str(path),device_map=args.device,
                  dtype=torch.bfloat16 if args.device=="cuda" else torch.float32,attn_implementation="sdpa")
        torch.manual_seed(data["seed"])
        if args.device=="cuda":
            torch.cuda.manual_seed_all(data["seed"])
        wavs,sr=model.generate_custom_voice(text=shot["text"],language=data["voice"]["language"],
                  speaker=data["voice"]["speaker"],instruct=data["voice"]["direction"]+" "+shot["direction"])
        raw=dest.with_suffix(".raw.wav")
        tmp=dest.with_suffix(".tmp.wav")
        sf.write(raw,wavs[0],sr,subtype="FLOAT")
        run([args.ffmpeg,"-nostdin","-v","error","-y","-i",raw,"-af","loudnorm=I=-16:TP=-2:LRA=11","-ac","1","-ar","48000","-c:a","pcm_s16le",tmp])
        with wave.open(str(tmp),"rb") as f:
            import array
            samples=array.array("h",f.readframes(f.getnframes()))
        if not samples or max(abs(v) for v in samples)<100:
            raise ValueError("Silent narration")
        if not 0.25<=duration(tmp)<=60:
            raise ValueError("Narration duration outside shot limit")
        tmp.replace(dest)
        seal(dest,key)
        raw.unlink()
    write_json(work/"voice.json",settings)

def timestamp(seconds):
    ms=round(seconds*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def probe(args,path):
    return json.loads(capture([args.ffprobe,"-v","error","-show_streams","-show_format","-of","json",path]))

def check_video(args,path,frames,width,height):
    info=probe(args,path)
    video=[s for s in info["streams"] if s["codec_type"]=="video"]
    audio=[s for s in info["streams"] if s["codec_type"]=="audio"]
    if len(video)!=1 or len(audio)!=1: raise RuntimeError("Expected exactly one video and audio stream")
    v,a=video[0],audio[0]
    seconds=frames/FPS
    if (v["width"],v["height"],v["avg_frame_rate"],v["codec_name"],v["pix_fmt"])!=(width,height,"30/1","h264","yuv420p"):
        raise RuntimeError("Video format mismatch")
    if int(v.get("nb_frames",0))!=frames: raise RuntimeError("Encoded frame count mismatch")
    if a["codec_name"]!="aac" or a["sample_rate"]!="48000": raise RuntimeError("Audio format mismatch")
    if any(abs(float(t["duration"])-seconds)>0.16 for t in (v,a)):
        raise RuntimeError("Stream duration/synchronization mismatch")
    return info

def gpu_gate(args):
    if not args.min_vram:return
    raw=capture(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"])
    if int(raw.splitlines()[0].strip())<args.min_vram:raise RuntimeError("Insufficient VRAM at render stage")

def render(args,data,work):
    width,height=(640,360) if args.smoke else ((3840,2160) if args.resolution=="4k" else (1920,1080))
    for bin in (args.godot,args.ffmpeg,args.ffprobe):
        if not shutil.which(bin):
            raise RuntimeError(f"Executable missing: {bin}")
    if shutil.disk_usage(work).free<8*1024**3:
        raise RuntimeError("Require at least 8 GiB scratch space")
    engine=ROOT/"engine"
    asset_records={}
    if args.profile=="cinematic":
        engine,asset_records=studio.stage_project(studio.episode_folder(data["id"]),data,work)
        run([args.godot,"--headless","--path",engine,"--editor","--import"])
    elif any(s.get("visual") not in {"frontier","column","forest","evidence"} for s in data["shots"]):
        raise ValueError("Episode requires cinematic profile; no placeholder fallback")
    if args.smoke:
        for shot in data["shots"]:
            dest=work/"audio"/(shot["id"]+".wav")
            with wave.open(str(dest),"wb") as f:
                f.setparams((1,2,48000,0,"NONE","not compressed"))
                f.writeframes(b"\0"*96000)
        write_json(work/"voice.json",{"smoke":True})
    else:
        cmd=[sys.executable,Path(__file__),"voice",data["id"],"--out",args.out,"--device",args.device,"--ffmpeg",args.ffmpeg,"--profile",args.profile,"--resolution",args.resolution]
        if args.revision:
            cmd+=["--revision",args.revision]
        gpu_gate(args)
        run(cmd)
    music=None
    if not args.smoke:
        import score
        folder=studio.episode_folder(data["id"])
        if (folder/"audio"/"score.json").exists():
            music=score.selection(folder,args.ffprobe,args.ffmpeg)
    asr_report=None
    if not args.smoke and args.asr_revision:
        run([sys.executable,ROOT/"tools/asr.py",data["id"],work,"--revision",args.asr_revision])
        asr_report=studio.read(work/"asr.json")
    settings={"godot":capture([args.godot,"--version"]),"ffmpeg":capture([args.ffmpeg,"-version"]).splitlines()[0],
              "engine":{p.name:sha(p) for p in (engine/"stage.gd",engine/"stage.tscn",engine/"project.godot")},
              "code":sha(Path(__file__)),"studio":sha(Path(studio.__file__)),"profile":args.profile,"assets":asset_records,"cinematic":{p.name:sha(p) for p in tuple(sorted((ROOT/"engine").glob("*.gd")))+tuple(sorted((ROOT/"engine").glob("*.tscn")))+tuple(sorted((ROOT/"engine").glob("*.gdshader")))},"fps":FPS,"resolution":[width,height],"smoke":args.smoke}
    elapsed=0.0
    subtitles=[]
    clips=[]
    for i,shot in enumerate(data["shots"],1):
        audio=work/"audio"/(shot["id"]+".wav")
        frames=shot_frames(shot,duration(audio),args.smoke)
        sec=frames/FPS
        clip=work/"shots"/(shot["id"]+".mp4")
        bed=None
        if shot.get("sound_bed"):
            if args.profile!="cinematic": raise ValueError("Sound beds require cinematic asset review")
            sound_path=studio.relative(shot["sound_bed"]).as_posix()
            if sound_path not in asset_records or asset_records[sound_path]["role"]!="sound":
                raise ValueError("Sound bed not approved: "+sound_path)
            bed=engine/sound_path
        key=fingerprint([settings,shot,data["seed"],sha(audio),frames])
        if not valid(clip,key):
            frames_dir=work/"frames"/shot["id"]
            if frames_dir.exists(): shutil.rmtree(frames_dir)
            frames_dir.mkdir(parents=True)
            if shutil.disk_usage(work).free < max(2*1024**3,frames*width*height*4):
                raise RuntimeError("Insufficient local scratch for uncompressed frame budget")
            movie=frames_dir/"frame.png"
            command=[args.godot,"--path",engine,"--resolution",f"{width}x{height}","--write-movie",movie,"--fixed-fps",str(FPS),
                     "--disable-vsync","--quit-after",str(frames)]
            if args.profile=="cinematic":
                command+=["--","res://"+shot["scene"],str(sec),str(data["seed"])]
            else:
                command+=["--",shot["visual"],shot["heading"],str(sec),str(data["seed"])]
            gpu_gate(args)
            run(command)
            expected=[frames_dir/f"frame{n:08d}.png" for n in range(frames)]
            if not all(p.is_file() and p.stat().st_size>0 for p in expected) or len(list(frames_dir.glob("frame*.png")))!=frames:
                raise RuntimeError("Godot frame count mismatch")
            tmp=clip.with_suffix(".tmp.mp4")
            encode=[args.ffmpeg,"-nostdin","-v","error","-y","-framerate",str(FPS),"-start_number","0","-i",frames_dir/"frame%08d.png","-i",audio]
            if bed:
                # Quiet ambience under narration; licensed source and gain require listening review.
                encode+=["-stream_loop","-1","-i",bed,"-filter_complex",
                    "[1:a]apad,atrim=duration="+str(sec)+",aformat=channel_layouts=mono[n];"
                    "[2:a]aformat=channel_layouts=mono,volume=0.12,atrim=duration="+str(sec)+"[b];"
                    "[n][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[m]",
                    "-map","0:v:0","-map","[m]"]
            else:
                encode+=["-map","0:v:0","-map","1:a:0","-af","apad"]
            encode+=["-vf",f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
                     "-t",f"{sec:.6f}","-r",str(FPS),"-c:v","libx264","-preset","fast",
                     "-crf","19","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1",tmp]
            run(encode)
            check_video(args,tmp,frames,width,height)
            tmp.replace(clip)
            seal(clip,key)
            shutil.rmtree(frames_dir)
        check_video(args,clip,frames,width,height)
        clips.append(clip)
        aligned=[]
        if asr_report and shot.get("audio_mode")!="ambient":
            import asr
            aligned=asr.cues(shot,asr_report["shots"][shot["id"]],elapsed)
        if aligned:
            for start,end,line in aligned:
                subtitles.append(f"{len(subtitles)+1}\n{timestamp(start)} --> {timestamp(end)}\n{line}\n")
        elif not args.smoke and shot.get("audio_mode")!="ambient":
            # Wrap at word boundaries and split into short, approximate caption cues.
            import textwrap
            lines=textwrap.wrap(shot["text"],width=42)
            chunks=["\n".join(lines[j:j+2]) for j in range(0,len(lines),2)]
            total=sum(len(c) for c in chunks)
            cursor=elapsed
            for c in chunks:
                end=cursor+duration(audio)*len(c)/total
                subtitles.append(f"{len(subtitles)+1}\n{timestamp(cursor)} --> {timestamp(end)}\n{c}\n")
                cursor=end
        elapsed+=sec
    listing=work/"concat.txt"
    # Paths relative to list, generated from validated IDs, no user text interpolation.
    listing.write_text("".join(f"file 'shots/{c.name}'\n" for c in clips),encoding="utf-8")
    tmp=work/"preview.tmp.mp4"
    run([args.ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",listing,"-c","copy","-movflags","+faststart",tmp])
    check_video(args,tmp,round(elapsed*FPS),width,height)
    if music:
        track,score_record,brief=music
        if score.inspect_audio(track,args.ffprobe,args.ffmpeg)<elapsed:
            raise RuntimeError("Approved score must cover complete episode; no forced music loops")
        mixed=work/"score-mix.tmp.mp4"
        score.mix(tmp,track,mixed,elapsed,brief["target_lufs"],args.ffmpeg)
        check_video(args,mixed,round(elapsed*FPS),width,height)
        tmp.unlink()
        mixed.replace(tmp)
    tmp.replace(work/"preview.mp4")
    thumb=work/"thumbnail.tmp.jpg"
    run([args.ffmpeg,"-nostdin","-v","error","-y","-ss",f"{elapsed*0.45:.3f}","-i",work/"preview.mp4",
         "-frames:v","1","-vf","scale=1280:720","-q:v","2",thumb])
    thumb.replace(work/"thumbnail.jpg")
    (work/"review.txt").write_text(
        "NOT APPROVED FOR PUBLICATION\n"
        "Review sources and historical uncertainty; all asset/voice/music rights; "
        "pronunciation and narrator consistency; subtitle timing; each shot for material/rig/lighting defects; "
        "thumbnail accuracy and synthetic-content disclosure.\n",encoding="utf-8")
    (work/"captions.srt").write_text("\n".join(subtitles),encoding="utf-8")
    (work/"description.txt").write_text(data["title"]+"\n\nIllustrative reconstruction / unreviewed prototype. Synthetic narration.\n\nSources:\n"+"\n".join(s["title"]+" — "+s["url"] for s in data["sources"]),encoding="utf-8")
    if music:
        (work/"description.txt").write_text((work/"description.txt").read_text(encoding="utf-8")+"\n\nOriginal period-inspired soundtrack; not a recovered historical composition.\nMusic origin: "+score_record["origin"]+"\n",encoding="utf-8")
    write_json(work/"provenance.json",{"episode":data,"settings":settings,"voice":json.loads((work/"voice.json").read_text()),
               "duration":elapsed,"video_sha256":sha(work/"preview.mp4"),"shots":{c.name:sha(c) for c in clips},"thumbnail_sha256":sha(work/"thumbnail.jpg"),"asr_sha256":sha(work/"asr.json") if asr_report else None,"audio_sha256":{shot["id"]:sha(work/"audio"/(shot["id"]+".wav")) for shot in data["shots"]},
               "delivery_sha256":{name:sha(work/name) for name in ("captions.srt","description.txt","review.txt","voice.json")},
               "score":score_record if music else None,"publication_approved":False})
    if (work/"frames").exists() and not any((work/"frames").iterdir()): (work/"frames").rmdir()
    print("Prototype complete:",work/"preview.mp4")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["validate","render","voice","new","list","audit"])
    p.add_argument("episode",nargs="?")
    p.add_argument("--out",type=Path,default=ROOT/"dist")
    p.add_argument("--godot",default="godot")
    p.add_argument("--ffmpeg",default="ffmpeg")
    p.add_argument("--ffprobe",default="ffprobe")
    p.add_argument("--device",choices=["cuda","cpu"],default="cuda")
    p.add_argument("--revision")
    p.add_argument("--asr-revision")
    p.add_argument("--min-vram",type=int,default=0)
    p.add_argument("--smoke",action="store_true")
    p.add_argument("--profile",choices=["preview","cinematic"],default="preview")
    p.add_argument("--resolution",choices=["1080p","4k"],default="1080p")
    p.add_argument("--era")
    p.add_argument("--title")
    a=p.parse_args()
    if a.resolution=="4k" and (a.smoke or a.profile!="cinematic"):p.error("4K requires non-smoke cinematic profile")
    if a.action=="new":
        if not (a.episode and a.era and a.title): p.error("new requires episode ID, --era and --title")
        print(studio.scaffold(a.era,a.episode,a.title))
        return
    if a.action=="list":
        for folder in sorted((ROOT/"battles").glob("*/*")):
            if folder.is_dir(): print(folder.relative_to(ROOT), "scripted" if (folder/"episode.json").exists() else "planned")
        return
    if a.action=="audit":
        if not a.episode: p.error("audit requires episode ID")
        folder=studio.episode_folder(a.episode)
        entries=studio.catalog(folder)
        if a.profile=="cinematic": studio.cinematic_assets(folder,studio.read(folder/"episode.json"))
        print("Verified",len(entries),"approved catalog files in",folder)
        return
    data=episodes()
    if a.action=="validate":
        print("Validated",", ".join(data))
        return
    if a.episode not in data: p.error("Unknown or missing episode")
    a.out=a.out.resolve()
    work=a.out/output_name(a.episode,a.profile,a.smoke,a.resolution)
    for name in ("audio","shots"): (work/name).mkdir(parents=True,exist_ok=True)
    if a.action=="voice":
        if a.smoke: p.error("Smoke is a render option")
        voice(a,data[a.episode],work)
    else:
        # Exclusive per-episode render guard. Remove stale lock only after checking no process is active.
        lock=work/"render.lock"
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        try:
            os.write(fd,str(os.getpid()).encode())
            os.close(fd)
            render(a,data[a.episode],work)
        finally:
            lock.unlink()
if __name__=="__main__":
    main()
