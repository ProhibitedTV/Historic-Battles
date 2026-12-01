"""Five-shot native Godot + FFmpeg integration fixture. Deliberately synthetic audio.
Exercises the actual shot renderer and final assembly, not Qwen/ACE inference."""
import argparse,json,sys,shutil
from pathlib import Path
import film_pipeline as f,produce,studio,survey_cinematic

def main(a):
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    c={"ffmpeg":"ffmpeg","ffprobe":"ffprobe"}
    (out/"stems").mkdir(exist_ok=True)
    rows=[]
    # Native rendering in five distinct camera presets; short technical clips, not a historical event replay.
    for i in range(5):
        ident=f"study-{i+1}";dest=out/"studies"/ident
        survey_cinematic.main(a.source.resolve(),dest,a.godot,a.soil.resolve(),a.forest.resolve(),24,480,270,i,True)
        clip=dest/"survey-study.mp4"
        f.video_only(c,clip,24,480,270)
        receipt=studio.read(dest/"acceptance.json");rows.append({"id":ident,"frames":24,"sha256":studio.digest(clip),"composition":receipt["composition"]})
    if len({r["composition"]["name"] for r in rows})!=5:raise ValueError("Expected five unique camera compositions")
    for name,hz,seconds in (("voice-test",440,0.3),("wind-test",300,2),("score-test",220,12)):
        f.command(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=frequency={hz}:sample_rate=48000:duration={seconds}","-af","volume=2","-c:a","pcm_s16le",out/(name+".wav")])
    for r in rows:
        f.exact_audio(c,out/"voice-test.wav",out/"wind-test.wav",out/"stems"/(r["id"]+".wav"),r["frames"])
    report=f.assemble(c,out,rows,out/"score-test.wav",480,270)
    if report["frames"]!=120 or report["seconds"]!=4:raise ValueError("Five-shot assembly duration mismatch")
    report.update({"status":"native-five-shot-fixture-pass","synthetic_audio":True,"shots":rows})
    produce.write_json(out/"acceptance.json",report)
    print(json.dumps(report),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","soil","forest","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--godot",required=True);main(p.parse_args())
