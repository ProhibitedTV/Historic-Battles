"""Build a 1080p or 4K editorial review from the authoritative film clock.
No candidate is promoted, no pilot clip is silently substituted, no final-render gate is bypassed.
"""
import argparse, hashlib, json, re, shutil, subprocess, tempfile, wave, uuid
from pathlib import Path
import editorial_clock, studio

HD = (1920, 1080)
UHD = (3840, 2160)

def sha(path):
    return studio.digest(path)

def require_sha(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise ValueError("Expected exact SHA-256")
    return value

def plan_key(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def resolve(root, name):
    if not isinstance(name,str) or not name or Path(name).is_absolute():
        raise ValueError("Use relative media paths")
    path=(root/name).resolve()
    path.relative_to(root.resolve())
    if not path.is_file():
        raise ValueError("Missing media: "+name)
    return path

def schedule(plan, manifest, root):
    key=plan_key(plan)
    if manifest.get("schema")!=1 or manifest.get("editorial_sha256")!=key:
        raise ValueError("Media manifest belongs to another editorial clock")
    clips=manifest.get("clips")
    if not isinstance(clips,dict):
        raise ValueError("Expected clips object")
    ids=[s["shot"] for s in plan["shots"]]
    if len(set(ids))!=len(ids) or set(clips)-set(ids):
        raise ValueError("Unknown or duplicate editorial shot")
    rows=[]; cursor=0
    for s in plan["shots"]:
        ident=s["shot"]; start=s["start_frame"]; end=s["end_frame_exclusive"]
        if not re.fullmatch(r"[a-z0-9-]+",ident) or start!=cursor or end<=start:
            raise ValueError("Invalid editorial interval")
        row={"shot":ident,"chapter":s["chapter"],"start_frame":start,"end_frame_exclusive":end,
             "frames":end-start,"evidence_label":s["evidence_label"],"status":"missing-scene"}
        if ident in clips:
            c=clips[ident]
            if c.get("shot")!=ident or c.get("status")!="unapproved-candidate":
                raise ValueError("Explicit shot identity and candidate status required")
            media=resolve(root,c["path"])
            if sha(media)!=require_sha(c["sha256"]):
                raise ValueError("Candidate hash mismatch: "+ident)
            revision=c.get("source_revision")
            if not isinstance(revision,str) or not re.fullmatch(r"[0-9a-f]{40}",revision):
                raise ValueError("Exact source revision required: "+ident)
            receipt=resolve(root,c["receipt_path"])
            if sha(receipt)!=require_sha(c["receipt_sha256"]):
                raise ValueError("Candidate receipt hash mismatch: "+ident)
            evidence=studio.read(receipt)
            expected={"shot":ident,"source_revision":revision,"video_sha256":c["sha256"],
                      "frames":end-start,"fps":plan["fps"],"editorial_sha256":key}
            if any(evidence.get(k)!=v for k,v in expected.items()):
                raise ValueError("Candidate receipt does not bind the exact shot: "+ident)
            row.update(status="unapproved-candidate",path=c["path"],sha256=c["sha256"],
                       source_revision=revision,receipt_path=c["receipt_path"],receipt_sha256=c["receipt_sha256"])
        rows.append(row); cursor=end
    if cursor!=plan["frames"]:
        raise ValueError("Editorial frame total mismatch")
    chapters={}
    for row in rows:
        c=chapters.setdefault(row["chapter"],{"planned_shots":0,"planned_frames":0,"candidate_shots":0,"candidate_frames":0})
        c["planned_shots"]+=1; c["planned_frames"]+=row["frames"]
        if row["status"]=="unapproved-candidate":
            c["candidate_shots"]+=1; c["candidate_frames"]+=row["frames"]
    present=sum(s["frames"] for s in rows if s["status"]=="unapproved-candidate")
    return {"schema":1,"episode":plan["episode"],"editorial_sha256":key,
            "fps":plan["fps"],"frames":cursor,"planned_shots":len(rows),
            "candidate_shots":sum(s["status"]=="unapproved-candidate" for s in rows),
            "candidate_frames":present,"missing_frames":cursor-present,"chapters":chapters,
            "native_4k_approved_shots":0,"picture_locked":False,"publication_approved":False,"shots":rows}

def run(args, cwd=None):
    subprocess.run([str(x) for x in args],cwd=cwd,check=True,stdin=subprocess.DEVNULL)

def probe(path, ffprobe):
    result=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0",
        "-count_frames","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames",
        "-of","json",str(path)],text=True))
    v=result["streams"][0]
    return int(v["width"]),int(v["height"]),v["avg_frame_rate"],int(v["nb_read_frames"])

