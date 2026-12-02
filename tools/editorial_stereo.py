"""Frame-exact stereo editorial mix using existing sealed voice and music, no inference."""
import json, shutil, tempfile, wave
from pathlib import Path
import narrated_preview as preview, editorial_assembly as ea, editorial_clock, studio, produce

def generate(c,audio,clock,out,voice_sha):
    _,files,_=preview.sealed_audio(audio)
    compatibility=editorial_clock.verify_sealed_audio_clock(studio.read(audio/"editorial/film-clock.json"),clock)
    if files["editorial/narration.wav"]!=voice_sha:
        raise ValueError("Audio clock changed")
    key=produce.fingerprint({"editorial_sha256":ea.plan_key(clock),"narration_sha256":voice_sha,
        "score_sha256":files["music/master.wav"],"audio_clock_compatibility":compatibility,"implementation":studio.digest(Path(__file__)),
        "mixer":studio.digest(Path(preview.__file__)),"ffmpeg":ea.tool_identity(c["ffmpeg"])})
    target=out/("stereo-"+key[:24]);rec=target/"receipt.json";wav=target/"mix.wav"
    def verify():
        witness=studio.read(rec)
        expected={"key":key,"editorial_sha256":ea.plan_key(clock),"narration_sha256":voice_sha,
                  "score_sha256":files["music/master.wav"],"mix_sha256":studio.digest(wav),
                  "samples":clock["samples"],"channels":2,"audio_clock_compatibility":compatibility,"publication_approved":False}
        if witness!=expected:raise ValueError("Stereo mix receipt changed")
        with wave.open(str(wav),"rb") as f:
            if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())!=(48000,2,2,clock["samples"]):
                raise ValueError("Stereo mix duration changed")
        return {"path":wav.relative_to(out).as_posix(),"sha256":witness["mix_sha256"],
                "receipt_path":rec.relative_to(out).as_posix(),"receipt_sha256":studio.digest(rec)}
    if target.exists():return verify()
    if shutil.disk_usage(out).free<2*1024**3:raise ValueError("Insufficient audio staging space")
    with tempfile.TemporaryDirectory(prefix=".stereo-",dir=out) as td:
        stage=Path(td)/"mix";stage.mkdir()
        preview.mix(c,audio,stage,{"start_frame":0,"end_frame_exclusive":clock["frames"]})
        if studio.digest(stage/"narration.wav")!=voice_sha:raise ValueError("Narration copy mismatch")
        if studio.digest(audio/"music/master.wav")!=files["music/master.wav"]:raise ValueError("Score changed during mix")
        (stage/"narration.wav").unlink()
        produce.write_json(stage/"receipt.json",{"key":key,"editorial_sha256":ea.plan_key(clock),
            "narration_sha256":voice_sha,"score_sha256":files["music/master.wav"],"mix_sha256":studio.digest(stage/"mix.wav"),
            "samples":clock["samples"],"channels":2,"publication_approved":False})
        stage.rename(target)
    return verify()
