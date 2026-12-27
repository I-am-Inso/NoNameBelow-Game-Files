#!/usr/bin/env python3
"""Decode and compare Android package/split identity metadata in an APK set."""
from __future__ import annotations
import pathlib, sys
from lxml import etree
from androguard.core.apk import APK

EXPECTED = ["base.apk", "split_assetPackInstallTime.apk",
            "split_config.arm64_v8a.apk", "split_config.ru.apk",
            "split_config.xxhdpi.apk"]

def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]

def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: inspect_apk_identity.py APK_DIR OUTPUT_DIR")
    root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    report = []
    packages, certs = set(), set()
    for filename in EXPECTED:
        path = root / filename
        if not path.is_file():
            raise SystemExit(f"MISSING_APK={filename}")
        apk = APK(str(path), skip_analysis=True)
        manifest = apk.get_android_manifest_xml()
        if manifest is None:
            raise SystemExit(f"MANIFEST_DECODE_FAILED={filename}")
        package = apk.get_package()
        packages.add(package)
        try:
            cert = apk.get_certificate()
            cert_id = cert.sha256 if cert else "NO_CERTIFICATE"
        except Exception as exc:
            cert_id = f"CERT_READ_ERROR:{type(exc).__name__}:{exc}"
        certs.add(cert_id)
        attrs = {local_name(k): v for k, v in manifest.attrib.items()}
        lines = [
            f"FILE={filename}",
            f"PACKAGE={package}",
            f"VERSION_NAME={apk.get_androidversion_name()}",
            f"VERSION_CODE={apk.get_androidversion_code()}",
            f"SPLIT={attrs.get('split', '<base-or-unspecified>')}",
            f"CONFIG_FOR_SPLIT={attrs.get('configForSplit', '<none>')}",
            f"IS_FEATURE_SPLIT={attrs.get('isFeatureSplit', '<none>')}",
            f"CERT_SHA256={cert_id}",
            "USES_SPLIT=" + ",".join(
                (e.get("{http://schemas.android.com/apk/res/android}name") or "")
                for e in manifest.findall("uses-split")
            ),
        ]
        md = manifest.find("application")
        if md is not None:
            metadata = []
            for e in md.findall("meta-data"):
                name = e.get("{http://schemas.android.com/apk/res/android}name")
                value = e.get("{http://schemas.android.com/apk/res/android}value")
                resource = e.get("{http://schemas.android.com/apk/res/android}resource")
                if name:
                    metadata.append(f"{name}={value or resource or '<resource-or-empty>'}")
            lines.append("APPLICATION_META_DATA=" + "; ".join(metadata))
        xml_path = out / (filename + ".decoded.xml")
        xml_path.write_bytes(etree.tostring(manifest, pretty_print=True, encoding="utf-8"))
        report.extend(lines + [f"DECODED_MANIFEST={xml_path.name}", ""])
    report += [
        "PACKAGE_NAMES_UNIQUE=" + str(len(packages) == 1),
        "PACKAGE_NAMES=" + ", ".join(sorted(packages)),
        "CERTIFICATES_UNIQUE=" + str(len(certs) == 1),
        "CERTIFICATE_SHA256_VALUES=" + ", ".join(sorted(certs)),
        "CLONE_PACKAGE_FEASIBILITY=REQUIRES_REVIEW_OF_DECODED_MANIFESTS_AND_RUNTIME_REFERENCES",
    ]
    text = "\n".join(report) + "\n"
    (out / "identity-report.txt").write_text(text, encoding="utf-8")
    print(text)
    if len(packages) != 1:
        raise SystemExit("SPLIT_PACKAGE_NAME_MISMATCH")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
