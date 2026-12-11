# Historic Battles

We produce historically accurate, ultra-photorealistic battle documentaries for YouTube on Anubis. The finished audiovisual episode is the product. See the [channel delivery contract](channel/README.md). **Evidence determines runtime; no arbitrary episode length cap.** Current production milestone: narrated landscape pilot and verified individual scene/rig components, not a completed historical battle film. See [unattended production contract](docs/unattended-production.md) and [single-launch pilot](docs/single-launch-film.md).

## Film credits and attribution

Maintain the [living Teutoburg end-credits ledger](battles/rome/009-teutoburg-forest/CREDITS.md) in every relevant research, asset, audio or contributor PR. Reconcile the ledger with actual final-cut provenance and rights before publication. Source candidates are not approved credits.

## Full-film cast goal

Approximately **40,000 distinct human identities** across the completed film; the current illustrative identity roster totals 38,720. Historical headcounts remain uncertain and reusable body/head/clothing components are not counted as finished people. The current landscape pilot contains no human cast, and a separate native study has one candidate character. See [population and art budget](battles/rome/009-teutoburg-forest/research/cast.md).

See [camera-resolved character budget](docs/character-render-budget.md) for foreground quality, background animation and provisional GPU limits. The [native neutral crowd study](docs/native-neutral-crowd.md) now exercises repeated animated human candidate geometry at 1,024 instances in CI, with 10,000 and 40,000 instance local stress-test configurations. It is not a distinct approved cast or an RTX 3060 benchmark.

## Full-film editorial and audio commissioning

[Full-film audio night](docs/full-film-audio-night.md) prepares the complete draft's editorial ledger, cast identity inventory, dialogue orders, English listening reel and candidate continuous score. The no-launch command requires no models; inference requires an existing commissioned config and explicit idle confirmation. It does not claim picture-locked subtitles, ancient-language approval or a complete film.

See the [unified editorial clock](docs/editorial-clock.md) for exact shot windows, measured English narration, draft subtitles and soundtrack mapping.

## Production commissioning on Anubis

Start with the [integrated commissioning runbook](docs/anubis-commissioning-runbook.md) for the full draft audio lane and progressive native crowd studies.

There is one mandatory visual policy: **cinema-v12-batched-forest**, with native 4K as the default and 1080p as the minimum deliberate delivery resolution. No lower-detail production edition. The current runnable production is the five-shot narrated landscape candidate; it is not the full historical film.

Reuse existing WSL Python environments, offline Qwen/ASR caches, Afterhours ACE-Step runner and checkpoint ledger, and installed Godot. Do not download duplicate models or run alongside NightGrid GPU work. Prefer a spacious Windows-visible output volume if using Windows Godot through the WSL bridge. The bridge is unit-tested but not yet verified on Anubis.

From the existing repository in WSL:

```bash
python tools/produce.py validate
python tools/film_readiness.py 009-teutoburg-forest
python tools/commission_film.py --help
```

Commission using the actual installed paths and exact cached revisions as described in [single-launch film](docs/single-launch-film.md). Commissioning without --launch only preflights; execution requires explicit --launch --idle-confirmed. For the same commissioned configuration, an actual native renderer-only probe (`--render-probe-only --launch --idle-confirmed`) can run before expensive inference, and a later same-plan launch resumes from accepted evidence.

For changed revisions or configurations use a new job ID; never overwrite sealed previous evidence. No unattended publication. Technical smoke/preview commands are for engineering validation only.

## Reconciled validation evidence

- [Mixed character integration standard CI](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46571400320): 85 tests, seven skipped; editorial and crowd regressions passed together.
- [Mixed character native sourced-assets CI](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46571393618): 1080p skeletal foreground plus 1,024 animated background instances passed its native test; consult complete workflow status for remaining regression evidence.

- [Full-film editorial clock CI](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46570478261): 81 tests, seven skipped; actual synthetic PCM placement regression passed.
- [Native neutral crowd standard CI](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46570753982): 79 tests, seven skipped, on the independent pre-merge branch.
- [Native sourced human assets and crowd study](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46570735773): the 1,024-instance native human candidate step passed; consult the complete workflow conclusion for combined woodland regression.

- [Main revision c6e98bf: standard CI, 56 tests](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46560497679)
- [Same revision: native 1080p combined character/woodland and pinned materials](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46560497639): 36 retained frames, 177 trees in 24 full-detail batches, zero reported transform error, 3,450 ground details and 24 fallen timbers.
- [Earlier 014c909: completed HD/UHD and five-shot native mux](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46558534655): 120-frame synthetic-audio assembly with decoded-picture identity. Historical engineering evidence only; this is not an alternative lower-quality production edition.
- [Current mandatory-policy HD/UHD gate](https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46560497746): consult its actual conclusion before local commissioning. A successful technical test does not establish visual or historical approval.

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
- engine/: Godot scene renderer; no interactive game systems. Default native validation uses [Godot 4.8 stable](https://godotengine.org/download/archive/4.8-stable/). Keep the previous editor for frozen runs and the engine-specific experimental raw-capture and [calibrated lighting tests](docs/godot-48-migration.md).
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
See [dispatcher](docs/anubis.md), [mesh refinement](docs/mesh-production.md) and [materials and original audio candidates](docs/material-sound.md). The native Linux CI smoke test validates Godot PNG frames, H.264/AAC output, decoding and cleanup. It uses a 640×360 silent schematic preview; Native Forward+ landscape and character studies have passed technical acceptance; photorealism remains subject to visual review.

## Woodland cinematography
See [woodland candidate and character refinement](docs/woodland-production.md). Candidate rendering is isolated from approved cinematic production; native Forward+ and non-silent test evidence is retained separately.

## Historical score
Each episode may own an `audio/score.json` brief. Narrated renders with a brief require a reviewed full-length score; the final mix ducks the continuous instrumental beneath narration and fades at episode boundaries. See [score production](docs/score-production.md). The silent native baseline remains untouched.

## Geographic terrain accuracy
Teutoburg uses the [Kalkriese survey terrain workflow](battles/rome/009-teutoburg-forest/research/terrain.md). Official one-metre DGM1 data and separately reviewed ancient-surface hypotheses are kept distinct; no procedural substitute is claimed to be the real terrain.