def check_clip(path, row, fps, ffprobe, output=False, resolution=HD):
    w,h,rate,n=probe(path,ffprobe)
    sizes={resolution} if output else {HD,UHD}
    if (w,h) not in sizes or rate!=f"{fps}/1" or n!=row["frames"]:
        raise ValueError("Wrong source resolution, frame rate or duration: "+row["shot"])

def tool_identity(exe):
    return hashlib.sha256(subprocess.check_output([exe,"-version"])).hexdigest()

def segment_key(row, fps, encoder, resolution=HD):
    # The exact encoding implementation, FFmpeg build, label and media bytes
    # form the key; editorial movement alone does not invalidate a segment.
    data={"schema":1,"implementation":sha(Path(__file__)),"encoder":encoder,"fps":fps,
          "shot":row["shot"],"frames":row["frames"],"status":row["status"],
          "source_sha256":row.get("sha256"),"resolution":resolution}
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def cached_segment(cache,row,fps,encoder,ffprobe,encode,resolution=HD):
    key=segment_key(row,fps,encoder,resolution); folder=cache/key
    def verify():
        receipt=studio.read(folder/"receipt.json")
        clip=folder/"segment.mp4"
        if receipt.get("key")!=key or receipt.get("sha256")!=sha(clip):
            raise ValueError("Segment cache receipt mismatch")
        check_clip(clip,row,fps,ffprobe,output=True,resolution=resolution)
        return clip,receipt["sha256"]
    if folder.exists():
        try:
            clip,digest=verify()
            return clip,{"key":key,"sha256":digest,"reused":True}
        except (OSError,ValueError,KeyError,IndexError,TypeError,subprocess.CalledProcessError):
            quarantine=cache/"recovery"; quarantine.mkdir(exist_ok=True)
            folder.rename(quarantine/(key+"-"+uuid.uuid4().hex))
    with tempfile.TemporaryDirectory(prefix=".segment-",dir=cache) as t:
        temp=Path(t)/"entry"; temp.mkdir();clip=temp/"segment.mp4"
        encode(clip)
        check_clip(clip,row,fps,ffprobe,output=True,resolution=resolution)
        digest=sha(clip)
        (temp/"receipt.json").write_text(json.dumps({"key":key,"sha256":digest})+"\n",encoding="utf-8")
        temp.rename(folder)
    clip,digest=verify()
    return clip,{"key":key,"sha256":digest,"reused":False}

def check_audio(path, ffmpeg, ffprobe, frames, expected, channels=1):
    info=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","a",
        "-show_entries","stream=codec_name,sample_rate,channels,duration","-of","json",str(path)],text=True))
    streams=info["streams"]
    if not expected:
        if streams:raise ValueError("Unexpected audio stream")
        return
    if len(streams)!=1:raise ValueError("Expected one narration stream")
    a=streams[0]
    if (a["codec_name"],int(a["sample_rate"]),a["channels"])!=("aac",48000,channels):
        raise ValueError("Unexpected narration format")
    if abs(float(a["duration"])-frames/30)>1024/48000+0.001:
        raise ValueError("Narration duration differs from picture clock")
    run([ffmpeg,"-nostdin","-v","error","-xerror","-i",path,"-map","0:a:0","-f","null","-"])

