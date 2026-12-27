# Modified APK installability findings

Date: 2026-12-27

## Scope and patch result

The intended game change remains minimap-only:

- Reveal ordinary floor architecture on main dungeon floors.
- Preserve secret-room concealment.
- Preserve the original tutorial-floor behavior.
- Do not change world visibility, dungeon generation, movement, combat, enemies, or chests.

The patch is applied only to the loose Asset Pack entry `assets/scenes/DungeonFloorView.gdc`.

The fresh-baseline packaging audit is successful:
- Workflow run #49: https://github.com/I-am-Inso/NoNameBelow-Game-Files/actions/runs/52097094919
- Patched GDScript compiled to the game's bytecode version and passed a decompile/round-trip check.
- The replacement Asset Pack ZIP inventory and CRC checks passed.
- Unmodified entry metadata checks passed.
- APK alignment passed.
- Output is intentionally unsigned; it is not an installable APK.
- Output size: 1,628,032,864 bytes.
- Output SHA-256: `1e86ad047085257b3b912b6234e064e616543baeca4f840f23c0509621b60325`.

## Original split APK identity

The manifest audit confirmed that all five original APKs have package ID `com.elsegate.nonamebelow`.

- `base.apk`: base package.
- `split_assetPackInstallTime.apk`: feature split `assetPackInstallTime`, `isFeatureSplit=true`.
- `split_config.arm64_v8a.apk`: ABI config split.
- `split_config.ru.apk`: language config split.
- `split_config.xxhdpi.apk`: density config split.

The base manifest declares `com.pairip.application.Application`, requests `com.android.vending.CHECK_LICENSE`, and includes Google Play distribution/source-stamp metadata.

## Signature and PairIP audit

The focused security audit completed successfully:
- Workflow run #2: https://github.com/I-am-Inso/NoNameBelow-Game-Files/actions/runs/52097955720
- All five original APKs passed `apksigner verify`.
- All five APKs have the same signer-certificate set:
  - V3.2 hybrid classical: `29e28f791eb9918234d8ba0a580edc2552b7109e8dea02bc93d099154ca1c92d`
  - V3.2 hybrid PQC: `8e8879867c167103b4d70f1a9569a26a41344bd8fde428f5b5f18157117ecbb0`
  - V3.0 signer: `dc5848f1db5f4a26ef2b78ee40e09c2fadc47fee18b951ea2c3405a11001d66b`
- All five contain the same Google Source Stamp certificate:
  `3257d599a49d2c961a471ca9843f59d341a405884583fc087df4237b733bbd6d`.
- Base `classes.dex` scan: 52 occurrences of `pairip`, 75 occurrences of `licensecheck`.
- The ARM64 split contains `libc++_shared.so` and `libgodot_android.so`; no library with PairIP in its filename was found. This does not negate the Java-side PairIP markers.

The first security-audit attempt failed only because its parser expected an obsolete `apksigner` output format. The parser was corrected; run #2 passed. No APK signature verification failed.

## PairIP call-flow inspection (2026-12-27)

A focused JADX inspection of the original base APK was added in workflow run:
- Workflow: https://github.com/I-am-Inso/NoNameBelow-Game-Files/actions/runs/52099395347
- All five source APKs were downloaded and SHA-256 verified against the archived originals.
- All five original split APKs passed `apksigner verify` and share the same three-certificate signer set.
- JADX produced the PairIP classes needed for this assessment. It exited with code 1 because six other classes had decompilation errors; this is a partial decompilation, not a clean whole-DEX decompile.

The PairIP code recovered from the original base APK shows:

1. The manifest selects `com.pairip.application.Application` as the Android Application class.
2. `Application.attachBaseContext()` calls `LicenseClient.checkLicense(context)` before normal application initialization.
3. The manifest also registers a PairIP content provider whose `onCreate()` calls the same license-check entry point.
4. `LicenseClient` has the fixed package-name constant `com.elsegate.nonamebelow`.
5. On Android 11+ the local installer check calls `PackageManager.getInstallSourceInfo()`; the recovered code is configured to check the initiating package and accepts `com.android.vending`. A sideloaded install does not meet that local condition.
6. The code then connects to Google's licensing service. The response helper validates an RS256-signed license payload and checks that its package name matches the embedded package name.
7. If neither a full license check nor the local check has succeeded, an error path opens PairIP's license activity and schedules application shutdown.

