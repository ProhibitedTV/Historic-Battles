"""Frame-resolved performance handoff. Narration is offscreen; no invented lip sync."""
import hashlib,math,struct,wave
from pathlib import Path
import studio,produce,screenplay

def orders(folder,plan):
    script=studio.read(folder/"research"/"screenplay.json")
    board=studio.read(folder/"research"/"film-storyboard.json")
    if plan["source_hashes"]["research/screenplay.json"]!=studio.digest(folder/"research"/"screenplay.json"):
        raise ValueError("Stale screenplay")
    jobs=screenplay.validate(script,board,folder.name)
    lookup={j["id"]:j for j in jobs}
    shots=[]
    for s in plan["shots"]:
        tracks=[]
        for line in s["dialogue"]:
            j=lookup.pop(line["id"])
            if (j["shot"],j["speaker"],j["language"])!=(s["shot"],line["speaker"],line["language"]):
                raise ValueError("Performance order differs from screenplay")
            narrator=j["speaker"]=="narrator"
            tracks.append({"id":j["id"],"speaker_role":j["speaker"],"language":j["language"],
                "direction":j["direction"],"kind":j["kind"],
                "delivery":"offscreen-narration" if narrator else "reviewed-recording-required",
                "actor_binding":None,"facial_animation":"not-applicable" if narrator else "blocked",
                "gesture_clip":None,"recording_required":not narrator})
        shots.append({"shot":s["shot"],"start_frame":s["start_frame"],"end_frame_exclusive":s["end_frame_exclusive"],
            "camera":s["camera"],"performance_orders":tracks})
    if lookup:raise ValueError("Missing performance order")
    return {"status":"draft-performance-orders","episode":plan["episode"],"fps":plan["fps"],
        "frames":plan["frames"],"shots":shots,"historical_scene_approved":False,
        "actor_bindings_approved":False,"publication_approved":False}

def windows(plan,voice,performance):
    if voice["samples"]!=plan["samples"] or performance["frames"]!=plan["frames"]:
        raise ValueError("Incompatible performance clock")
    spf=plan["samples_per_frame"]
    if plan["fps"]*spf!=plan["sample_rate"] or plan["frames"]*spf!=plan["samples"]:
        raise ValueError("Invalid frame/sample clock")
    expected=[(s,j) for s in performance["shots"] for j in s["performance_orders"]]
    rows=voice["placements"]
    if len(rows)!=len(expected):raise ValueError("Missing voice placements")
    result=[]
    previous=0
    for (s,j),r in zip(expected,rows):
        if (r["id"],r["speaker"],r["shot"],r["language"])!=(j["id"],j["speaker_role"],s["shot"],j["language"]):
            raise ValueError("Voice and performance order mismatch")
        a,b=r["start_sample"],r["end_sample_exclusive"]
        if type(a) is not int or type(b) is not int or not max(previous,s["start_frame"]*spf)<=a<b<=s["end_frame_exclusive"]*spf:
            raise ValueError("Invalid performance placement")
        narrator=j["delivery"]=="offscreen-narration"
        if r["status"]!=("measured-english" if narrator else "silent-ancient-reserve"):
            raise ValueError("Unexpected voice status")
        first,last=a//spf,(b+spf-1)//spf
        result.append({**j,"shot":s["shot"],"start_sample":a,"end_sample_exclusive":b,
            "first_frame":first,"end_frame_exclusive":last,
            "shot_local_first_frame":first-s["start_frame"],
            "shot_local_end_frame_exclusive":last-s["start_frame"],
            "first_frame_sample_offset":a%spf,"last_frame_sample_count":b-(last-1)*spf,
            "audio_sha256":r.get("sha256") if narrator else None,
            "status":r["status"],"drive_character_mouth":False})
        previous=b
    return result

def measure(plan,voice,performance,path):
    """Read actual PCM one film frame at a time, with explicit silent intervals."""
    if studio.digest(path)!=voice["files"]["narration.wav"]:raise ValueError("Narration checksum mismatch")
    rows=windows(plan,voice,performance)
    result=[]
    spf=plan["samples_per_frame"]
    index=0
    with wave.open(str(path),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes())!=(1,2,plan["sample_rate"],plan["samples"]):
            raise ValueError("Narration PCM mismatch")
        for frame in range(plan["frames"]):
            raw=f.readframes(spf)
            if len(raw)!=2*spf:raise ValueError("Truncated PCM")
            values=struct.unpack("<"+"h"*spf,raw)
            a,b=frame*spf,(frame+1)*spf
            while index<len(rows) and rows[index]["end_sample_exclusive"]<=a:index+=1
            active=[]
            i=index
            while i<len(rows) and rows[i]["start_sample"]<b:
                row=rows[i]
                lo=max(0,row["start_sample"]-a);hi=min(spf,row["end_sample_exclusive"]-a)
                if lo<hi:
                    active.append({"id":row["id"],"status":row["status"],"sample_offset":lo,"sample_count":hi-lo})
                    if row["status"]=="silent-ancient-reserve" and any(values[lo:hi]):
                        raise ValueError("Ancient reserve contains audio")
                i+=1
            rms=math.sqrt(sum(v*v for v in values)/spf)/32768
            peak=max(abs(v) for v in values)/32768
            if not any(x["status"]=="measured-english" for x in active) and peak!=0:
                raise ValueError("Unexpected audio outside measured narration")
            result.append({"frame":frame,"narration_rms":round(rms,7),"narration_peak":round(peak,7),"active":active})
    return {"status":"measured-draft-performance-timing","episode":plan["episode"],"fps":plan["fps"],
        "sample_rate":plan["sample_rate"],"samples_per_frame":spf,"frame_count":plan["frames"],
        "narration_sha256":studio.digest(path),"line_windows":rows,"frames":result,
        "purpose":"narration mix and editorial review; not phonemes, visemes or facial animation",
        "picture_locked":False,"publication_approved":False}
