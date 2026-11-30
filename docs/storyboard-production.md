# Teutoburg documentary structure
The evidence-linked research/storyboard.json is the proposed long-form editorial outline, not the original five-shot technical fixture. Six chapters, 13 shot briefs, 440 seconds provisional runtime. Exact historical hour, routes and positions are unknown. Separate source-based historical narration from generic noncombat illustrations, modern surveyed geography and editorial atmosphere. Do not present the reconstructed individual likenesses or weather as documented facts.
Run:
```powershell
python tools/storyboard.py 009-teutoburg-forest --out D:\Historic-Battles\storyboards
```
The ledger includes per-shot source references, draft durations and light presets. engine/editorial_light.gd consumes those light presets in an authored scene using an explicitly assigned storyboard path, directional light and environment. Staging must include the storyboard JSON as a catalogued asset to use it in a production scene. It is a reusable component; not yet wired into the real survey study or a full narrated episode. The rain-inspired preset is lighting/fog, not precipitation simulation. Existing preview and Forward+ fixtures remain independent. Full historical script, actual scene assets, soundtrack length and narration review remain outstanding. Expand the score brief to cover final narration before score generation.
