"""Compile screenplay into isolated line work orders and audio-timed English subtitles."""
import argparse,json,math,textwrap
from pathlib import Path
import studio,produce,storyboard

ANCIENT={"la-x-classical","gem-x-reconstructed"}
KINDS={"historical-narration","invented-everyday-dialogue","reconstructed-lexical-fragment","reported-ancient-quotation"}

def validate(script,board,ident):
    if script["schema"]!=1 or script["episode"]!=ident or script["status"]!="screenplay-draft":raise ValueError("Invalid screenplay")
    storyboard.validate(board,ident)
    sources={r["id"] for r in script["sources"]}
    if len(sources)!=len(script["sources"]) or any(not r["url"].startswith("https://") for r in script["sources"]):raise ValueError("Invalid sources")
    expected=[(c["id"],s["id"],s["seconds"]) for c in board["chapters"] for s in c["shots"]]
    actual=[(c["id"],s["id"],s["editorial_seconds"]) for c in script["chapters"] for s in c["shots"]]
    if actual!=expected:raise ValueError("Screenplay and storyboard order/durations differ")
    ids=set();jobs=[]
    for chapter in script["chapters"]:
        for shot in chapter["shots"]:
            if not shot["action"].strip() or not shot["evidence_label"].strip():raise ValueError("Missing scene or evidence")
            for line in shot["lines"]:
                ident=studio.slug(line["id"])
                if ident in ids or line["speaker"] not in script["cast"] or line["kind"] not in KINDS:raise ValueError("Invalid line")
                ids.add(ident)
                if not line["text"].strip() or not line["subtitle_en"].strip() or not line["direction"].strip() or not line["sources"] or not set(line["sources"])<=sources:raise ValueError("Missing translation, direction or evidence")
                if line["language"]=="en":
                    if line["backend"]!="qwen3-tts" or line["kind"]!="historical-narration" or line["speaker"]!="narrator":raise ValueError("Narration contract")
                elif line["language"] in ANCIENT:
                    if line["backend"]!="ancient-language-candidate" or line.get("pronunciation_status")!="linguistic-review-required" or line["kind"]=="historical-narration":raise ValueError("Ancient language must not masquerade as supported Qwen output")
                else:raise ValueError("Unknown language")
                jobs.append({"shot":shot["id"],**line})
    return jobs

def export(folder,out):
    path=folder/"research"/"screenplay.json";script=studio.read(path);board=studio.read(folder/"research"/"film-storyboard.json")
    jobs=validate(script,board,folder.name)
    out.mkdir(parents=True,exist_ok=True)
    record={"status":"draft-line-orders","screenplay_sha256":studio.digest(path),"storyboard_sha256":studio.digest(folder/"research"/"film-storyboard.json"),
            "episode":folder.name,"shots":sum(len(c["shots"]) for c in script["chapters"]),"jobs":jobs,
            "narration_lines":sum(l["language"]=="en" for l in jobs),"ancient_lines":sum(l["language"] in ANCIENT for l in jobs),"publication_approved":False}
    produce.write_json(out/"dialogue-orders.json",record)
    return record

def subtitle_cues(script,board,placements,audio_root):
    jobs=validate(script,board,script["episode"]);lookup={j["id"]:j for j in jobs}
    # Layout contains absolute sample offsets, not guessed text lengths.
    if set(placements)!=set(lookup):raise ValueError("Incomplete dialogue placement")
    result=[]
    for ident,j in lookup.items():
        row=placements[ident]
        path=audio_root.joinpath(*studio.relative(row["file"]).parts)
        if studio.digest(path)!=row["sha256"]:raise ValueError("Line audio checksum mismatch")
        start=row["start_sample"]
        if type(start) is not int or start<0:raise ValueError("Invalid sample offset")
        import wave
        with wave.open(str(path),"rb") as f:
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,48000) or f.getnframes()<=0:raise ValueError("Expected mono PCM16 48k")
            samples=f.getnframes()
        if j["language"] in ANCIENT and row.get("language_status") not in {"experimental-candidate","reviewed-pronunciation"}:raise ValueError("Ancient-language audio must be explicitly labeled")
        if row.get("language")!=j["language"]:raise ValueError("Audio language mismatch")
        result.append({"id":ident,"start":start,"end":start+samples,"text":j["subtitle_en"],"foreign":j["language"] in ANCIENT})
    result.sort(key=lambda x:x["start"])
    if any(a["end"]>b["start"] for a,b in zip(result,result[1:])):raise ValueError("Overlapping dialogue; author explicit separate subtitle treatment")
    return result

def write_subtitles(cues,out):
    for name,rows in (("captions.srt",cues),("dialogue-en.srt",[c for c in cues if c["foreign"]])):
        text=[]
        for i,c in enumerate(rows,1):
            wrapped="\n".join(textwrap.wrap(c["text"],42))
            text.append(f"{i}\n{produce.timestamp(c['start']/48000)} --> {produce.timestamp(c['end']/48000)}\n{wrapped}\n")
        (out/name).write_text("\n".join(text),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--placements",type=Path);p.add_argument("--audio-root",type=Path);a=p.parse_args()
    folder=studio.episode_folder(a.episode)
    report=export(folder,a.out);print(json.dumps({k:v for k,v in report.items() if k!="jobs"}))
    if a.placements:
        if not a.audio_root:p.error("Placements require audio root")
        script=studio.read(folder/"research"/"screenplay.json");board=studio.read(folder/"research"/"film-storyboard.json")
        write_subtitles(subtitle_cues(script,board,studio.read(a.placements),a.audio_root.resolve()),a.out)
