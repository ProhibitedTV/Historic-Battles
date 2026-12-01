"""Single-command end-to-end narrated landscape pilot. Never claims historical or publication approval."""
import argparse,datetime,json,math,os,re,shutil,subprocess,sys,wave
from pathlib import Path
import studio,produce,score,asr,production_quality,render_finish,picture_integrity

EPISODE="009-teutoburg-forest"
TOOLS=studio.ROOT/"tools"
def command(args,env=None):
    print("RUN",*map(str,args),flush=True)
    subprocess.run(list(map(str,args)),check=True,env=env,stdin=subprocess.DEVNULL)
def logged_command(args,log,env=None):
    """Stream child output to console and durable per-stage log, including failed runs."""
    cmd=list(map(str,args));log.parent.mkdir(parents=True,exist_ok=True)
    with log.open("a",encoding="utf-8") as stream:
        stream.write("\n=== "+datetime.datetime.now(datetime.timezone.utc).isoformat()+" "+repr(cmd)+" ===\n");stream.flush()
        with subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace",bufsize=1) as child:
            try:
                for line in child.stdout:
                    stream.write(line);stream.flush()
                    print(line,end="",flush=True)
                result=child.wait()
            except BaseException:
                child.terminate()
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:child.kill();child.wait()
                raise
        stream.write("EXIT "+str(result)+"\n");stream.flush();os.fsync(stream.fileno())
    if result:raise subprocess.CalledProcessError(result,cmd)

def tracked_revision(root=studio.ROOT):
    """A commit SHA must describe the actual tracked production code."""
    revision=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    changes=subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"],text=True).strip()
    if changes:raise ValueError("Tracked checkout differs from committed revision; commit or isolate edits before production")
    return revision

def resolve_config(path):
    c=studio.read(path)
    if c["schema"]!=1 or c["episode"]!=EPISODE:raise ValueError("Unsupported pilot configuration")
    for key in ("gis_python","voice_python","music_python","asr_python","godot","ffmpeg","ffprobe"):
        if not isinstance(c[key],str) or not c[key].strip():raise ValueError("Missing executable "+key)
    for key in ("tts_revision","asr_revision"):
        if not re.fullmatch("[a-f0-9]{40}",c[key]):raise ValueError("Exact cached revision required: "+key)
    for key in ("afterhours_tools","music_home","music_checkpoint"):
        if not isinstance(c[key],str) or not c[key].strip():raise ValueError("Missing existing path "+key)
    if c["music_profile"] not in ("legacy","studio","studio-4b-cpu"):raise ValueError("Invalid music profile")
    if type(c["min_vram"]) is not int or c["min_vram"]<6144:raise ValueError("At least 6144 MiB free VRAM")
    return production_quality.config(c)
