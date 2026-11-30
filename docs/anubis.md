# Anubis dispatcher

One machine-user lock, sequential episodes, per-stage append-only ledger, fail-fast disk and GPU 0 VRAM gate. No execution unless --launch. Uses existing stage content hashes to resume; does not skip validation simply because a ledger says passed. Do not run concurrently with NightGrid or directly invoke other GPU workers. If interrupted, confirm no workers survive before removing a stale lock. Paths and checkpoint SHA values below are placeholders.

```powershell
python tools/anubis.py 009-teutoburg-forest --out D:\Historic-Battles --godot C:\path\Godot_console.exe --art-only --sdxl-revision SDXL_SHA
# Add --launch only when ready.
python tools/anubis.py 009-teutoburg-forest --out D:\Historic-Battles --godot C:\path\Godot_console.exe --art-only --sdxl-revision SDXL_SHA --launch
python tools/anubis.py 009-teutoburg-forest --out D:\Historic-Battles --godot C:\path\Godot_console.exe --profile preview --smoke --launch
```

For narrated production use --tts-revision and --asr-revision with actual exact SHA values. Install faster-whisper and cache Systran/faster-whisper-small explicitly. ASR runs on CPU after TTS exits; it detects transcript mismatches and provides word timing when normalized text matches exactly. Fallback captions are approximate; listening review still needed for names and voice consistency. The cinematic asset gate remains in force. Multiple episode IDs are processed sequentially; draft-only projects are not renderable.
