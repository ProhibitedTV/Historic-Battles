"""One draft film clock for scene orders, measured voice and subtitles.
Editorial seconds are not historical event times. No picture-lock or cast-render claim.
"""
import math, textwrap, wave, re
from pathlib import Path
import studio, produce, storyboard, screenplay, asr, score

RATE = 48000
ANCIENT_RESERVE = 5 * RATE
MIN_GAP = RATE // 2

def compile_plan(folder):
    board = studio.read(folder/"research"/"film-storyboard.json")
    script = studio.read(folder/"research"/"screenplay.json")
    summary = storyboard.validate(board, folder.name)
    jobs = screenplay.validate(script, board, folder.name)
    scene_orders = {s["id"]:s for c in script["chapters"] for s in c["shots"]}
    groups = {}
    for job in jobs:
        groups.setdefault(job["shot"], []).append(job)
    fps = board["delivery"]["fps"]
    if RATE % fps:
        raise ValueError("Nonintegral samples per frame")
    spf = RATE // fps
    cursor = 0
    shots = []
    for chapter in board["chapters"]:
        for shot in chapter["shots"]:
            end = cursor + shot["seconds"] * fps
            shots.append({"chapter":chapter["id"], "shot":shot["id"],
                "start_frame":cursor, "end_frame_exclusive":end,
                "start_sample":cursor*spf, "end_sample_exclusive":end*spf,
                "camera":{k:shot[k] for k in ("lens_mm_equivalent","framing","lighting","motion")},
                "kind":shot["kind"], "audio_mode":shot["audio_mode"],
                "editorial_action":scene_orders[shot["id"]]["action"],
                "story_intent":shot["text"],
                "evidence_label":shot["evidence_label"], "sources":shot["sources"],
                "required_assets":shot["required_assets"], "scale_reference":shot["scale_reference"],
                "dialogue":[{"id":j["id"],"language":j["language"],"speaker":j["speaker"],
                    "status":"voice-order" if j["language"]=="en" else "linguistic-review-required"}
                    for j in groups.get(shot["id"],[])],
                "scene_and_cast_validation":"pending"})
            cursor = end
    brief = score.read_brief(folder)
    return {"schema":1,"episode":folder.name,"status":"editorial-draft",
        "fps":fps,"samples_per_frame":spf,"sample_rate":RATE,"frames":cursor,
        "samples":cursor*spf,"seconds":summary["target_seconds"],"shots":shots,
        "score_orders":[{"id":c["id"],"requested_seconds":c["seconds"]} for c in brief["cues"]],
        "population_goal":studio.read(folder/"art"/"cast.json")["population_goal"],
        "source_hashes":{p:studio.digest(folder/p) for p in ("research/film-storyboard.json","research/screenplay.json","audio/score.json","art/cast.json")},
        "historical_timing_verified":False,"picture_locked":False,"publication_approved":False}

def verify_sealed_audio_clock(sealed,current):
    """Reuse existing audio only when the score brief hash alone has changed.
    Call after sealed_audio has verified the original receipt and source bytes.
    Score cue order/durations, dialogue, frame/sample boundaries and every
    other source hash must be identical. Never claim the older music follows
    the newer brief.
    """
    old=sealed.get("source_hashes",{}).get("audio/score.json")
    new=current.get("source_hashes",{}).get("audio/score.json")
    if not all(isinstance(x,str) and re.fullmatch(r"[a-f0-9]{64}",x) for x in (old,new)):
        raise ValueError("Missing exact score brief source hashes")
    normalized={**sealed,"source_hashes":{**sealed["source_hashes"],"audio/score.json":new}}
    if normalized!=current:
        differences=sorted(k for k in set(normalized)|set(current) if normalized.get(k)!=current.get(k))
        raise ValueError("Audio belongs to another editorial clock: "+", ".join(differences))
    return {"sealed_score_brief_sha256":old,"current_score_brief_sha256":new,
            "score_brief_changed":old!=new,"audio_reused":True,"publication_approved":False}

def place(plan, counts):
    """Retain screenplay order; silence is an editorial reserve, never fabricated speech."""
    expected = {j["id"] for s in plan["shots"] for j in s["dialogue"] if j["language"]=="en"}
    if set(counts)!=expected or any(type(n) is not int or n<=0 for n in counts.values()):
        raise ValueError("Incomplete or invalid measured English voice durations")
    rows=[]
    for s in plan["shots"]:
        lines=s["dialogue"]
        if not lines:
            continue
        durations=[counts[j["id"]] if j["language"]=="en" else ANCIENT_RESERVE for j in lines]
        available=s["end_sample_exclusive"]-s["start_sample"]
        remaining=available-sum(durations)
        if remaining < MIN_GAP*(len(lines)+1):
            raise ValueError("Voice/reserve overflows shot "+s["shot"]+"; revise editorial duration, never speed up speech")
        gap=remaining//(len(lines)+1)
        cursor=s["start_sample"]+gap
        for j,n in zip(lines,durations):
            rows.append({**j,"shot":s["shot"],"start_sample":cursor,"end_sample_exclusive":cursor+n,
                "status":"measured-english" if j["language"]=="en" else "silent-ancient-reserve"})
            cursor+=n+gap
    return rows

def write_silence(dst, count):
    block=b"\0"*(RATE*2)
    while count:
        n=min(count,RATE)
        dst.writeframesraw(block[:n*2])
        count-=n

