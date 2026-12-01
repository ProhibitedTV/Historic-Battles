# Historic Battles

Local-first historical reconstruction films, rendered on Anubis. **Evidence determines runtime; no arbitrary episode length cap.** Current production milestone: narrated landscape pilot and verified individual scene/rig components, not a completed historical battle film. See [unattended production contract](docs/unattended-production.md) and [single-launch pilot](docs/single-launch-film.md).

## Start on Anubis (Windows PowerShell)
Install Python 3.11, FFmpeg/ffprobe, a CUDA-enabled PyTorch build compatible with your driver, and Godot 4.x console executable. Reuse an existing Qwen TTS environment if compatible. Use local SSD scratch; copy only finished delivery files to NAS. Do not run simultaneously with NightGrid GPU jobs.

```powershell
git clone https://github.com/ProhibitedTV/Historic-Battles.git
cd Historic-Battles
# In the existing CUDA-enabled Python environment:
python -m pip install qwen-tts soundfile huggingface-hub
python tools/produce.py validate
python tools/produce.py render 009-teutoburg-forest --godot "C:\path\to\Godot_console.exe" --out "D:\Historic-Battles"
```

Replace the paths with actual writable local storage and your installed executable. First run needs the Qwen model in the local Hugging Face cache. To explicitly download it, use:
```powershell
python -c "from huggingface_hub import snapshot_download; print(snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice'))"
```
Supply the resulting 40-character snapshot revision with --revision to pin future runs. Without it, the cached main revision is resolved offline and recorded. CPU fallback is explicit (--device cpu). For CI or a quick engine test, add --smoke (synthetic silence, short shots, never a publishable result).

## Scale to an entire channel

```powershell
python tools/produce.py list
python tools/produce.py new 1066-hastings --era medieval --title "The Battle of Hastings"
python tools/produce.py audit 009-teutoburg-forest
# After approved assets and authored scenes exist:
python tools/produce.py render 009-teutoburg-forest --profile cinematic --godot "C:\path\to\Godot_console.exe"
```

New episodes get independent assets, scenes, research, audio and art directories, an empty review manifest and draft episode template. Promote the template to episode.json only after filling the source and shot lists. Optional shared packs live in library/ and are explicitly selected. See [episode contract](docs/episode-contract.md) and [channel plan](channel/README.md). Cinematic mode is intentionally blocked until reviewed assets and scenes exist; preview is not photorealistic. Output namespaces distinguish cinematic and smoke runs. PNG frame sequences replace AVI to avoid its size limit; use ample local scratch space.

## Layout
- battles/rome/<episode>/episode.json: sources, narration, performance direction, shot IDs.
- engine/: Godot scene renderer; no interactive game systems.
- tools/produce.py: validation, isolated TTS subprocess, fixed-FPS shot render, audio-duration synchronization, subtitles, concat and provenance.
- tools/draft.py: optional local Ollama research-to-draft helper; never used as an authority or auto-published.
- docs/production.md: acceptance gates and roadmap.

Every episode receives its own output folder, audio/ and shots/ caches, preview.mp4, captions.srt, description.txt, provenance.json. Cache entries depend on inputs/model/tool versions and hashes; incomplete runs are rebuilt. Separate TTS and rendering processes prevent competing GPU allocations. Existing finished files are not uploaded automatically. One render process per output root; no concurrent writers. Render assets remain outside Git.

## References
- [Godot movie rendering](https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html)
- [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)
- [Afterhours voice studio](https://github.com/ProhibitedTV/NightGrid-Afterhours/blob/89cc7d4f28b42d19b74eeb785b2969b298009d73/tools/voice/studio.py)

## Historical art department
See [Anubis art pipeline](docs/art-department.md) for episode-specific work orders, pinned offline SDXL concept generation, contact sheets and reviewed GLB intake. Cinematic camera, crowd and atmosphere components are available for authored scenes.

## Anubis production queue
See [dispatcher](docs/anubis.md), [mesh refinement](docs/mesh-production.md) and [materials and original audio candidates](docs/material-sound.md). The native Linux CI smoke test validates Godot PNG frames, H.264/AAC output, decoding and cleanup. It uses a 640×360 silent schematic preview; Forward+ photorealism is not yet verified.

## Woodland cinematography
See [woodland candidate and character refinement](docs/woodland-production.md). Candidate rendering is isolated from approved cinematic production; native Forward+ and non-silent test evidence is retained separately.

## Historical score
Each episode may own an `audio/score.json` brief. Narrated renders with a brief require a reviewed full-length score; the final mix ducks the continuous instrumental beneath narration and fades at episode boundaries. See [score production](docs/score-production.md). The silent native baseline remains untouched.

## Geographic terrain accuracy
Teutoburg uses the [Kalkriese survey terrain workflow](battles/rome/009-teutoburg-forest/research/terrain.md). Official one-metre DGM1 data and separately reviewed ancient-surface hypotheses are kept distinct; no procedural substitute is claimed to be the real terrain.
