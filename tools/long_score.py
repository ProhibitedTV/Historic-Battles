"""Build a continuous candidate score from unique checked generated takes.
No full-film duration cap, no forced looping, no publication approval."""
import argparse,json,math,shutil,subprocess,tempfile
from pathlib import Path
import studio,score,produce

def coverage(cues,required):
    if not math.isfinite(required) or required<=0:raise ValueError("Invalid requested duration")
    seen=set();total=0;selected=[]
    for cue in cues:
        ident=studio.slug(cue["id"])
        if ident in seen:raise ValueError("Duplicate musical cue")
        seen.add(ident)
        seconds=cue["seconds"]
        if not isinstance(seconds,(float,int)) or not math.isfinite(seconds) or seconds<10:raise ValueError("Invalid cue duration")
        total+=seconds;selected.append(ident)
    return {"required_seconds":required,"available_seconds":total,"deficit_seconds":max(0,required-total),"covered":total>=required,"cues":selected}

def assemble(folder,takes,out,required,ffmpeg="ffmpeg",ffprobe="ffprobe"):
    brief=score.read_brief(folder);brief_hash=studio.digest(folder/"audio"/"score.json")
    rows=[];seen_hashes=set()
    for cue in brief["cues"]:
        path=takes/(cue["id"]+"-take-01.wav")
        record=studio.read(path.with_suffix(".json"));h=studio.digest(path)
        if record["status"]!="candidate" or record["sha256"]!=h or record["spec"]["brief_sha256"]!=brief_hash or record["spec"]["cue"]!=cue or h in seen_hashes:
            raise ValueError("Stale, mismatched or repeated score take: "+cue["id"])
        seen_hashes.add(h);rows.append({"id":cue["id"],"seconds":score.inspect_audio(path,ffprobe,ffmpeg),"sha256":h,"path":path})
    status=coverage(rows,required)
    if not status["covered"]:raise ValueError("Unique score coverage deficit: "+str(status["deficit_seconds"])+" seconds; author more cues")
    out.parent.mkdir(parents=True,exist_ok=True);meta=out.with_suffix(".json")
    plan={"brief_sha256":brief_hash,"coverage":status,"takes":[{k:v for k,v in row.items() if k!="path"} for row in rows]}
    if out.exists() or meta.exists():
        if out.is_file() and meta.is_file():
            prior=studio.read(meta)
            if prior["plan"]==plan and prior["sha256"]==studio.digest(out):return prior
        raise ValueError("Existing score master mismatch; preserve candidate")
    # Normalize cue format, use short independent fades at transitions and concatenate lossless PCM.
    # RF64 auto permits long audio masters without classic RIFF's 4 GiB limit.
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        tmp=Path(t);files=[]
        for i,row in enumerate(rows):
            dest=tmp/f"cue-{i:05d}.wav";fade=min(1.5,row["seconds"]/4)
            score.command([ffmpeg,"-nostdin","-v","error","-y","-i",row["path"],"-af",f"aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d={fade},afade=t=out:st={row['seconds']-fade}:d={fade}","-c:a","pcm_s16le",dest])
            files.append(dest)
        listing=tmp/"concat.txt";listing.write_text("".join(f"file '{f.name}'\n" for f in files),encoding="utf-8")
        master=tmp/"master.wav";score.command([ffmpeg,"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",listing,"-c:a","pcm_s16le","-rf64","auto",master])
        actual=score.inspect_audio(master,ffprobe,ffmpeg)
        if actual<required or abs(actual-status["available_seconds"])>.1:raise ValueError("Assembled score coverage mismatch")
        result={"status":"candidate","plan":plan,"seconds":actual,"sha256":studio.digest(master),"publication_approved":False,"rights":"Review generated music and model terms before publication"}
        master.replace(out);produce.write_json(meta,result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--takes",type=Path);p.add_argument("--out",type=Path);p.add_argument("--seconds",type=float,required=True);p.add_argument("--assemble",action="store_true");a=p.parse_args();folder=studio.episode_folder(a.episode)
    if a.assemble:
        if not a.takes or not a.out:p.error("Assembly requires takes directory and output")
        print(json.dumps(assemble(folder,a.takes.resolve(),a.out.resolve(),a.seconds),indent=2))
    else:print(json.dumps(coverage(score.read_brief(folder)["cues"],a.seconds),indent=2))
