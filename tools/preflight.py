"""Offline dependency and checkpoint inventory. No implicit downloads."""
import importlib.metadata as md, importlib.util, shutil, subprocess
from pathlib import Path
import studio

def inspect(args):
    binaries={}
    names=[] if args.art_only else [args.godot,"ffmpeg","ffprobe"]
    if not args.smoke:names.append("nvidia-smi")
    for name in names:
        path=shutil.which(name)
        if not path:raise RuntimeError("Missing executable: "+name)
        binaries[name]=path
    packages=[]
    models={}
    if args.sdxl_revision:
        packages+=["torch","diffusers","transformers","accelerate","safetensors","Pillow","huggingface-hub"]
        models["stabilityai/stable-diffusion-xl-base-1.0"]=args.sdxl_revision
    if not (args.smoke or args.art_only):
        packages+=["torch","qwen-tts","soundfile","transformers","faster-whisper","huggingface-hub"]
        models["Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice"]=args.tts_revision
        models["Systran/faster-whisper-small"]=args.asr_revision
    versions={name:md.version(name) for name in sorted(set(packages))}
    snapshots={}
    if models:
        from huggingface_hub import snapshot_download
        for model,revision in models.items():
            local=Path(snapshot_download(model,revision=revision,local_files_only=True))
            if local.name!=revision:raise RuntimeError("Snapshot revision mismatch")
            files=[p for p in local.rglob("*") if p.is_file()]
            if not files or any(p.is_symlink() and not p.exists() for p in local.rglob("*")):raise RuntimeError("Incomplete snapshot: "+model)
            # Presence and size are preflight only; native backend load remains definitive.
            snapshots[model]={"revision":revision,"files":len(files),"bytes":sum(p.stat().st_size for p in files)}
    return {"binaries":binaries,"packages":versions,"snapshots":snapshots}
