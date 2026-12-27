#!/usr/bin/env python3
"""Replace one APK ZIP entry in-place while preserving every other compressed entry."""
from __future__ import annotations
import argparse
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

TARGET = "assets/scenes/DungeonFloorView.gdc"
CHUNK = 4 * 1024 * 1024

def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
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
    if shutil.which("zip") is None:
        raise SystemExit("ERROR: Info-ZIP 'zip' command is required")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    replacement = gdc.read_bytes()

    with zipfile.ZipFile(src, "r") as zin:
        infos = zin.infolist()
        names = [i.filename for i in infos]
        if names.count(TARGET) != 1:
            raise SystemExit(f"ERROR: expected exactly one {TARGET}, found {names.count(TARGET)}")
        if len(names) != len(set(names)):
            raise SystemExit("ERROR: source APK contains duplicate ZIP entry names")
        original_target = next(i for i in infos if i.filename == TARGET)
        signatures = [i.filename for i in infos if is_v1_signature(i.filename)]
        expected_names = [n for n in names if n not in signatures]

    shutil.copyfile(src, tmp)
    if signatures:
        subprocess.run(["zip", "-q", "-d", str(tmp), *signatures], check=True)

    with tempfile.TemporaryDirectory(prefix="nnb-apk-replace-") as work:
        staged = pathlib.Path(work) / TARGET
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_bytes(replacement)
        subprocess.run(["zip", "-q", "-0", str(tmp), TARGET], cwd=work, check=True)

    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(tmp, "r") as zout:
        actual = zout.infolist()
        actual_names = [i.filename for i in actual]
        if len(actual_names) != len(set(actual_names)):
            raise SystemExit("ERROR: output APK contains duplicate ZIP entry names")
        if set(actual_names) != set(expected_names):
            missing = sorted(set(expected_names) - set(actual_names))
            extra = sorted(set(actual_names) - set(expected_names))
            raise SystemExit(f"ERROR: ZIP inventory changed; missing={missing[:5]} extra={extra[:5]}")
        if len([i for i in actual if i.filename == TARGET]) != 1:
            raise SystemExit("ERROR: patched GDC entry missing or duplicated")
        out_by_name = {i.filename: i for i in actual}
        for old in zin.infolist():
            if old.filename in signatures or old.filename == TARGET:
                continue
            new = out_by_name[old.filename]
            if (old.file_size, old.CRC, old.compress_type) != (new.file_size, new.CRC, new.compress_type):
                raise SystemExit(f"ERROR: untouched entry metadata changed: {old.filename}")
        if zout.read(TARGET) != replacement:
            raise SystemExit("ERROR: replacement GDC content mismatch")
        bad = zout.testzip()
        if bad:
            raise SystemExit(f"ERROR: ZIP CRC verification failed for {bad}")
        print(f"ORIGINAL_ENTRIES={len(infos)}")
        print(f"OUTPUT_ENTRIES={len(actual)}")
        print(f"REMOVED_V1_SIGNATURE_ENTRIES={len(signatures)}")
        print(f"ORIGINAL_GDC_SIZE={original_target.file_size}")
        print(f"PATCHED_GDC_SIZE={len(replacement)}")
        print("UNTOUCHED_ENTRY_METADATA=PASS")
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
    except (OSError, zipfile.BadZipFile, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
