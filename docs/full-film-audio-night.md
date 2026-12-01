# Full-film editorial and audio commissioning on Anubis

This lane prepares the actual full draft rather than extending the landscape pilot by duplicating footage. The 26-shot / 985-second editorial plan, 38,720 illustrative cast identities, 40,000 identity goal, 18 English narration lines, 10 ancient-language review orders and four original instrumental score briefs are already authored. Scene blocking is editorial camera/noncombat illustration only; no historical event movement or timing is reconstructed. Missing approved scenes and characters remain explicit blockers. This lane does not launch a character simulation or deliver a completed film.

From the existing clean Git checkout and an existing commissioned local config, use:

```bash
python tools/film_audio_night.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Production
```

The above requires no GPU or models. For the actual voice and soundtrack lane (only after all other GPU work is idle, and after the existing local config is commissioned):

```bash
python tools/film_audio_night.py 009-teutoburg-forest --out /mnt/z/Historic-Battles/Production --config /path/to/existing-film-local.json --launch --idle-confirmed
```

Use the actual local config path; do not copy the example paths blindly. It shares the existing Historic Battles GPU lock, checks the existing Qwen/ASR/ACE-Step cache and exact revisions, and writes durable stage logs. The English narration uses the existing offline voice backend and ASR. The listening reel and its captions are sample-based review assets, **not film-timed subtitles**. Ancient speech remains explicitly blocked pending a compatible backend and linguistic review. Four original score cues are generated from the existing ACE-Step checkpoint and assembled only if actual measured duration covers the draft runtime; no automatic looping. Outputs under teutoburg-audio-night-001 include editorial-readiness.json, editorial/ (storyboard ledger and dialogue orders), cast/ (identity inventory), voice/ (individual PCM, ASR, review reel and SRT), music/ (candidate takes and full score), job-status.json, logs/ and completion hashes. Same revision/config only; changed plans require a new job ID.

The independent full-quality five-shot landscape pilot can be run using the existing film_pipeline.py command once the audio lane exits and frees the lock. It uses a separate candidate cache and may regenerate its own score cue; no simultaneous launches. The native 4K production gate is unchanged. Actual GPU runs are unverified until executed on Anubis.

The [unified editorial clock](editorial-clock.md) additionally exports shot-specific production action, camera requirements, sample-aligned draft English narration and captions, and measured score-to-shot mapping. Use a new job ID for this changed plan. Ancient-language dialogue and actual picture remain unapproved.
