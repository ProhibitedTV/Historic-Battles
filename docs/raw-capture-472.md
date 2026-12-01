# Experimental production-version capture

Build with a pinned godot-cpp revision and the extension API dumped by the verified 4.7.2 binary itself. Linux and Windows use the same isolated pixel comparator in Forward+. Hosted Windows may not have usable Vulkan hardware; failure is a blocker, not permission to bypass comparison. Production still uses PNG. 4K RTX 3060 equivalence, local throughput and warmup/encoding integration remain required.
