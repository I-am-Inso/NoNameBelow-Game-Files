#!/usr/bin/env python3
"""Replace only DungeonFloorView.gdc in an APK ZIP and verify all payload entries."""
from __future__ import annotations
import argparse
import copy
import hashlib
import pathlib
import sys
import zipfile

TARGET = "assets/scenes/DungeonFloorView.gdc"
CHUNK = 4 * 1024 * 1024
SUPPORTED = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA}

def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()

def is_v1_signature(name: str) -> bool:
    upper = name.upper()
    if not upper.startswith("META-INF/"):
        return False
    leaf = upper.rsplit("/", 1)[-1]
    return leaf == "MANIFEST.MF" or leaf.endswith((".SF", ".RSA", ".DSA", ".EC"))

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("original_apk", type=pathlib.Path)
    ap.add_argument("patched_gdc", type=pathlib.Path)
    ap.add_argument("output_apk", type=pathlib.Path)
    args = ap.parse_args()
    src, gdc, dst = args.original_apk, args.patched_gdc, args.output_apk
    if not src.is_file() or not gdc.is_file():
        raise SystemExit("ERROR: original APK or compiled GDC is missing")
    if dst.resolve() in (src.resolve(), gdc.resolve()):
        raise SystemExit("ERROR: output must be a separate file")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()

    with zipfile.ZipFile(src, "r") as zin:
        infos = zin.infolist()
        targets = [i for i in infos if i.filename == TARGET]
        if len(targets) != 1:
            raise SystemExit(f"ERROR: expected exactly one {TARGET}, found {len(targets)}")
        unsupported = sorted({i.compress_type for i in infos if i.compress_type not in SUPPORTED})
        if unsupported:
            raise SystemExit(f"ERROR: unsupported ZIP compression methods: {unsupported}")
        original_target = targets[0]
        replacement = gdc.read_bytes()
        kept = [i for i in infos if not is_v1_signature(i.filename)]
        with zipfile.ZipFile(tmp, "w", allowZip64=True) as zout:
            zout.comment = zin.comment
            for info in kept:
                if info.filename == TARGET:
                    ni = copy.copy(info)
                    ni.file_size = len(replacement)
                    zout.writestr(ni, replacement)
                    continue
                ni = copy.copy(info)
                with zin.open(info, "r") as reader, zout.open(ni, "w", force_zip64=True) as writer:
                    while True:
                        block = reader.read(CHUNK)
                        if not block:
                            break
                        writer.write(block)

    # Re-open and verify every retained entry's CRC/size, exact inventory, and replacement bytes.
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(tmp, "r") as zout:
        expected = [i for i in zin.infolist() if not is_v1_signature(i.filename)]
        actual = zout.infolist()
        if [i.filename for i in actual] != [i.filename for i in expected]:
            raise SystemExit("ERROR: ZIP entry inventory/order changed unexpectedly")
        bad = zout.testzip()
        if bad:
            raise SystemExit(f"ERROR: CRC verification failed for {bad}")
        for old, new in zip(expected, actual):
            if old.filename == TARGET:
                if zout.read(new) != replacement:
                    raise SystemExit("ERROR: replacement GDC content mismatch")
            elif old.file_size != new.file_size or old.CRC != new.CRC:
                raise SystemExit(f"ERROR: untouched entry changed: {old.filename}")
        if len([i for i in actual if i.filename == TARGET]) != 1:
            raise SystemExit("ERROR: patched GDC entry missing or duplicated")
        print(f"ORIGINAL_ENTRIES={len(infos)}")
        print(f"OUTPUT_ENTRIES={len(actual)}")
        print(f"REMOVED_V1_SIGNATURE_ENTRIES={len(infos)-len(actual)-0}")
        print(f"ORIGINAL_GDC_SIZE={original_target.file_size}")
        print(f"PATCHED_GDC_SIZE={len(replacement)}")
        print("ZIP_CRC_AND_ENTRY_VERIFICATION=PASS")
    tmp.replace(dst)
    print(f"OUTPUT={dst}")
    print(f"OUTPUT_SIZE={dst.stat().st_size}")
    print(f"OUTPUT_SHA256={sha256_file(dst)}")
    print("APK_SIGNATURE=INVALIDATED_AND_V1_SIGNATURE_FILES_REMOVED")
    print("APK_ALIGNMENT=DEFERRED_TO_ZIPALIGN_STEP")
    print("APK_INSTALLATION=NOT_READY_REQUIRES_RESIGNING")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
