# Unattended production contract

The project target is a historically informed cinematic reconstruction, not a landscape montage or a conventional narrated slideshow. The current five-shot landscape pilot is an integration milestone, never a substitute for the 26-shot film.

One-time commissioning: configure existing local model environments, pin checkpoints, source material and character assets, author and validate scenes. Run `python tools/film_readiness.py 009-teutoburg-forest --out readiness.json` to get the explicit scene/narration/asset gaps. `--require-ready` exits nonzero if any required scene, narration or coarse asset role is missing. This does not certify historical accuracy.

Unattended candidate production: one manual launch; all subprocess stdin disabled; sequential GPU stages; exact revision, config and source checksums; existing valid asset, audio and video caches reused; no implicit model downloads. Logs append and flush. A failure leaves a machine-readable job-status.json and partial output rather than asking for input. A successful candidate writes complete.json last with delivery checksums. Relaunching the same completed plan verifies the files and returns without rendering again. Interrupted jobs can reuse sealed stages; stale locks still require checking for a living process before removal. No automatic deletion of mismatched or corrupt source data.

Final review happens after delivery: assess historical evidence, artistic quality, narration, music and usage rights. No automatic publication. Never mark absent character assets or unrendered scenes as successful. The full-film readiness check is currently blocked and is not an unattended full-film launcher yet.

The user can schedule the already-configured local command in their own Task Scheduler or cron after local validation; this repository does not install scheduled tasks or initiate an Anubis run.
