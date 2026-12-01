"""Commission the full draft's English narration and original score, not a completed film.
Reuse existing local environments; explicit launch, shared GPU lock, no automatic model downloads.
"""
import argparse,json,os,shutil,subprocess,sys,wave
from pathlib import Path
import studio,produce,screenplay,storyboard,cast_plan,film_readiness,film_pipeline,score,long_score,asr,editorial_clock,performance_cues

def narrative(folder):
    orders=screenplay.validate(studio.read(folder/"research"/"screenplay.json"),studio.read(folder/"research"/"film-storyboard.json"),folder.name)
    episode=studio.read(folder/"episode.json")
    return {**episode,"shots":[{"id":j["id"],"text":j["text"],"direction":j["direction"],"audio_mode":"narrated"} for j in orders if j["language"]=="en"]},orders

def prepare(folder,out):
    out.mkdir(parents=True,exist_ok=True)
    board=storyboard.export(folder,out/"editorial",True)
    dialogue=screenplay.export(folder,out/"editorial")
    cast=cast_plan.generate(folder,out/"cast",308)
    ready=film_readiness.inspect(folder)
    coverage=long_score.coverage(score.read_brief(folder)["cues"],board["target_seconds"])
    if not coverage["covered"]:raise ValueError("Planned score too short")
    clock=editorial_clock.compile_plan(folder)
    produce.write_json(out/"editorial"/"film-clock.json",clock)
    produce.write_json(out/"editorial"/"performance-orders.json",performance_cues.orders(folder,clock))
    data,orders=narrative(folder)
    report={"status":"full-film-draft-prepared","episode":folder.name,"storyboard":board,"english_voice_orders":len(data["shots"]),"ancient_language_pending":[j["id"] for j in orders if j["language"] in screenplay.ANCIENT],"score_coverage":coverage,"cast_population":cast["population"],"population_goal":ready["population_goal"],"full_film_readiness":ready,"subtitle_status":"English listening and draft-time captions after actual audio; final multilingual subtitles require reviewed dialogue and picture lock","publication_approved":False}
    produce.write_json(out/"editorial-readiness.json",report)
    return report

def voice_worker(folder,out,c,mode):
    data,_=narrative(folder)
    (out/"audio").mkdir(parents=True,exist_ok=True)
    if mode=="voice":
        produce.voice(argparse.Namespace(device="cuda",revision=c["tts_revision"],ffmpeg=c["ffmpeg"]),data,out)
    else:
        asr.inspect(data,out,c["asr_revision"])

def review_reel(folder,work):
    """Audio-only English listening candidate. Not film time or picture-locked subtitles."""
    data,_=narrative(folder)
    transcript=studio.read(work/"asr.json")
    lines=[];placements=[];cursor=0;gaps=24000
    # Keep the isolated recordings authoritative; stream-copy sample-aligned PCM.
    reel=work/"english-listening.wav";tmp=work/"english-listening.tmp.wav"
    with wave.open(str(tmp),"wb") as dst:
        dst.setparams((1,2,48000,0,"NONE","not compressed"))
        for i,line in enumerate(data["shots"]):
            path=work/"audio"/(line["id"]+".wav")
            row=transcript["shots"][line["id"]]
            if studio.digest(path)!=row["sha256"] or row["similarity"]<.8 or not row["words"]:raise ValueError("Unverified English line")
            with wave.open(str(path),"rb") as src:
                if (src.getnchannels(),src.getsampwidth(),src.getframerate())!=(1,2,48000) or not src.getnframes():raise ValueError("Invalid PCM")
                count=src.getnframes()
                while True:
                    chunk=src.readframes(48000)
                    if not chunk:break
                    dst.writeframesraw(chunk)
            cues=asr.cues(line,row,cursor/48000)
            if not cues:
                import textwrap
                cues=[(cursor/48000,(cursor+count)/48000,"\n".join(textwrap.wrap(line["text"],42)))]
            for start,end,text in cues:
                if start<cursor/48000-.001 or end>(cursor+count)/48000+.05 or end<=start:raise ValueError("ASR cue out of line bounds")
                lines.append(f"{len(lines)+1}\n{produce.timestamp(max(start,cursor/48000))} --> {produce.timestamp(min(end,(cursor+count)/48000))}\n{text}\n")
            placements.append({"id":line["id"],"start_sample":cursor,"end_sample":cursor+count,"sha256":row["sha256"],"word_timing":bool(asr.cues(line,row,0))})
            cursor+=count
            if i+1<len(data["shots"]):dst.writeframesraw(b"\0"*(gaps*2));cursor+=gaps
    tmp.replace(reel)
    (work/"english-listening.srt").write_text("\n".join(lines),encoding="utf-8")
    result={"status":"english-audio-review-only","samples":cursor,"lines":placements,"files":{n:studio.digest(work/n) for n in ("english-listening.wav","english-listening.srt","asr.json")},"picture_locked":False,"publication_approved":False}
    produce.write_json(work/"listening-review.json",result);return result

