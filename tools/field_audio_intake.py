"""Preserve authorized original field recordings and create separate review PCM.
Never downloads or claims historical authenticity. Human review is mandatory.
"""
import argparse,hashlib,math,shutil,subprocess,tempfile,wave
from pathlib import Path
import studio,produce
MAX_BYTES=256*1024**2
SOURCES={
    "bueckeberg-rain":{"url":"https://freesound.org/people/inchadney/sounds/11485/","creator":"inchadney","title":"light rain in forest.wav.WAV","license":"CC-BY-4.0","location":"Bückeberg near Minden, Germany","recorded":"2004-05-12","suffix":".wav"},
    "lower-saxony-wind":{"url":"https://freesound.org/people/Porphyr/sounds/209339/","creator":"Porphyr","title":"Windy Autumn Forest Soundscape 2","license":"CC-BY-4.0","location":"Einemhofer Forst, Lower Saxony, Germany","recorded":"2013-12-01","suffix":".wav"},
    "black-forest-storm":{"url":"https://freesound.org/people/RandomRecord19/sounds/714835/","creator":"RandomRecord19","title":"Storm with rain in the forest","license":"CC-BY-4.0","location":"Black Forest, Germany","recorded":None,"suffix":".mp3"}
}
def intake(ident,source,out,expected_sha,authorization,ffmpeg="ffmpeg",ffprobe="ffprobe"):
    if ident not in SOURCES:raise ValueError("Uncommissioned source")
    if not studio.HASH.fullmatch(expected_sha) or authorization!="authorized-original":raise ValueError("Require original acquisition confirmation and SHA-256")
    spec=SOURCES[ident]
    source=source.resolve();out=out.resolve()
    if source.suffix.lower()!=spec["suffix"] or not 0<source.stat().st_size<=MAX_BYTES or studio.digest(source)!=expected_sha:raise ValueError("Unexpected original file")
    if out.exists():raise ValueError("Preserve existing intake")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/"intake";stage.mkdir()
        original=stage/("original"+spec["suffix"]);shutil.copyfile(source,original)
        if studio.digest(original)!=expected_sha:raise ValueError("Source changed during copy")
        info=produce.probe(argparse.Namespace(ffprobe=ffprobe),original)
        streams=info["streams"]
        if len(streams)!=1 or streams[0]["codec_type"]!="audio" or streams[0]["channels"]!=2:raise ValueError("Expected original stereo audio only")
        dur=float(info["format"]["duration"])
        if not math.isfinite(dur) or not 1<=dur<=600:raise ValueError("Unexpected duration")
        pcm=stage/"review.wav"
        subprocess.run([ffmpeg,"-nostdin","-v","error","-xerror","-i",str(original),"-map","0:a:0","-c:a","pcm_s16le","-ar","48000","-ac","2",str(pcm)],check=True)
        with wave.open(str(pcm),"rb") as f:
            n=f.getnframes()
            if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(2,2,48000) or abs(n/48000-dur)>.25:raise ValueError("Review PCM duration mismatch")
        receipt={"schema":1,"id":ident,"metadata":spec,"acquisition_attested":authorization,"original":{"file":original.name,"sha256":expected_sha,"bytes":original.stat().st_size},"review":{"file":pcm.name,"sha256":studio.digest(pcm),"samples":n,"channels":2,"sample_rate":48000},"attribution":spec["title"]+" by "+spec["creator"]+", "+spec["url"]+", https://creativecommons.org/licenses/by/4.0/; review copy resampled to 48 kHz PCM","source_metadata_reverification_required":True,"listening_approved":False,"ecology_approved":False,"publication_approved":False,"modern_analogue_only":True}
        produce.write_json(stage/"intake.json",receipt);stage.rename(out)
    return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--id",choices=SOURCES,required=True);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--sha256",required=True);p.add_argument("--authorization",required=True,choices=["authorized-original"]);a=p.parse_args();print(intake(a.id,a.source,a.out,a.sha256,a.authorization))
