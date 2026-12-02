"""Build an explicitly incomplete 1080p editorial assembly from the authoritative film clock.
No candidate is promoted, no pilot clip is silently substituted, no final-render gate is bypassed.
"""
import argparse, hashlib, json, re, shutil, subprocess, tempfile, wave
from pathlib import Path
import editorial_clock, studio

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
            row.update(status="unapproved-candidate",path=c["path"],sha256=c["sha256"])
        rows.append(row); cursor=end
    if cursor!=plan["frames"]:
        raise ValueError("Editorial frame total mismatch")
    present=sum(s["frames"] for s in rows if s["status"]=="unapproved-candidate")
    return {"schema":1,"episode":plan["episode"],"editorial_sha256":key,
            "fps":plan["fps"],"frames":cursor,"planned_shots":len(rows),
            "candidate_shots":sum(s["status"]=="unapproved-candidate" for s in rows),
            "candidate_frames":present,"missing_frames":cursor-present,
            "native_4k_approved_shots":0,"picture_locked":False,"publication_approved":False,"shots":rows}

def run(args, cwd=None):
    subprocess.run([str(x) for x in args],cwd=cwd,check=True,stdin=subprocess.DEVNULL)

def probe(path, ffprobe):
    result=json.loads(subprocess.check_output([ffprobe,"-v","error","-select_streams","v:0",
        "-count_frames","-show_entries","stream=width,height,avg_frame_rate,nb_read_frames",
        "-of","json",str(path)],text=True))
    v=result["streams"][0]
    return int(v["width"]),int(v["height"]),v["avg_frame_rate"],int(v["nb_read_frames"])

def check_clip(path, row, fps, ffprobe, output=False):
    w,h,rate,n=probe(path,ffprobe)
    sizes={(1920,1080)} if output else {(1920,1080),(3840,2160)}
    if (w,h) not in sizes or rate!=f"{fps}/1" or n!=row["frames"]:
        raise ValueError("Wrong source resolution, frame rate or duration: "+row["shot"])

def assemble(report, manifest, root, out, ffmpeg, ffprobe):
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
    narration=None
    if manifest.get("narration") is not None:
        n=manifest["narration"]; narration=resolve(root,n["path"])
        if sha(narration)!=require_sha(n["sha256"]):
            raise ValueError("Narration hash mismatch")
        with wave.open(str(narration),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())!=(48000,1,2,report["frames"]*1600):
                raise ValueError("Narration must use exact full editorial PCM clock")
    # Preflight every candidate before encoding any shot.
    for row in report["shots"]:
        if row["status"]=="unapproved-candidate":
            check_clip(resolve(root,row["path"]),row,fps,ffprobe)
    with tempfile.TemporaryDirectory(prefix="editorial-",dir=out.parent) as tmp:
        work=Path(tmp); segments=[]
        for i,row in enumerate(report["shots"]):
            name=f"segment-{i:03d}.mp4"; segments.append(name)
            missing=row["status"]=="missing-scene"
            label=("MISSING SCENE / " if missing else "UNAPPROVED CANDIDATE / ")+row["shot"]
            # Safe ASCII identifier; fixed status overlay is always visible.
            overlay=f"drawtext=text='{label}':fontcolor=white:fontsize=36:box=1:boxcolor=black@0.8:x=40:y=40"
            cmd=[ffmpeg,"-nostdin","-v","error","-y"]
            if missing:
                cmd+=["-f","lavfi","-i",f"color=c=0x242424:s=1920x1080:r={fps}"]
            else:
                media=resolve(root,row["path"])
                if sha(media)!=row["sha256"]:raise ValueError("Media changed since preflight")
                cmd+=["-i",media]
            cmd+=["-map","0:v:0","-an","-vf","scale=1920:1080:flags=lanczos,setsar=1,"+overlay,
                  "-frames:v",row["frames"],"-c:v","libx264","-preset","veryfast","-crf","21",
                  "-pix_fmt","yuv420p","-threads","4","-r",fps,work/name]
            run(cmd)
            check_clip(work/name,row,fps,ffprobe,output=True)
        (work/"concat.txt").write_text("".join("file '"+s+"'\n" for s in segments),encoding="utf-8")
        final=work/"editorial-review.mp4"
        cmd=[ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",work/"concat.txt"]
        if narration:
            if sha(narration)!=manifest["narration"]["sha256"]:raise ValueError("Narration changed")
            cmd+=["-i",narration,"-map","0:v:0","-map","1:a:0","-c:a","aac","-b:a","192k"]
        else:cmd+=["-map","0:v:0","-an"]
        run(cmd+["-c:v","copy","-movflags","+faststart",final])
        check_clip(final,{"frames":report["frames"],"shot":"whole editorial"},fps,ffprobe,output=True)
        report={**report,"status":"editorial-review-not-final","audio":"draft-narration-only" if narration else "no-audio",
                "resolution":[1920,1080],"video_sha256":sha(final)}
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
    p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe")
    a=p.parse_args();plan=editorial_clock.compile_plan(studio.episode_folder(a.episode))
    manifest=studio.read(a.manifest) if a.manifest else {"schema":1,"editorial_sha256":plan_key(plan),"clips":{}}
    root=a.manifest.resolve().parent if a.manifest else Path.cwd()
    report=schedule(plan,manifest,root)
    if a.assemble:
        if not a.out or not a.manifest:p.error("--assemble requires --out and --manifest")
        report=assemble(report,manifest,root,a.out.resolve(),a.ffmpeg,a.ffprobe)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
