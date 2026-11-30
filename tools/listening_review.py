"""Listening review bound to original WAVs and delivery provenance."""
import argparse,json
from pathlib import Path
import studio,produce

def review(work,reviewer,notes):
    data=studio.read(work/"provenance.json")
    if data["settings"]["smoke"]:raise ValueError("Smoke audio is never reviewable as narration")
    if not reviewer.strip() or not notes.strip():raise ValueError("Reviewer and listening notes required")
    if not data.get("asr_sha256") or studio.digest(work/"asr.json")!=data["asr_sha256"]:raise ValueError("ASR evidence required")
    actual={shot["id"]:studio.digest(work/"audio"/(shot["id"]+".wav")) for shot in data["episode"]["shots"]}
    if actual!=data.get("audio_sha256"):raise ValueError("Changed narration")
    if studio.digest(work/"preview.mp4")!=data["video_sha256"]:raise ValueError("Changed final mix")
    produce.write_json(work/"listening-review.json",{"reviewer":reviewer,"notes":notes,"audio_sha256":actual,"video_sha256":data["video_sha256"],"asr_sha256":data["asr_sha256"],"checks":["pronunciation","recurring voice identity","intelligibility","pacing","sound-bed balance"],"listening_approved":True,"publication_approved":False})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("--reviewer",required=True);p.add_argument("--notes",required=True);a=p.parse_args();review(a.work,a.reviewer,a.notes)
