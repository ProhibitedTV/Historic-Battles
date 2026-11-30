# Optional shared asset packs

One pack per folder, e.g. `roman-augustan`, `temperate-europe`. Each pack owns an asset_manifest.json and assets/ tree. Episodes opt in by listing pack IDs. No implicit imports. Staged path: res://shared/<pack>/assets/<file>. Episode-owned paths: res://assets/<file>. Shared packs must be historically appropriate for the episode; reuse is not automatic. Large files may be generated locally in assets/generated/ or stored via an explicitly configured LFS workflow. Do not commit unlicensed content.