This is direct evidence of a launch-time Play-install/licensing dependency in this APK, not merely a generic inference from the presence of PairIP strings.

The PairIP classes inspected do not show a direct comparison against the APK signing-certificate SHA-256 values. That does not remove Android Package Manager's normal signing-identity requirement for updating an already installed package, and it does not prove that no other component performs integrity checks.

## Installed-device diagnostics (2026-12-27)

Read-only ADB diagnostics were run against the user's existing Play-installed game. No install, uninstall, file modification, or save-data operation was performed.

- Installed package: `com.elsegate.nonamebelow`.
- Android reports `com.android.vending` as both installer and initiating package.
- The package is installed as five APKs under one Package Manager directory:
  - `base.apk`
  - `split_assetPackInstallTime.apk`
  - `split_config.arm64_v8a.apk`
  - `split_config.ru.apk`
  - `split_config.xxhdpi.apk`
- The installed Asset Pack is a real file at `/data/app/.../split_assetPackInstallTime.apk`, size 1,629,905,044 bytes.
- Its mode is `-rw-r--r--`, owner/group `system:system`; the parent directory is owned by `system:system` and is not writable by the ADB shell user.
- `test -r` confirms the ADB shell can read the installed Asset Pack. This does not grant write access.
- `/data/user/0/com.elsegate.nonamebelow` and `/data/data/com.elsegate.nonamebelow` return Permission denied.
- `su` is unavailable; root was not found.
- `run-as` reports that the game is not debuggable.
- The user's original game and saves remain installed and untouched.

Interpretation:
- The Asset Pack is installed as a Package Manager split, not as a loose file in shared storage.
- The ordinary ADB shell can potentially copy it out for read-only inspection, but cannot replace it in `/data/app`.
- Shizuku uses the Android shell privilege level for this kind of operation; it does not turn a non-root device into a writable `/data/app` environment.
- App-private data cannot be inspected through ordinary ADB shell access on this release build.

## Updated installability decision

- **Do not install the current unsigned modified Asset Pack.** It is only one split and has no valid signature.
- Re-signing all five splits with a new test key would make their signatures mutually consistent, but it would not make them an update to the Play-installed original. Android will reject the different signer for the same package identity.
- Installing a re-signed copy beside the original would require a distinct package identity or a separate test environment. The recovered PairIP code has a fixed original package-name constant and checks the Play initiating installer; therefore a side-loaded clone is not a dependable route and is expected to encounter the licensing flow. This has not been tested on-device.
- Direct replacement of the installed split is not available with the permissions observed on this device.
- No modified APK has been installed on the user's phone. The original app and its saved data remain untouched.

## Next decision

The read-only device checks are complete. Repeating them will not change the result.

The remaining APK-modification routes would require at least one of:
1. A legitimate signing/build path that preserves the original Play signing identity (the user does not possess the Play private signing key).
2. A rooted/test device with a separate, carefully prepared environment; this carries device, integrity, and data-loss risks and is not recommended as the next step.
3. A different authorized distribution/build from the game developer.

A same-device, rootless, side-loaded clone is not a realistic next experiment because the recovered PairIP code explicitly binds the launch checks to the original package identity and Play installation. Do not spend CI time re-signing a clone until a genuinely different launch path is identified.

The productive non-destructive fallback is to keep the official game untouched and implement the intended exploration benefit in the external Android companion/bot: classify the visible minimap, track discovered cells, and navigate toward unexplored regions without changing the game APK. This is a separate implementation path; it does not reproduce the patched full-map display inside the game.

The original source release (ID `499305446`) must remain Draft. Both audit workflows restore it to Draft after downloading the APKs.


## Godot Android runtime and external PCK check (2026-12-27)

A focused CI inspection was run against the actual ARM64 Godot shared library extracted into `I-am-Inso/nnbb`:

- Run: https://github.com/I-am-Inso/nnbb/actions/runs/52100395713
- Artifact: `godot-android-runtime-inspection`
- Library SHA-256: `b4085c7f15575246530474b1fa4291c70e4a8177173d2d6fc597300208cac282`
- Runtime identifies itself as `Godot Engine v4.6.3.stable.official`.
- The library contains the engine's explicit error message that `--main-pack` cannot load a pack from outside the executable because this binary was compiled without path-override support. It names `disable_path_overrides=no` as the build option required to enable that capability.
- The embedded Android command-line asset `assets/_cl_` contains only XR, fullscreen, and background-color settings; no external main-pack path is configured.

