# Experimental production-version capture

Build with a pinned godot-cpp revision and the extension API dumped by the verified 4.7.2 binary itself. Linux and Windows use the same isolated pixel comparator in Forward+. Hosted Windows may not have usable Vulkan hardware; failure is a blocker, not permission to bypass comparison. Production still uses PNG. 4K RTX 3060 equivalence, local throughput and warmup/encoding integration remain required.

Linux Forward+ and Windows Compatibility exact comparison passed. Windows hosted Forward+ control lacks VK_KHR_surface. Optional raw_capture_after_preview.py verifies the finished preview seal and exact DLL hash, uses the shared GPU lock, renders 12 native 4K frames in both formats and verifies actual RTX 3060/4.7.2/Forward+ log evidence. Requires a Windows CI DLL staged separately and a Windows-visible scratch location. Synthetic 2D fixture only, not a production woodland test; PNG remains mandatory.

## Commissioned Windows delivery

Exact successful Windows Compatibility artifact: https://github.com/ProhibitedTV/Historic-Battles/actions/runs/46708448239/artifacts/15520306672 . Extract separately; the local after-preview runner compares delivery.json against windows-delivery-commission.json and validates the DLL, engine and GL receipt hashes. This particular binary is not approved for Forward+ or production. Hosted Windows Forward+ fails the PNG control with VK_KHR_surface unavailable. Do not replace PNG capture or use a newer artifact silently.
