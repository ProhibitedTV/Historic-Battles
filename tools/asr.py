"""Offline ASR transcription QC; text recognition is not phonetic certification."""
import argparse, difflib, json, re
from pathlib import Path
import studio, produce
MODEL="Systran/faster-whisper-small"

def words(text):return re.findall(r"[a-z0-9]+",text.lower())
def score(expected,actual):
    x,y=words(expected),words(actual)
    return difflib.SequenceMatcher(None,x,y,autojunk=False).ratio()

def inspect(data,work,revision):
    if not re.fullmatch("[a-f0-9]{40}",revision): raise ValueError("Pinned ASR revision required")
    from huggingface_hub import snapshot_download
    from faster_whisper import WhisperModel
    from importlib.metadata import version
    local=snapshot_download(MODEL,revision=revision,local_files_only=True)
    model=WhisperModel(local,device="cpu",compute_type="int8",local_files_only=True)
    report={"model":MODEL,"revision":revision,"package":version("faster-whisper"),"shots":{}}
    for shot in data["shots"]:
        wav=work/"audio"/(shot["id"]+".wav")
        if shot.get("audio_mode")=="ambient":
            report["shots"][shot["id"]]={"sha256":studio.digest(wav),"status":"intentional-ambient","text":"","similarity":1.0,"words":[],"review_required":True}
            continue
        segments,_=model.transcribe(str(wav),language="en",word_timestamps=True,condition_on_previous_text=False,beam_size=5)
        segments=list(segments)
        text=" ".join(x.text.strip() for x in segments)
        ratio=score(shot["text"],text)
        timing=[{"word":w.word.strip(),"start":w.start,"end":w.end} for s in segments for w in (s.words or []) if w.start is not None and w.end is not None]
        report["shots"][shot["id"]]={"sha256":studio.digest(wav),"text":text,"similarity":ratio,"words":timing,"review_required":True}
    produce.write_json(work/"asr.json",report)
    if any(s.get("status")!="intentional-ambient" and (s["similarity"]<0.80 or not s["words"]) for s in report["shots"].values()):
        raise RuntimeError("ASR mismatch; inspect asr.json and review narration before continuing")
    return report

def cues(shot,record,offset):
    # Only use recognized timestamps if normalized tokens agree exactly;
    # otherwise fall back to existing approximate authored captions.
    actual=record["words"]
    if words(" ".join(w["word"] for w in actual))!=words(shot["text"]):return []
    import textwrap
    result=[];start=None;end=0.0;line=""
    for w in actual:
        item=w["word"]
        candidate=(line+" "+item).strip()
        if line and (len(candidate)>80 or w["end"]-start>5):
            result.append((offset+start,offset+end,"\n".join(textwrap.wrap(line,42))))
            line="";start=None
        if start is None:start=w["start"]
        end=w["end"];line=(line+" "+item).strip()
    if line:result.append((offset+start,offset+end,"\n".join(textwrap.wrap(line,42))))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("work",type=Path);p.add_argument("--revision",required=True);a=p.parse_args()
    inspect(produce.episodes()[a.episode],a.work,a.revision)
