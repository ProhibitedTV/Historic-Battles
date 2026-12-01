"""Localized narration work orders and independent exact-timing YouTube audio delivery."""
import argparse,json,math,re,shutil,subprocess,sys,textwrap,tempfile,wave
from pathlib import Path
import studio,produce,screenplay

LANGUAGES={"en":"English","es":"Spanish","de":"German","fr":"French","pt-BR":"Portuguese","it":"Italian","ru":"Russian","zh":"Chinese","ja":"Japanese","ko":"Korean"}

def compile_pack(folder,pack):
    script=studio.read(folder/"research"/"screenplay.json")
    board=studio.read(folder/"research"/"film-storyboard.json")
    jobs=screenplay.validate(script,board,folder.name)
    if pack["schema"]!=1 or pack["episode"]!=folder.name or pack["locale"] not in LANGUAGES or pack["locale"]=="en" or pack["status"]!="translation-draft":raise ValueError("Invalid locale pack")
    if not pack["title"].strip() or len(pack["title"])>100 or not pack["description"].strip():raise ValueError("Invalid localized metadata")
    translations=pack["source_lines"]
    if len(translations)!=len(jobs) or [r["id"] for r in translations]!=[j["id"] for j in jobs]:raise ValueError("Translation line coverage or order mismatch")
    output=[]
    for j,r in zip(jobs,translations):
        if r["source"]!=j["subtitle_en"] or not r["translation"].strip():raise ValueError("Stale or missing translation: "+j["id"])
        # Ancient speech audio identity is invariant. Only its subtitles change.
        output.append({"id":j["id"],"shot":j["shot"],"mode":"dub" if j["language"]=="en" else "preserve-original",
                       "source_language":j["language"],"source_text":j["text"],"spoken_text":r["translation"] if j["language"]=="en" else j["text"],
                       "subtitle":r["translation"],"direction":j["direction"],"speaker":j["speaker"],"sources":j["sources"]})
    return {"status":"localized-candidate-orders","episode":folder.name,"locale":pack["locale"],"tts_language":LANGUAGES[pack["locale"]],"title":pack["title"],"description":pack["description"],"jobs":output,"screenplay_sha256":studio.digest(folder/"research"/"screenplay.json"),"publication_approved":False}

def frames(path):
    with wave.open(str(path),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,48000) or not f.getnframes():raise ValueError("Expected 48k mono PCM16")
        return f.getnframes()

def resolve_audio(orders,layout,audio_root,dub_root):
    if layout["screenplay_sha256"]!=orders["screenplay_sha256"]:raise ValueError("Picture lock belongs to another screenplay")
    total=layout["frames"]*1600
    if type(layout["frames"]) is not int or total<=0:raise ValueError("Invalid picture duration")
    slots=layout["lines"];jobs=orders["jobs"]
    if set(slots)!={j["id"] for j in jobs}:raise ValueError("Picture lock does not cover all speech")
    cursor=0;result=[]
    for j in jobs:
        s=slots[j["id"]];start=s["start_sample"];end=s["end_sample"]
        if type(start) is not int or type(end) is not int or start<cursor or end<=start or end>total:raise ValueError("Invalid dialogue slot: "+j["id"])
        cursor=end
        if j["mode"]=="preserve-original":
            path=audio_root.joinpath(*studio.relative(s["file"]).parts)
            if studio.digest(path)!=s["sha256"]:raise ValueError("Original dialogue changed")
        else:
            path=dub_root/(j["id"]+".wav")
            meta=studio.read(path.with_suffix(".wav.json"))
            if meta["sha256"]!=studio.digest(path) or meta["spoken_text"]!=j["spoken_text"] or meta["locale"]!=orders["locale"]:raise ValueError("Dub provenance mismatch")
        length=frames(path)
        if length>end-start:raise ValueError("Translation exceeds locked slot; revise wording/performance, never truncate: "+j["id"])
        result.append({"id":j["id"],"start":start,"end":start+length,"path":path,"sha256":studio.digest(path),"subtitle":j["subtitle"],"mode":j["mode"]})
    return total,result

def silence(dst,count):
    while count:
        n=min(count,48000);dst.writeframesraw(b"\0"*(2*n));count-=n

