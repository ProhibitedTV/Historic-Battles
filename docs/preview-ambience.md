# First sound-design derivative

Do not change or rerender the frozen film. After the sealed film-only revision 038e42bf15f10cf9f0514a168108fb8dbaff5a54 has successfully delivered campaign/preview/complete.json, use this separate CPU-only tool from the reviewed development checkout:

```bash
python tools/preview_ambience.py --source "$HB_CAMPAIGN/preview" --out "$HB_AUDIO_REVIEW"
```

The destination must be a new directory outside the source. The tool verifies every original delivery hash, exact frozen plan revision, 4K/30fps frame and PCM contract, then synthesizes original stereo wind and intermittent leaf rustle, retains individual WAV stems, ducks the quiet bed under narration, and respects existing mix headroom. It copies video and subtitle streams, checks every decoded frame and subtitle bytes, and seals the candidate output. No GPU execution, source writes, field recordings or externally licensed samples. No rain or animal species calls are added to the dry frozen landscape. The waveform is illustrative and procedural, not an authentic ancient soundscape; listen before accepting. The synthetic CI fixture is an assembly test, not actual episode footage. Future shot-specific weather, Foley, and dialogue stems need scene and editorial timing evidence.
