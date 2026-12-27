# Fresh-source patch validation retry

This audit run uses the corrected workflow, which no longer assumes the minimap shader exists as a loose file in the install-time asset pack. The source patcher remains a separate GDScript artifact; this workflow does not build an APK.
