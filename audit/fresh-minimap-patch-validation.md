# Fresh-source minimap patch validation

The APK audit workflow now checks out the public `I-am-Inso/nnbb` branch `experiment/minimap-open-on-entry`, runs the patcher's unit tests, and applies the patch to the freshly decompiled `DungeonFloorView.gd` from the original APK set.

This step creates a separate patched GDScript source artifact only. It does not compile GDScript, modify the original APKs, update the sparse PCK, rebuild an APK, or install anything on a device.