def fallback_cues(text,start,end):
    lines=textwrap.wrap(text,42)
    chunks=["\n".join(lines[i:i+2]) for i in range(0,len(lines),2)]
    weights=[len(c) for c in chunks]
    total=sum(weights)
    cursor=start
    result=[]
    consumed=0
    for i,(chunk,w) in enumerate(zip(chunks,weights)):
        consumed+=w
        stop=end if i==len(chunks)-1 else start+(end-start)*consumed//total
        result.append((cursor,stop,chunk))
        cursor=stop
    return result

def render_voice(folder, plan, voice, out):
    """Build a full draft-length PCM narration bed and draft-time English SRT."""
    script=studio.read(folder/"research"/"screenplay.json")
    board=studio.read(folder/"research"/"film-storyboard.json")
    jobs={j["id"]:j for j in screenplay.validate(script,board,folder.name) if j["language"]=="en"}
    records=studio.read(voice/"asr.json")["shots"]
    if set(records)!=set(jobs):
        raise ValueError("ASR inventory differs from screenplay")
    counts={}
    for ident,j in jobs.items():
        path=voice/"audio"/(ident+".wav")
        row=records[ident]
        if studio.digest(path)!=row["sha256"] or row["similarity"]<.8 or not row["words"]:
            raise ValueError("Unverified English line "+ident)
        with wave.open(str(path),"rb") as f:
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,RATE) or f.getnframes()<1:
                raise ValueError("Invalid English PCM "+ident)
            counts[ident]=f.getnframes()
    placements=place(plan,counts)
    captions=[]
    for row in placements:
        if row["language"]!="en":
            continue
        ident=row["id"]
        start,end=row["start_sample"],row["end_sample_exclusive"]
        raw=asr.cues(jobs[ident],records[ident],0)
        measured=[]
        for a,b,text in raw:
            if not math.isfinite(a) or not math.isfinite(b):
                raise ValueError("Nonfinite ASR timing "+ident)
            lo,hi=round(a*RATE),round(b*RATE)
            if lo<0 or hi>counts[ident]+RATE//20 or hi<=lo or lo>=counts[ident]:
                raise ValueError("ASR timing outside line "+ident)
            measured.append((start+lo,min(end,start+hi),text))
        cues=measured or fallback_cues(jobs[ident]["subtitle_en"],start,end)
        row["caption_timing"]="asr-word-timed" if measured else "estimated-within-measured-line"
        row["sha256"]=records[ident]["sha256"]
        captions.extend(cues)
    if any(b<=a for a,b,_ in captions) or any(x[1]>y[0] for x,y in zip(captions,captions[1:])):
        raise ValueError("Invalid or overlapping draft captions")
    out.mkdir(parents=True,exist_ok=True)
    tmp=out/"narration.tmp.wav"
    with wave.open(str(tmp),"wb") as dst:
        dst.setparams((1,2,RATE,0,"NONE","not compressed"))
        cursor=0
        for row in placements:
            if row["language"]!="en":
                continue
            write_silence(dst,row["start_sample"]-cursor)
            path=voice/"audio"/(row["id"]+".wav")
            with wave.open(str(path),"rb") as src:
                while True:
                    data=src.readframes(RATE)
                    if not data:break
                    dst.writeframesraw(data)
            cursor=row["end_sample_exclusive"]
        write_silence(dst,plan["samples"]-cursor)
    with wave.open(str(tmp),"rb") as f:
        if f.getnframes()!=plan["samples"]:raise ValueError("Narration bed length mismatch")
    tmp.replace(out/"narration.wav")
    (out/"draft-en.srt").write_text("\n".join(
        f"{i}\n{produce.timestamp(a/RATE)} --> {produce.timestamp(b/RATE)}\n{text}\n"
        for i,(a,b,text) in enumerate(captions,1)),encoding="utf-8")
    result={"status":"draft-time-english-audio","picture_locked":False,"publication_approved":False,
        "samples":plan["samples"],"placements":placements,
        "files":{p:studio.digest(out/p) for p in ("narration.wav","draft-en.srt")}}
    produce.write_json(out/"draft-voice.json",result)
    return result

def score_map(plan,master):
    """Map measured concatenated cue boundaries to the draft; no forced loops."""
    if master["status"]!="candidate":raise ValueError("Not a candidate score")
    takes=master["plan"]["takes"]
    if [t["id"] for t in takes]!=[t["id"] for t in plan["score_orders"]]:
        raise ValueError("Score cue order mismatch")
    spans=[]
    cursor=0
    for take in takes:
        seconds=take["seconds"]
        if not math.isfinite(seconds) or seconds<=0:raise ValueError("Invalid score duration")
        end=cursor+round(seconds*RATE)
        spans.append({"id":take["id"],"start_sample":cursor,"end_sample_exclusive":end,"sha256":take["sha256"]})
        cursor=end
    if cursor<plan["samples"] or master["seconds"]*RATE<plan["samples"]:
        raise ValueError("Score does not cover draft")
    shots=[]
    for s in plan["shots"]:
        a,b=s["start_sample"],s["end_sample_exclusive"]
        shots.append({"shot":s["shot"],"cues":[{"id":c["id"],"start_sample":max(a,c["start_sample"]),
            "end_sample_exclusive":min(b,c["end_sample_exclusive"])}
            for c in spans if c["start_sample"]<b and c["end_sample_exclusive"]>a]})
    return {"status":"draft-score-map","timing":"measured cue durations; final mix not locked",
        "master_sha256":master["sha256"],"samples":plan["samples"],"shots":shots,
        "cue_spans":spans,"picture_locked":False,"publication_approved":False}
