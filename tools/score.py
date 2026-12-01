"""Episode-specific original score briefs, approved intake and continuous final mix."""
import argparse, json, math, shutil, subprocess, tempfile
from pathlib import Path
import studio

def command(args):
    subprocess.run(list(map(str,args)),check=True)


def historical_policy(brief):
    """Validate structured review requirements when an episode adopts this policy."""
    policy=brief.get("historical_review")
    if policy is None:return None
    if not isinstance(policy,dict):raise ValueError("Invalid historical score policy")
    for key in ("palette","forbidden","required_checks"):
        items=policy.get(key)
        if not isinstance(items,list) or not items or not all(isinstance(x,str) and x.strip() for x in items) or len(set(items))!=len(items):
            raise ValueError("Invalid historical score policy: "+key)
    if set(policy["required_checks"])!=set(("listened_to_entire_master","period_palette_plausible","no_anachronistic_instruments_or_production","no_modern_functional_harmony","uncertainty_disclosed")):
        raise ValueError("Incomplete historical listening review policy")
    if not isinstance(policy.get("composition"),str) or not policy["composition"].strip():raise ValueError("Missing composition constraints")
    return policy

def generation_direction(brief,cue):
    policy=historical_policy(brief)
    parts=[brief["direction"],cue["direction"]]
    if policy:
        parts.extend(("Only this instrumental palette: "+", ".join(policy["palette"])+".",policy["composition"],"Exclude: "+", ".join(policy["forbidden"])+"."))
    return " ".join(parts)

def verify_historical_review(brief,review,brief_hash,audio_hash,reviewer):
    policy=historical_policy(brief)
    if policy is None:return
    if not isinstance(review,dict) or review.get("brief_sha256")!=brief_hash or review.get("sha256")!=audio_hash or review.get("reviewer")!=reviewer:
        raise ValueError("Historical review required for these exact score and brief bytes")
    checks=review.get("checks")
    if not isinstance(checks,dict) or set(checks)!=set(policy["required_checks"]) or any(v is not True for v in checks.values()):
        raise ValueError("All historical listening checks must explicitly pass")
    if not isinstance(review.get("notes"),str) or not review["notes"].strip():raise ValueError("Historical listening notes required")

def read_brief(folder):
    brief=studio.read(folder/"audio"/"score.json")
    if brief["schema"]!=1 or brief["episode"]!=folder.name or not brief["sources"]:
        raise ValueError("Invalid score brief")
    if not -36<=brief["target_lufs"]<=-28:raise ValueError("Score must remain subtle")
    for key in ("period","culture","direction","uncertainty"):
        if not brief[key].strip():raise ValueError("Missing score context")
    policy=historical_policy(brief)
    seen=set()
    for cue in brief["cues"]:
        ident=studio.slug(cue["id"])
        if ident in seen or not cue["direction"].strip() or not 30<=cue["seconds"]<=600:
            raise ValueError("Invalid cue")
        if policy and cue.get("key")!="":raise ValueError("Period score must not force a modern key")
        seen.add(ident)
    if not seen:raise ValueError("No cues")
    return brief

def inspect_audio(path,ffprobe="ffprobe",ffmpeg="ffmpeg"):
    raw=subprocess.check_output([ffprobe,"-v","error","-select_streams","a","-show_streams","-of","json",str(path)],text=True)
    streams=json.loads(raw)["streams"]
    if len(streams)!=1:raise ValueError("One music stream required")
    s=streams[0]
    if s["codec_name"] not in ("pcm_s16le","pcm_s24le","pcm_f32le") or int(s["sample_rate"])!=48000 or s["channels"] not in (1,2):
        raise ValueError("Music requires 48 kHz mono/stereo PCM WAV")
    seconds=float(s["duration"])
    if not math.isfinite(seconds) or seconds<10:raise ValueError("Music too short")
    raw=subprocess.check_output([ffmpeg,"-v","error","-t","10","-i",str(path),"-f","s16le","-ac","1","-ar","8000","-"])
    import array
    samples=array.array("h");samples.frombytes(raw)
    if not samples or math.sqrt(sum(x*x for x in samples)/len(samples))<20:raise ValueError("Silent music opening")
    return seconds