def deliver(orders,layout,audio_root,dub_root,bed,out,ffmpeg="ffmpeg",ffprobe="ffprobe"):
    total,rows=resolve_audio(orders,layout,audio_root,dub_root)
    if studio.digest(bed)!=layout["music_effects_sha256"]:raise ValueError("Music/effects stem changed")
    # A separately prepared stereo music/effects stem must have the same exact sample length.
    with wave.open(str(bed),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(2,2,48000,total):raise ValueError("Invalid music/effects bed; require exact picture length")
    out.mkdir(parents=True,exist_ok=True)
    final=out/"audio.m4a";wav=out/"audio.wav"
    if final.exists() or wav.exists():raise ValueError("Preserve existing localized candidate")
    with tempfile.TemporaryDirectory(dir=out) as t:
        p=Path(t);voice=p/"voice.wav"
        with wave.open(str(voice),"wb") as dst:
            dst.setparams((1,2,48000,0,"NONE","not compressed"));cursor=0
            for r in rows:
                silence(dst,r["start"]-cursor)
                with wave.open(str(r["path"]),"rb") as src:
                    while True:
                        chunk=src.readframes(48000)
                        if not chunk:break
                        dst.writeframesraw(chunk)
                cursor=r["end"]
            silence(dst,total-cursor)
        mix=p/"mix.wav"
        produce.run([ffmpeg,"-nostdin","-v","error","-y","-i",voice,"-i",bed,"-filter_complex","[0:a]pan=stereo|c0=c0|c1=c0[v];[v][1:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false:latency=true,apad,atrim=end_sample="+str(total)+"[m]","-map","[m]","-ar","48000","-c:a","pcm_s16le",mix])
        with wave.open(str(mix),"rb") as f:
            if (f.getnchannels(),f.getframerate(),f.getnframes())!=(2,48000,total):raise ValueError("Dub duration mismatch")
        m4a=p/"audio.m4a";produce.run([ffmpeg,"-v","error","-y","-i",mix,"-c:a","aac","-b:a","192k",m4a])
        produce.run([ffmpeg,"-v","error","-xerror","-i",m4a,"-f","null","-"])
        shutil.copy2(mix,wav);shutil.copy2(m4a,final)
    for name,selected in (("captions.srt",rows),("historical-dialogue.srt",[r for r in rows if r["mode"]=="preserve-original"])):
        chunks=[]
        for i,r in enumerate(selected,1):
            chunks.append(f"{i}\n{produce.timestamp(r['start']/48000)} --> {produce.timestamp(r['end']/48000)}\n"+"\n".join(textwrap.wrap(r["subtitle"],42))+"\n")
        (out/name).write_text("\n".join(chunks),encoding="utf-8")
    (out/"metadata.json").write_text(json.dumps({"title":orders["title"],"description":orders["description"],"locale":orders["locale"]},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    result={"status":"localized-technical-candidate","locale":orders["locale"],"frames":layout["frames"],"audio_samples":total,"screenplay_sha256":orders["screenplay_sha256"],"picture_sha256":layout["picture_sha256"],"music_effects_sha256":layout["music_effects_sha256"],"line_sha256":{r["id"]:r["sha256"] for r in rows},"files":{n:studio.digest(out/n) for n in ("audio.wav","audio.m4a","captions.srt","historical-dialogue.srt","metadata.json")},"publication_approved":False}
    produce.write_json(out/"acceptance.json",result);return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--pack",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--layout",type=Path);p.add_argument("--original-audio",type=Path);p.add_argument("--dub-audio",type=Path);p.add_argument("--music-effects",type=Path)
    a=p.parse_args();orders=compile_pack(studio.episode_folder(a.episode),studio.read(a.pack));a.out.mkdir(parents=True,exist_ok=True);produce.write_json(a.out/"orders.json",orders)
    if a.layout:
        if not all((a.original_audio,a.dub_audio,a.music_effects)):p.error("Layout requires original and dubbed audio roots and isolated music/effects stem")
        print(json.dumps(deliver(orders,studio.read(a.layout),a.original_audio,a.dub_audio,a.music_effects,a.out),indent=2))
    else:print(json.dumps({"locale":orders["locale"],"lines":len(orders["jobs"]),"dub_lines":sum(j["mode"]=="dub" for j in orders["jobs"]),"publication_approved":False}))
if __name__=="__main__":main()
