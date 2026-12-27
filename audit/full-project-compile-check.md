# Full project compile check

After the minimap-only source patch and isolated Godot 4.5 syntax probe, the audit workflow now attempts GDRETools full project recovery from the original split asset-pack APK. It compares a baseline Godot editor parse against a parse after replacing only the recovered DungeonFloorView source with the patched copy. The recovered project is temporary and is not included in the artifact; only logs and the patched source are retained.