def selection(folder,ffprobe="ffprobe",ffmpeg="ffmpeg"):
    brief=read_brief(folder)
    record=studio.read(folder/"audio"/"score-selection.json")
    if record["brief_sha256"]!=studio.digest(folder/"audio"/"score.json") or record["episode"]!=folder.name:
        raise ValueError("Stale score selection")
    if not all(record[k].strip() for k in ("reviewer","notes","rights","origin")) or record["approved"] is not True:
        raise ValueError("Music review and rights required")
    path=folder/"audio"/"generated"/"score.wav"
    if studio.digest(path)!=record["sha256"]:raise ValueError("Score hash mismatch")
    verify_historical_review(brief,record.get("historical_review"),record["brief_sha256"],record["sha256"],record["reviewer"])
    inspect_audio(path,ffprobe,ffmpeg)
    return path,record,brief

def approve(folder,source,reviewer,notes,rights,origin,historical_review=None):
    brief=read_brief(folder)
    if not all(x.strip() for x in (reviewer,notes,rights,origin)):raise ValueError("Review and rights metadata required")
    verify_historical_review(brief,historical_review,studio.digest(folder/"audio"/"score.json"),studio.digest(source),reviewer)
    inspect_audio(source)
    target=folder/"audio"/"generated"/"score.wav"
    record=folder/"audio"/"score-selection.json"
    if target.exists() or record.exists():raise ValueError("Preserve existing score; explicitly archive before replacing")
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp=target.with_suffix(".tmp.wav");shutil.copy2(source,tmp)
    tmp.replace(target)
    result={"episode":folder.name,"brief_sha256":studio.digest(folder/"audio"/"score.json"),"sha256":studio.digest(target),"reviewer":reviewer,"notes":notes,"rights":rights,"origin":origin,"approved":True}
    if historical_policy(brief):result["historical_review"]=historical_review
    temp=record.with_suffix(".tmp");temp.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");temp.replace(record)

def mix(video,track,dest,seconds,target_lufs,ffmpeg="ffmpeg"):
    if not -36<=target_lufs<=-28 or not math.isfinite(seconds) or seconds<1:raise ValueError("Invalid mix settings")
    # Continuous score across cuts; soundtrack length must already cover the film.
    # Normalize music before ducking, leave foreground intact; limiter for combined peaks.
    fade=min(2.0,seconds/4)
    filters=(
      "[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,asplit=2[voice][side];"
      f"[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I={target_lufs}:TP=-9:LRA=7,aresample=48000,"
      f"atrim=duration={seconds},afade=t=in:d={fade},afade=t=out:st={seconds-fade}:d={fade}[music];"
      "[music][side]sidechaincompress=threshold=0.045:ratio=3:attack=80:release=550[ducked];"
      "[voice][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false:latency=true[out]"
    )
    command([ffmpeg,"-nostdin","-v","error","-y","-i",video,"-i",track,"-filter_complex",filters,
             "-map","0:v:0","-map","[out]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-t",str(seconds),"-movflags","+faststart",dest])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["plan","approve","verify"]);p.add_argument("episode")
    p.add_argument("--file",type=Path);p.add_argument("--reviewer",default="");p.add_argument("--notes",default="");p.add_argument("--rights",default="");p.add_argument("--origin",default="")
    p.add_argument("--historical-review",type=Path,help="Human listening review JSON bound to exact source and score brief")
    a=p.parse_args();folder=studio.episode_folder(a.episode)
    if a.action=="plan":print(json.dumps(read_brief(folder),indent=2))
    elif a.action=="verify":print(selection(folder)[1])
    else:
        if a.file is None:p.error("--file required")
        approve(folder,a.file,a.reviewer,a.notes,a.rights,a.origin,studio.read(a.historical_review) if a.historical_review else None)