def check_config(c):
    for k in ("gis_python","voice_python","music_python","asr_python","godot","ffmpeg","ffprobe"):
        if not shutil.which(c[k]):raise ValueError("Executable missing: "+k+" "+c[k])
    for k in ("afterhours_tools","music_home"):
        if not Path(c[k]).is_dir():raise ValueError("Existing directory missing: "+k)
    if not Path(c["music_checkpoint"]).is_file():raise ValueError("Existing checkpoint ledger missing")
    runner=Path(c["afterhours_tools"])/"nightgrid_music_batch.py"
    if not runner.is_file():raise ValueError("Missing existing Afterhours music runner")
    if not shutil.which("nvidia-smi"):raise ValueError("Missing nvidia-smi")
    if Path(shutil.which(c["ffmpeg"])).name not in ("ffmpeg","ffmpeg.exe") or Path(shutil.which(c["ffprobe"])).name not in ("ffprobe","ffprobe.exe"):raise ValueError("Use standard ffmpeg and ffprobe executables")
    env={**os.environ,"HF_HUB_OFFLINE":"1","TRANSFORMERS_OFFLINE":"1","ANUBIS_MUSIC_HOME":str(Path(c["music_home"]).resolve())}
    if c.get("windows_godot"):
        if not Path(c["windows_godot"]).is_file() or not shutil.which("wslpath"):raise ValueError("Windows Godot or WSL path translation missing")
        env["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    env["PATH"]=os.pathsep.join([str(Path(shutil.which(c["ffmpeg"])).parent),str(Path(shutil.which(c["ffprobe"])).parent),env["PATH"]])
    checks=[("gis_python","import rasterio,numpy,PIL"),
            ("voice_python","import torch,soundfile,qwen_tts; from huggingface_hub import snapshot_download; snapshot_download('"+produce.MODEL+"',revision='"+c["tts_revision"]+"',local_files_only=True); assert torch.cuda.is_available()"),
            ("asr_python","import faster_whisper; from huggingface_hub import snapshot_download; snapshot_download('"+asr.MODEL+"',revision='"+c["asr_revision"]+"',local_files_only=True)"),
            ("music_python","import torch,fcntl; assert torch.cuda.is_available()")]
    for k,script in checks:command([c[k],"-c",script],env)
    command([c["godot"],"--version"],env)
    command([c["ffmpeg"],"-version"],env)
    command([c["ffprobe"],"-version"],env)
    render_finish.preflight(c["ffmpeg"])
    # Verify backend imports, profile and pinned on-disk checkpoint data before TTS.
    music_check="import sys,json; sys.path.insert(0,sys.argv[1]); import nightgrid_music_batch as b; p=sys.argv[2]; assert b.HOME.is_dir(); b.check_profile_ram(p); assert b.checkpoint_record(b.PROFILES[p],p)==json.load(open(sys.argv[3],encoding='utf-8')), 'checkpoint ledger mismatch'"
    command([c["music_python"],"-c",music_check,str(runner.parent),c["music_profile"],str(Path(c["music_checkpoint"]).resolve())],env)
    return runner,env

def video_only(c,clip,frames,w,h):
    args=argparse.Namespace(ffprobe=c["ffprobe"])
    streams=produce.probe(args,clip)["streams"]
    if len(streams)!=1:raise ValueError("Expected video-only study")
    v=streams[0]
    if (v["codec_type"],v["codec_name"],v["width"],v["height"],v["avg_frame_rate"],int(v.get("nb_frames",0)))!=("video","h264",w,h,"30/1",frames):
        raise ValueError("Study render dimensions or frame count mismatch")
def reusable_study(c,clip,key,frames,w,h):
    """Validate media and all required evidence together; never reuse partial output."""
    if not produce.valid(clip,key):return False
    try:
        video_only(c,clip,frames,w,h)
        production_quality.verify(clip,frames,w,h)
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        print("INVALID STUDY CACHE:",clip,str(exc),flush=True)
        return False
    return True

def preserve_failed_study(work,study):
    """Keep invalid or interrupted study evidence outside the active render namespace."""
    if not study.exists():return None
    study=study.resolve();work=work.resolve()
    relative=study.relative_to(work)
    if len(relative.parts)==1 and relative.parts[0]=="renderer-probe":label="renderer-probe"
    elif len(relative.parts)==2 and relative.parts[0]=="studies":label="shot-"+studio.slug(relative.parts[1])
    else:raise ValueError("Unexpected study recovery path")
    archive=work/"recovery";archive.mkdir(exist_ok=True)
    index=1
    while (archive/(label+"-"+str(index).zfill(4))).exists():index+=1
    dest=archive/(label+"-"+str(index).zfill(4))
    study.rename(dest)
    print("PRESERVED INVALID STUDY:",dest,flush=True)
    return dest

def exact_audio(c,voice,bed,out,frames):
    # 1600 PCM samples per 30-fps frame. Encode AAC only once in the final film.
    samples=frames*1600
    command([c["ffmpeg"],"-nostdin","-v","error","-y","-i",voice,"-stream_loop","-1","-i",bed,
        "-filter_complex",f"[0:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=end_sample={samples}[v];[1:a]aresample=48000,aformat=channel_layouts=mono,volume=0.12,atrim=end_sample={samples}[b];[v][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9:level=false:latency=true,apad,atrim=end_sample={samples}[a]",
        "-map","[a]","-c:a","pcm_s16le","-ar","48000","-ac","1",out])
    with wave.open(str(out),"rb") as f:
        if f.getnframes()!=samples or f.getframerate()!=48000 or f.getnchannels()!=1:raise ValueError("Exact PCM duration failed")

def assemble(c,work,rows,music,w,h):
    frames=sum(r["frames"] for r in rows);seconds=frames/30
    if score.inspect_audio(music,c["ffprobe"],c["ffmpeg"])<seconds:raise ValueError("Generated score does not cover film; no silent fallback or automatic looping")
    clips=work/"concat.txt"
    clips.write_text("".join("file 'studies/"+r["id"]+"/survey-study.mp4'\n" for r in rows),encoding="utf-8")
    voice=work/"foreground.wav"
    audio_list=work/"concat-audio.txt"
    audio_list.write_text("".join("file 'stems/"+studio.slug(r["id"])+".wav'\n" for r in rows),encoding="utf-8")
    command([c["ffmpeg"],"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",audio_list,"-c:a","pcm_s16le","-rf64","auto",voice])
    dry=work/"foreground.tmp.mp4"
    command([c["ffmpeg"],"-nostdin","-v","error","-y","-f","concat","-safe","1","-i",clips,"-i",voice,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-ar","48000","-t",str(seconds),dry])
    args=argparse.Namespace(ffprobe=c["ffprobe"])
    produce.check_video(args,dry,frames,w,h)
    tmp=work/"film.tmp.mp4";final=work/"film.mp4"
    score.mix(dry,music,tmp,seconds,-32,c["ffmpeg"])
    meta=produce.check_video(args,tmp,frames,w,h)
    command([c["ffmpeg"],"-v","error","-xerror","-i",tmp,"-f","null","-"])
    # Check the final mixed stream is not silent; human listening review remains mandatory.
    import array
    total=0;energy=0
    with subprocess.Popen([c["ffmpeg"],"-nostdin","-v","error","-i",str(tmp),"-map","0:a","-ac","1","-ar","8000","-f","s16le","-"],stdout=subprocess.PIPE) as proc:
        while True:
            raw=proc.stdout.read(65536)
            if not raw:break
            a=array.array("h");a.frombytes(raw);total+=len(a);energy+=sum(x*x for x in a)
        if proc.wait():raise ValueError("Audio RMS decode failed")
    if not total or math.sqrt(energy/total)<100:raise ValueError("Silent final mix")
    picture=picture_integrity.verify(tmp,work,rows,c["ffmpeg"])
    tmp.replace(final);dry.unlink()
    return {"frames":frames,"seconds":seconds,"resolution":[w,h],"picture_integrity":picture,"video_sha256":studio.digest(final),"audio_rms":math.sqrt(energy/total),"publication_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--config",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--idle-confirmed",action="store_true");p.add_argument("--launch",action="store_true");p.add_argument("--preflight",action="store_true");p.add_argument("--render-probe-only",action="store_true",help="Acquire visual sources and test the local renderer, then exit before TTS/music");p.add_argument("--job-id",default="teutoburg-film-pilot-001");a=p.parse_args()
    c=resolve_config(a.config);data=produce.episodes()[EPISODE]
    print(json.dumps({"mode":"landscape-pilot","shots":len(data["shots"]),"resolution":c["resolution"],"narration":"Qwen3-TTS","music":"existing ACE-Step","output":str(a.out),"launch":a.launch,"publication_approved":False},indent=2))
    if a.preflight:
        check_config(c);print("LOCAL_PREFLIGHT_PASS (no inference or rendering)");return
    if a.render_probe_only and not a.launch:p.error("--render-probe-only requires --launch and --idle-confirmed")
    if not a.launch:return
    if not a.idle_confirmed:raise ValueError("Confirm all other local GPU jobs are idle")
    revision=tracked_revision()
    runner,env=check_config(c)
    env["ANUBIS_MUSIC_HOME"]=str(Path(c["music_home"]).resolve())
    env["PATH"]=os.pathsep.join([str(Path(shutil.which(c["ffmpeg"])).parent),str(Path(shutil.which(c["ffprobe"])).parent),env["PATH"]])
    work=a.out.resolve()/studio.slug(a.job_id);work.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(work).free<15*1024**3:raise ValueError("Require at least 15 GiB free on output volume")
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    def log(event,stage,**extra):
        with (work/"pipeline.jsonl").open("a",encoding="utf-8") as f:
            f.write(json.dumps({"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),"event":event,"stage":stage,**extra})+"\n");f.flush();os.fsync(f.fileno())
    def stage(name,python,script,params,gpu=False):
        log("start",name)
        produce.write_json(work/"job-status.json",{"state":"running","stage":name,"log":"logs/"+name+".log","publication_approved":False})
        try:
            if gpu:
                free=subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True)
                if int(free.splitlines()[0].strip())<c["min_vram"]:raise ValueError("Insufficient free VRAM")
            logged_command([c[python],TOOLS/script,*params],work/"logs"/(studio.slug(name)+".log"),env)
        except BaseException as e:log("failed",name,error=str(e));raise
        log("passed",name)
    try:
        plan={"revision":revision,"config":c,
              "episode_sha256":studio.digest(studio.episode_folder(EPISODE)/"episode.json"),"score_brief_sha256":studio.digest(studio.episode_folder(EPISODE)/"audio"/"score.json"),
              "runner_sha256":studio.digest(runner),"checkpoint_sha256":studio.digest(Path(c["music_checkpoint"]))}
        if (work/"plan.json").exists() and studio.read(work/"plan.json")!=plan:raise ValueError("Existing pilot revision/configuration differs; preserve prior output")
        if tracked_revision()!=revision:raise ValueError("Checkout changed during commissioning")
        produce.write_json(work/"plan.json",plan)
        completion=work/"complete.json"
        if completion.exists():
            prior=studio.read(completion)
            if prior["plan_sha256"]!=studio.digest(work/"plan.json"):raise ValueError("Completed job plan mismatch")
            for name,h in prior["files"].items():
                if studio.digest(work/name)!=h:raise ValueError("Completed delivery checksum mismatch: "+name)
            log("passed","already-complete");print("CANDIDATE FILM:",work/"film.mp4");return
        produce.write_json(work/"job-status.json",{"state":"running","publication_approved":False})
        stage("photographic-maps","gis_python","source_materials.py",["--out",work/"sourced","--download"])
        stage("woodland-geometry","gis_python","forest_candidates.py",["--out",work/"forest","--count","6","--leaf-count","1800","--bark",work/"sourced"/"tree-bark"])
        stage("ambience","gis_python","sound_candidates.py",[EPISODE,"--out",work/"sounds","--seconds","45"])
        survey=work/"survey"
        if not (survey/"overview"/"terrain.json").exists():stage("survey","gis_python","official_survey_fixture.py",["--out",survey])
        raw=survey/"raw"/"dgm1_32_438_5804_1_ni_2017.tif"
        if studio.digest(raw)!="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe":raise ValueError("Survey source pin mismatch")
        # Prove the actual renderer, Windows/WSL bridge and imported assets before model inference.
        probe_dir=work/"renderer-probe";probe_clip=probe_dir/"survey-study.mp4"
        w,h=production_quality.RESOLUTIONS[c["resolution"]]
        visual_flags=["--enhanced"]
        probe_key=produce.fingerprint([plan,"local-renderer-probe-v2",studio.digest(work/"forest"/"forest.json"),studio.digest(work/"sourced"/"forest-ground"/"material.json")])
        if not reusable_study(c,probe_clip,probe_key,24,w,h):
            archived=preserve_failed_study(work,probe_dir)
            if archived:log("preserved","native-renderer-probe",archive=str(archived.relative_to(work)))
            stage("native-renderer-probe","gis_python","survey_cinematic.py",["--source",survey/"raw","--out",probe_dir,"--godot",c["godot"],"--soil",work/"sourced"/"forest-ground","--forest",work/"forest","--frames","24","--width",str(w),"--height",str(h),"--view","2",*visual_flags],True)
            video_only(c,probe_clip,24,w,h)
            production_quality.verify(probe_clip,24,w,h)
            produce.seal(probe_clip,probe_key)
        video_only(c,probe_clip,24,w,h)
        production_quality.verify(probe_clip,24,w,h)
        if a.render_probe_only:
            produce.write_json(work/"job-status.json",{"state":"renderer-probe-pass","video":"renderer-probe/survey-study.mp4","publication_approved":False})
            log("passed","renderer-probe-only");print("NATIVE RENDERER PROBE:",probe_clip);return
        # Actual narration duration determines required footage and music length.
        stage("qwen-narration","voice_python","produce.py",["voice",EPISODE,"--out",work/"voice","--revision",c["tts_revision"],"--ffmpeg",c["ffmpeg"]],True)
        vwork=work/"voice"/EPISODE
        stage("asr-review","asr_python","asr.py",[EPISODE,vwork,"--revision",c["asr_revision"]])
        rows=[{"id":s["id"],"frames":produce.shot_frames(s,produce.duration(vwork/"audio"/(s["id"]+".wav")))} for s in data["shots"]]
        produce.write_json(work/"timing.json",rows)
        scratch=max(2*1024**3,(max(r["frames"] for r in rows)+render_finish.WARMUP)*w*h*4)
        if shutil.disk_usage(work).free<scratch+10*1024**3:raise ValueError("Insufficient output scratch for largest shot plus music/asset reserve: "+str(scratch+10*1024**3))
        stage("ace-step-score","music_python","generate_score.py",[EPISODE,"--out",work/"music","--afterhours-tools",Path(c["afterhours_tools"]).resolve(),"--runner-sha256",plan["runner_sha256"],"--checkpoint-record",Path(c["music_checkpoint"]).resolve(),"--profile",c["music_profile"],"--cue","frontier-suite","--takes","1","--launch"],True)
        music=work/"music"/EPISODE/"frontier-suite-take-01.wav"
        mr=studio.read(music.with_suffix(".json"))
        if studio.digest(music)!=mr["sha256"]:raise ValueError("Score checksum failed")
        required=sum(r["frames"] for r in rows)/30
        if score.inspect_audio(music,c["ffprobe"],c["ffmpeg"])<required:
            stage("ace-step-additional-score","music_python","generate_score.py",[EPISODE,"--out",work/"music","--afterhours-tools",Path(c["afterhours_tools"]).resolve(),"--runner-sha256",plan["runner_sha256"],"--checkpoint-record",Path(c["music_checkpoint"]).resolve(),"--profile",c["music_profile"],"--cue","human-suite","--cue","somber-suite","--cue","reflection-suite","--takes","1","--launch"],True)
            stage("continuous-score","gis_python","long_score.py",[EPISODE,"--takes",work/"music"/EPISODE,"--out",work/"music"/"master.wav","--seconds",str(required),"--assemble"])
            music=work/"music"/"master.wav"
        (work/"stems").mkdir(exist_ok=True)
        for i,r in enumerate(rows):
            dest=work/"studies"/r["id"];clip=dest/"survey-study.mp4";key=produce.fingerprint([plan,r,w,h,i,studio.digest(work/"forest"/"forest.json"),studio.digest(work/"sourced"/"forest-ground"/"material.json")])
            if not reusable_study(c,clip,key,r["frames"],w,h):
                archived=preserve_failed_study(work,dest)
                if archived:log("preserved","godot-"+r["id"],archive=str(archived.relative_to(work)))
                stage("godot-"+r["id"],"gis_python","survey_cinematic.py",["--source",survey/"raw","--out",dest,"--godot",c["godot"],"--soil",work/"sourced"/"forest-ground","--forest",work/"forest","--frames",str(r["frames"]),"--width",str(w),"--height",str(h),"--view",str(i),*visual_flags],True)
                production_quality.verify(clip,r["frames"],w,h)
                produce.seal(clip,key)
            video_only(c,clip,r["frames"],w,h)
            r["visual_acceptance"]=production_quality.verify(clip,r["frames"],w,h)
            r["video_sha256"]=studio.digest(clip)
            exact_audio(c,vwork/"audio"/(r["id"]+".wav"),work/"sounds"/EPISODE/"woodland-wind.wav",work/"stems"/(r["id"]+".wav"),r["frames"])
        if tracked_revision()!=revision:raise ValueError("Checkout changed during production")
        report=assemble(c,work,rows,music,w,h)
        final_video=next(v for v in produce.probe(argparse.Namespace(ffprobe=c["ffprobe"]),work/"film.mp4")["streams"] if v["codec_type"]=="video")
        report["final_color"]=render_finish.verify_color(final_video)
        captions=[];offset=0;transcript=studio.read(vwork/"asr.json")
        for shot,row in zip(data["shots"],rows):
            cues=asr.cues(shot,transcript["shots"][shot["id"]],offset)
            if not cues:
                import textwrap
                lines=textwrap.wrap(shot["text"],42);chunks=["\n".join(lines[i:i+2]) for i in range(0,len(lines),2)]
                duration=produce.duration(vwork/"audio"/(shot["id"]+".wav"));cursor=offset;total=sum(map(len,chunks))
                for chunk in chunks:
                    end=cursor+duration*len(chunk)/total;cues.append((cursor,end,chunk));cursor=end
            for start,end,line in cues:captions.append(f"{len(captions)+1}\n{produce.timestamp(start)} --> {produce.timestamp(end)}\n{line}\n")
            offset+=row["frames"]/30
        (work/"captions.srt").write_text("\n".join(captions),encoding="utf-8")
        (work/"description.txt").write_text(data["title"]+"\n\nLandscape integration pilot; not a complete historical reconstruction.\n\nSources:\n"+"\n".join(s["title"]+" — "+s["url"] for s in data["sources"]),encoding="utf-8")
        (work/"review.txt").write_text("UNAPPROVED LANDSCAPE PILOT. Modern survey with illustrative vegetation, not a battle reconstruction. Synthetic Qwen narration and original candidate ACE-Step music. Review historical evidence, pronunciation, score, source and model rights before any publication.",encoding="utf-8")
        command([c["ffmpeg"],"-v","error","-y","-ss",str(report["seconds"]*.45),"-i",work/"film.mp4","-frames:v","1","-q:v","2",work/"thumbnail.jpg"])
        report.update(status="technical-pilot-pass",visual_policy=production_quality.POLICY,plan_sha256=studio.digest(work/"plan.json"),music_sha256=studio.digest(music),voice_sha256={r["id"]:studio.digest(vwork/"audio"/(r["id"]+".wav")) for r in rows},asr_sha256=studio.digest(vwork/"asr.json"),shots=rows,delivery_sha256={n:studio.digest(work/n) for n in ("captions.srt","review.txt","thumbnail.jpg","description.txt")})
        produce.write_json(work/"acceptance.json",report)
        produce.write_json(completion,{"state":"complete-candidate","plan_sha256":studio.digest(work/"plan.json"),"files":{name:studio.digest(work/name) for name in ("film.mp4","captions.srt","thumbnail.jpg","review.txt","description.txt","acceptance.json")},"publication_approved":False})
        produce.write_json(work/"job-status.json",{"state":"complete-candidate","video":"film.mp4","publication_approved":False})
        log("passed","film",report=report);print("CANDIDATE FILM:",work/"film.mp4")
    except BaseException as e:
        produce.write_json(work/"job-status.json",{"state":"failed","error":str(e),"publication_approved":False});log("failed","pipeline",error=str(e));raise
    finally:lock.unlink()

if __name__=="__main__":main()
