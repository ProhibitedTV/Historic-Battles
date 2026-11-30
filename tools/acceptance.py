"""Independent native delivery checks and evidence ledger."""
import argparse,json,subprocess
from pathlib import Path
import studio

def accept(work,smoke=False,ffprobe="ffprobe",ffmpeg="ffmpeg"):
    data=studio.read(work/"provenance.json")
    if data["settings"]["smoke"]!=smoke: raise ValueError("Profile mismatch")
    for name,hash_value in [("preview.mp4",data["video_sha256"]),("thumbnail.jpg",data["thumbnail_sha256"])]:
        if studio.digest(work/name)!=hash_value: raise ValueError("Delivery checksum mismatch: "+name)
    for name,hash_value in data["shots"].items():
        if studio.digest(work/"shots"/name)!=hash_value: raise ValueError("Shot checksum mismatch")
    for name,h in data.get("delivery_sha256",{}).items():
        if studio.digest(work/name)!=h:raise ValueError("Delivery metadata checksum mismatch")
    for name,h in data.get("audio_sha256",{}).items():
        if studio.digest(work/"audio"/(name+".wav"))!=h:raise ValueError("Narration checksum mismatch")
    if data.get("asr_sha256") and studio.digest(work/"asr.json")!=data["asr_sha256"]:raise ValueError("ASR checksum mismatch")
    for name in ("captions.srt","description.txt","review.txt"):
        if not (work/name).is_file(): raise ValueError("Missing delivery file "+name)
    if not smoke and not (work/"captions.srt").stat().st_size: raise ValueError("Missing captions")
    if (work/"render.lock").exists() or (work/"frames").exists() or list(work.rglob("*.tmp.mp4")):
        raise ValueError("Render cleanup incomplete")
    meta=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_streams","-of","json",str(work/"preview.mp4")],text=True))
    v=next(s for s in meta["streams"] if s["codec_type"]=="video")
    a=next(s for s in meta["streams"] if s["codec_type"]=="audio")
    if [v["width"],v["height"]]!=data["settings"]["resolution"]:raise ValueError("Delivery resolution mismatch")
    expected=round(data["duration"]*30)
    if int(v["nb_frames"])!=expected or abs(float(v["duration"])-float(a["duration"]))>0.16:
        raise ValueError("Frame count or A/V duration mismatch")
    subprocess.run([ffmpeg,"-v","error","-xerror","-i",str(work/"preview.mp4"),"-f","null","-"],check=True)
    result={"status":"technical-pass","frames":expected,"video_duration":float(v["duration"]),"audio_duration":float(a["duration"]),"video_sha256":data["video_sha256"],"cleanup":True,"publication_approved":False}
    (work/"acceptance.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("--smoke",action="store_true");p.add_argument("--ffprobe",default="ffprobe");p.add_argument("--ffmpeg",default="ffmpeg");a=p.parse_args();accept(a.work,a.smoke,a.ffprobe,a.ffmpeg)
