# Experimental production-version capture

Build with a pinned godot-cpp revision and the extension API dumped by the verified 4.7.2 binary itself. Linux and Windows use the same isolated pixel comparator in Forward+. Hosted Windows may not have usable Vulkan hardware; failure is a blocker, not permission to bypass comparison. Production still uses PNG. 4K RTX 3060 equivalence, local throughput and warmup/encoding integration remain required.

Linux Forward+ and Windows Compatibility exact comparison passed. Windows hosted Forward+ control lacks VK_KHR_surface. Optional raw_capture_after_preview.py verifies the finished preview seal and exact DLL hash, uses the shared GPU lock, renders 12 native 4K frames in both formats and verifies actual RTX 3060/4.7.2/Forward+ log evidence. Requires a Windows CI DLL staged separately and a Windows-visible scratch location. Synthetic 2D fixture only, not a production woodland test; PNG remains mandatory.

## Commissioned Windows delivery

Exact successful Windows Compatibility artifact: https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46708448239/artifacts/15520306672 . Extract separately; the local after-preview runner compares delivery.json against windows-delivery-commission.json and validates the DLL, engine and GL receipt hashes. This particular binary is not approved for Forward+ or production. Hosted Windows Forward+ fails the PNG control with VK_KHR_surface unavailable. Do not replace PNG capture or use a newer artifact silently.

The hosted Windows job now distinguishes an unavailable Vulkan PNG control from an extension failure. A blocked control produces an explicit blocked-hosted-vulkan receipt, never a pixel-equivalence or production approval. Every other failure remains fatal. Exact commissioned artifact ZIP independently downloaded and checked against GitHub artifact digest 482e8b56b089a0bbf33509b4f9c5e73f6aff552886c66dff6e93a3fd6379ea45; DLL and GL receipt match pinned SHA-256. No new binary substituted.