def run(folder,out,config,launch=False,idle=False):
    if launch and (not idle or config is None):raise ValueError("Launch requires existing config and explicit idle confirmation")
    if not launch:return prepare(folder,out)
    c=film_pipeline.resolve_config(config)
    revision=film_pipeline.tracked_revision()
    runner,env=film_pipeline.check_config(c)
    out.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out).free<15*1024**3:raise ValueError("At least 15 GiB free output storage")
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    def stage(name,cmd,gpu=False):
        produce.write_json(out/"job-status.json",{"state":"running","stage":name,"publication_approved":False})
        if gpu:
            rows=subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).splitlines()
            if not rows or int(rows[0].strip())<c["min_vram"]:raise ValueError("GPU VRAM below threshold")
        film_pipeline.logged_command(cmd,out/"logs"/(name+".log"),env)
    try:
        plan={"revision":revision,"config":c,"runner_sha256":studio.digest(runner),"checkpoint_sha256":studio.digest(Path(c["music_checkpoint"])),"source_hashes":{n:studio.digest(folder/n) for n in ("episode.json","research/screenplay.json","research/film-storyboard.json","audio/score.json","art/cast.json")}}
        if (out/"audio-night-plan.json").exists() and studio.read(out/"audio-night-plan.json")!=plan:raise ValueError("Changed job plan; use new job ID")
        produce.write_json(out/"audio-night-plan.json",plan)
        report=prepare(folder,out)
        script=Path(__file__).resolve();voice=out/"voice"
        stage("full-english-narration",[c["voice_python"],script,folder.name,"--out",voice,"--config",config,"--worker","voice"],True)
        stage("english-asr",[c["asr_python"],script,folder.name,"--out",voice,"--config",config,"--worker","asr"])
        listening=review_reel(folder,voice)
        clock=studio.read(out/"editorial"/"film-clock.json")
        draft_voice=editorial_clock.render_voice(folder,clock,voice,out/"editorial")
        performance=studio.read(out/"editorial"/"performance-orders.json")
        produce.write_json(out/"editorial"/"frame-performance.json",performance_cues.measure(clock,draft_voice,performance,out/"editorial"/"narration.wav"))
        stage("full-score",[c["music_python"],studio.ROOT/"tools"/"generate_score.py",folder.name,"--out",out/"music","--afterhours-tools",c["afterhours_tools"],"--runner-sha256",plan["runner_sha256"],"--checkpoint-record",c["music_checkpoint"],"--profile",c["music_profile"],"--takes","1","--launch"],True)
        master=long_score.assemble(folder,out/"music"/folder.name,out/"music"/"master.wav",report["storyboard"]["target_seconds"],c["ffmpeg"],c["ffprobe"])
        produce.write_json(out/"editorial"/"draft-score-map.json",editorial_clock.score_map(clock,master))
        if film_pipeline.tracked_revision()!=revision:raise ValueError("Checkout changed during production")
        result={"status":"full-draft-audio-candidates","picture_locked":False,"ancient_dialogue_ready":False,"publication_approved":False,"files":{n:studio.digest(out/n) for n in ("editorial-readiness.json","editorial/film-clock.json","editorial/performance-orders.json","editorial/frame-performance.json","editorial/narration.wav","editorial/draft-en.srt","editorial/draft-voice.json","editorial/draft-score-map.json","voice/listening-review.json","voice/english-listening.wav","voice/english-listening.srt","music/master.wav","music/master.json")},"score_seconds":master["seconds"],"english_lines":len(listening["lines"])}
        produce.write_json(out/"audio-night-complete.json",result)
        produce.write_json(out/"job-status.json",{"state":"complete-candidate","publication_approved":False});return result
    except BaseException as exc:
        produce.write_json(out/"job-status.json",{"state":"failed","error":str(exc),"publication_approved":False});raise
    finally:lock.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);p.add_argument("--config",type=Path);p.add_argument("--job-id",default="teutoburg-audio-night-001");p.add_argument("--launch",action="store_true");p.add_argument("--idle-confirmed",action="store_true");p.add_argument("--worker",choices=["voice","asr"],help=argparse.SUPPRESS);a=p.parse_args()
    folder=studio.episode_folder(a.episode)
    if a.worker:
        if not a.config:p.error("Worker requires config")
        lock=Path.home()/".historic-battles-anubis.lock"
        if not lock.is_file() or lock.read_text().strip()!=str(os.getppid()):p.error("Worker requires the owning dispatcher lock")
        voice_worker(folder,a.out.resolve(),film_pipeline.resolve_config(a.config),a.worker)
    else:
        print(json.dumps(run(folder,a.out.resolve()/studio.slug(a.job_id),a.config.resolve() if a.config else None,a.launch,a.idle_confirmed),indent=2))
