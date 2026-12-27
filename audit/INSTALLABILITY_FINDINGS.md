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

## Installability decision

Do not sign the patched Asset Pack with a newly generated key and present it as a working installation.

Android will not accept a differently signed APK set as an update to the Play-installed app with the same package ID. Changing the package ID to install a side-by-side clone is also not a reliable solution: the original base manifest and DEX carry Play/PairIP licensing protection, and a renamed or re-signed copy is likely to fail the launch-time licensing/integrity path.

This assessment is based on the target APK's own manifest, DEX markers, Google signing certificates, and Google Source Stamp. It is not a claim that the modified build has been tested on-device; no modified APK has been installed.

## Safe next step

The viable next path is to obtain a developer-provided test/debug build that is explicitly prepared for sideloading and does not receive the Play PairIP wrapper, or for the developer to integrate the minimap change into a test/release build themselves.

Once such a build is available, package and sign its complete split set with the developer-approved test identity, validate it, and install it alongside the original. Do not uninstall or overwrite the user's Play installation, and do not attempt to remove or bypass PairIP in the Play-signed APK.

The original source release (ID `499305446`) was restored to Draft after both audits. Its five original APK assets were not changed.
