"""Frame-exact stereo editorial mix using existing sealed voice and music, no inference."""
import json, shutil, tempfile, wave, hashlib, subprocess
from pathlib import Path
import narrated_preview as preview, editorial_assembly as ea, editorial_clock, studio, produce

# Narrow recovery of the already rendered mix from the failed receipt writer.
RECOVERY_REVISION="231a844de0b8c9ea7b6be85d31568339c5092f72"

def mix_receipt(key,clock,voice_sha,score_sha,compatibility,wav):
    return {"key":key,"editorial_sha256":ea.plan_key(clock),"narration_sha256":voice_sha,
            "score_sha256":score_sha,"mix_sha256":studio.digest(wav),"samples":clock["samples"],
            "channels":2,"audio_clock_compatibility":compatibility,"publication_approved":False}

def verify_pcm(wav,clock):
    with wave.open(str(wav),"rb") as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())!=(48000,2,2,clock["samples"]):
            raise ValueError("Stereo mix duration changed")

def recover_previous(c,clock,out,voice_sha,score_sha,compatibility,stage):
    old_root=out.parent.parent/("teutoburg-editorial-campaign-"+RECOVERY_REVISION[:12])/"editorial"
    if not old_root.is_dir() or old_root.resolve()==out.resolve():return False
    try:
        code=subprocess.check_output(["git","-C",str(studio.ROOT),"show",RECOVERY_REVISION+":tools/editorial_stereo.py"])
        # Git checkout may have LF or CRLF line endings on Windows.
        for raw in (code,code.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")):
            old_key=produce.fingerprint({"editorial_sha256":ea.plan_key(clock),"narration_sha256":voice_sha,
                "score_sha256":score_sha,"audio_clock_compatibility":compatibility,"implementation":hashlib.sha256(raw).hexdigest(),
                "mixer":studio.digest(Path(preview.__file__)),"ffmpeg":ea.tool_identity(c["ffmpeg"])})
            previous=old_root/("stereo-"+old_key[:24])
            if not previous.is_dir():continue
            wav=previous/"mix.wav";receipt=studio.read(previous/"receipt.json")
            expected=mix_receipt(old_key,clock,voice_sha,score_sha,compatibility,wav)
            expected.pop("audio_clock_compatibility")
            if receipt!=expected:raise ValueError("Previous mix receipt mismatch")
            verify_pcm(wav,clock)
            shutil.copyfile(wav,stage/"mix.wav")
            if studio.digest(stage/"mix.wav")!=receipt["mix_sha256"]:raise ValueError("Recovered mix transfer mismatch")
            print("REUSED VERIFIED PREVIOUS STEREO PCM",flush=True)
            return True
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:
        print("Prior mix not reusable; will mix after rendering:",exc,flush=True)
    return False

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
        expected=mix_receipt(key,clock,voice_sha,files["music/master.wav"],compatibility,wav)
        if witness!=expected:raise ValueError("Stereo mix receipt changed")
        verify_pcm(wav,clock)
        return {"path":wav.relative_to(out).as_posix(),"sha256":witness["mix_sha256"],
                "receipt_path":rec.relative_to(out).as_posix(),"receipt_sha256":studio.digest(rec)}
    if target.exists():return verify()
    if shutil.disk_usage(out).free<2*1024**3:raise ValueError("Insufficient audio staging space")
    with tempfile.TemporaryDirectory(prefix=".stereo-",dir=out) as td:
        stage=Path(td)/"mix";stage.mkdir()
        if not recover_previous(c,clock,out,voice_sha,files["music/master.wav"],compatibility,stage):
            preview.mix(c,audio,stage,{"start_frame":0,"end_frame_exclusive":clock["frames"]})
            if studio.digest(stage/"narration.wav")!=voice_sha:raise ValueError("Narration copy mismatch")
            (stage/"narration.wav").unlink()
        if studio.digest(audio/"music/master.wav")!=files["music/master.wav"]:raise ValueError("Score changed during mix")
        verify_pcm(stage/"mix.wav",clock)
        produce.write_json(stage/"receipt.json",mix_receipt(key,clock,voice_sha,files["music/master.wav"],compatibility,stage/"mix.wav"))
        stage.rename(target)
    return verify()