This is stronger than relying on Godot's generic defaults: it confirms the restriction in the actual game runtime binary. An external PCK placed in shared storage or an arbitrary app directory cannot be supplied through `--main-pack` to this build. A PCK embedded in APK assets would still require changing an APK/split, which returns to the signing and Package Manager restrictions already established.

Godot supports runtime loading of additional PCK/ZIP packs through `ProjectSettings.load_resource_pack()`, but the project must explicitly implement a loader for this. Such a loader has not yet been confirmed in this game. The Godot documentation describes this as a project-side feature, not an automatic Android facility: https://docs.godotengine.org/en/stable/tutorials/export/exporting_pcks.html.

Version clarification:
- The actual Android engine runtime is Godot 4.6.3.
- The game's PCK/project header also records engine version 4.6.3.
- GDRETools identifies the compiled GDScript bytecode as 4.5.0-stable / GDSC version 101. These are separate version fields; the bytecode selector used by the patcher remains based on the recovered GDScript bytecode, not the engine runtime version.

Updated conclusion: external `--main-pack` loading is not a viable rootless patch route for this installed game. The only remaining pack-loader possibility would be a project-implemented runtime loader, which must be verified before spending time on another APK or PCK build.


## Built-in runtime override check (2026-12-27)

Three additional likely loader/service scripts were recovered from the game with GDRETools in [run 52100588014](https://github.com/I-am-Inso/nnbb/actions/runs/52100588014):

- `AssetResolver.gdc`
- `BootWarmup.gdc`
- `ContentService.gdc`

Findings:
- No `ProjectSettings.load_resource_pack()`, PCK/ZIP loader, or generic script/resource-pack loader was found in these files.
- `AssetResolver` has a deliberately narrow `user://overrides` mechanism for PNG textures only (heroes, enemies, items, tiles, UI, props). It does not resolve GDScript/GDC or scenes through that override path.
- `ContentService` reads its content snapshot from a fixed `res://ci/content_snapshot.json` path. Its `reload_from_disk()` method refuses to run unless `OS.is_debug_build()` is true; the installed game is a release/non-debuggable build.
- `BootWarmup` performs resource preloading, not mod installation.

This check covers these three likely services plus the 15 previously recovered priority scripts, not all 252 GDC files. The supported conclusion is that **no built-in mod/PCK loader has been found**, not that every script in the game has been exhaustively proven free of one.

The texture override feature is not applicable to the minimap code patch: it cannot replace `DungeonFloorView.gdc`. The external PCK route is blocked by the actual Android runtime build, and the installed split cannot be written with the available ADB permissions. No rootless in-place route is currently supported by the evidence.


## Full-project runtime loader scan (2026-12-27)

The final project-side possibility was checked by decompiling every GDScript, not just the previously selected services.

- Workflow: https://github.com/I-am-Inso/nnbb/actions/runs/52100784492
- Artifact: full-gdc-runtime-loader-scan (ID 17972284265)
- Total GDC files: 252.
- Decompilation: 252 successful, 0 failed.
- Search: no ProjectSettings.load_resource_pack() calls and no other PCK/ZIP runtime loader entry point found in the recovered GDScript.

Other relevant code:
- AssetResolver.gd supports only texture PNG overrides under user://overrides/textures/{heroes,enemies,items,tiles,ui,props}; it does not override GDC scripts or scenes.
- ContentService.reload_from_disk() returns false unless OS.is_debug_build() is true.
- RemoteControl.gd contains a local TCP/WebSocket debug interface, but its _ready() immediately exits when OS.is_debug_build() is false. The environment flag is only checked after that early exit, so it cannot enable the service in the release build.

This exhaustively checks all 252 recovered GDScript files. Combined with the actual Android runtime's no-path-overrides build, the PairIP Play licensing check, the different APK signing identity, and the device's read-only ADB access to /data/app, **there is no supported rootless in-place mechanism identified for injecting our modified DungeonFloorView.gdc into the installed game**.

The patch source and successful unsigned Asset Pack validation are preserved. No modified APK has been installed; the Play-installed game and save data remain untouched.