def assemble(report, manifest, root, out, ffmpeg, ffprobe, cache=None, *, resolution=HD):
    if resolution not in (HD,UHD):
        raise ValueError("Expected HD or UHD review resolution")
    width,height=resolution
    if report["fps"]!=30:
        raise ValueError("Expected 30 fps")
    if out.exists():
        raise ValueError("Output already exists; use a new review directory")
    out.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out.parent).free<15*1024**3:
        raise ValueError("Require 15 GiB free for review assembly")
    ffmpeg=shutil.which(ffmpeg); ffprobe=shutil.which(ffprobe)
    if not ffmpeg or not ffprobe:
        raise ValueError("FFmpeg and FFprobe required")
    fps=report["fps"]
    cache=(cache or out.parent/"editorial-segment-cache").resolve()
    if cache==out or out in cache.parents:raise ValueError("Cache must be outside output")
    cache.mkdir(parents=True,exist_ok=True)
    encoder=tool_identity(ffmpeg)
    narration=None
    if manifest.get("narration") is not None:
        n=manifest["narration"]; narration=resolve(root,n["path"])
        if sha(narration)!=require_sha(n["sha256"]):
            raise ValueError("Narration hash mismatch")
        with wave.open(str(narration),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())!=(48000,1,2,report["frames"]*1600):
                raise ValueError("Narration must use exact full editorial PCM clock")
    audio=narration
    channels=1
    mix=manifest.get("mix")
    if mix is not None:
        if narration is None:raise ValueError("Mix requires sealed narration")
        audio=resolve(root,mix["path"])
        if sha(audio)!=require_sha(mix["sha256"]):raise ValueError("Stereo mix hash mismatch")
        rec=resolve(root,mix["receipt_path"])
        if sha(rec)!=require_sha(mix["receipt_sha256"]):raise ValueError("Mix receipt hash mismatch")
        witness=studio.read(rec)
        expected={"editorial_sha256":report["editorial_sha256"],"narration_sha256":manifest["narration"]["sha256"],
                  "mix_sha256":mix["sha256"],"samples":report["frames"]*1600,"channels":2,
                  "publication_approved":False}
        if any(witness.get(k)!=v for k,v in expected.items()):raise ValueError("Stereo mix receipt mismatch")
        require_sha(witness["score_sha256"])
        with wave.open(str(audio),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())!=(48000,2,2,report["frames"]*1600):
                raise ValueError("Stereo mix must use exact editorial PCM clock")
        channels=2
    # Preflight every candidate before encoding any shot.
    for row in report["shots"]:
        if row["status"]=="unapproved-candidate":
            check_clip(resolve(root,row["path"]),row,fps,ffprobe)
    with tempfile.TemporaryDirectory(prefix="editorial-",dir=out.parent) as tmp:
        work=Path(tmp); segments=[]; segment_receipts=[]
        for i,row in enumerate(report["shots"]):
            name=f"segment-{i:03d}.mp4"; segments.append(name)
            missing=row["status"]=="missing-scene"
            label=("MISSING SCENE / " if missing else "UNAPPROVED CANDIDATE / ")+row["shot"]
            print(f"[{i+1}/{len(report['shots'])}] {label} ({row['frames']} frames)",flush=True)
            # Safe ASCII identifier; fixed status overlay is always visible.
            margin=height//27
            overlay=f"drawtext=text='{label}':fontcolor=white:fontsize={height//30}:box=1:boxcolor=black@0.8:x={margin}:y={margin}"
            if missing:
                shot_title=row["shot"].replace("-"," ").capitalize()
                overlay=(
                    f"drawtext=text='FOOTAGE PENDING':fontcolor=0xf0ba75:fontsize={height//12}:"
                    "x=(w-text_w)/2:y=h*0.34,"
                    "drawbox=x=iw*0.34:y=ih*0.465:w=iw*0.32:h=ih/160:color=0xf0ba75:t=fill,"
                    f"drawtext=text='{shot_title}':fontcolor=white:fontsize={height//23}:"
                    "x=(w-text_w)/2:y=h*0.49,"
                    f"drawtext=text='Editorial placeholder':fontcolor=0xd0d1d2:fontsize={height//37}:"
                    "x=(w-text_w)/2:y=h*0.61"
                )
            cmd=[ffmpeg,"-nostdin","-v","error","-y"]
            if missing:
                cmd+=["-f","lavfi","-i",f"color=c=0x242424:s={width}x{height}:r={fps}"]
            else:
                media=resolve(root,row["path"])
                if sha(media)!=row["sha256"]:raise ValueError("Media changed since preflight")
                cmd+=["-i",media]
            cmd+=["-map","0:v:0","-an","-vf",f"scale={width}:{height}:flags=lanczos,setsar=1,"+overlay,
                  "-frames:v",row["frames"],"-c:v","libx264","-preset","veryfast","-crf","21",
                  "-pix_fmt","yuv420p","-threads","4","-r",fps]
            clip,receipt=cached_segment(cache,row,fps,encoder,ffprobe,lambda dest:run(cmd+[dest]),resolution)
            shutil.copyfile(clip,work/name)
            if sha(work/name)!=receipt["sha256"]:raise ValueError("Cached media changed during copy")
            segment_receipts.append({"shot":row["shot"],**receipt})
        print("Joining picture, muxing audio and verifying every frame",flush=True)
        (work/"concat.txt").write_text("".join("file '"+s+"'\n" for s in segments),encoding="utf-8")
        final=work/"editorial-review.mp4"
        cmd=[ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",work/"concat.txt"]
        if narration:
            if sha(narration)!=manifest["narration"]["sha256"]:raise ValueError("Narration changed")
            if mix and sha(audio)!=mix["sha256"]:raise ValueError("Mix changed")
            cmd+=["-i",audio,"-map","0:v:0","-map","1:a:0","-c:a","aac","-b:a","192k"]
        else:cmd+=["-map","0:v:0","-an"]
        run(cmd+["-c:v","copy","-movflags","+faststart",final])
        check_clip(final,{"frames":report["frames"],"shot":"whole editorial"},fps,ffprobe,output=True,resolution=resolution)
        check_audio(final,ffmpeg,ffprobe,report["frames"],narration is not None,channels)
        run([ffmpeg,"-nostdin","-v","error","-xerror","-i",final,"-map","0:v:0","-f","null","-"])
        report={**report,"segments":segment_receipts,"ffmpeg_identity":encoder,
                "narration_sha256":manifest["narration"]["sha256"] if narration else None,
                "mix_sha256":mix["sha256"] if mix else None,
                "status":"editorial-review-not-final","audio":"draft-stereo-narration-and-score" if mix else ("draft-narration-only" if narration else "no-audio"),
                "resolution":list(resolution),"video_sha256":sha(final)}
        # Publish complete directory atomically, not a partially assembled review.
        published=work/"published";published.mkdir()
        final.replace(published/final.name)
        (published/"editorial-report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        published.rename(out)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode");p.add_argument("--manifest",type=Path)
    p.add_argument("--out",type=Path);p.add_argument("--assemble",action="store_true")
    p.add_argument("--cache",type=Path);p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe")
    p.add_argument("--uhd",action="store_true",help="Deliver the review at 3840×2160")
    a=p.parse_args();plan=editorial_clock.compile_plan(studio.episode_folder(a.episode))
    manifest=studio.read(a.manifest) if a.manifest else {"schema":1,"editorial_sha256":plan_key(plan),"clips":{}}
    root=a.manifest.resolve().parent if a.manifest else Path.cwd()
    report=schedule(plan,manifest,root)
    if a.assemble:
        if not a.out or not a.manifest:p.error("--assemble requires --out and --manifest")
        report=assemble(report,manifest,root,a.out.resolve(),a.ffmpeg,a.ffprobe,a.cache,
                        resolution=UHD if a.uhd else HD)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
