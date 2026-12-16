#!/usr/bin/env python3
"""Build an Android restore ZIP for Zhongzhou Goose zhuyin_t9 from package/.

The restore package keeps one canonical Rime profile directory in the repository:
  package/external/data/import-1797220923647/
At archive time this script also mirrors its 8 files to:
  external/import-1797220923647/
so the generated ZIP matches the layout expected by the Zhongzhou Goose import.

This script is for the sanitized public package: runtime/personal artifacts
(learned_phrases.tsv, *.userdb*, sync/, canonical profile build/ cache) are
skipped and rejected by a final verification step.

Usage (from repo root or anywhere):
  python tools/package_release.py \
      --output releases/Zhongzhou-Goose_zhuyin-t9_v1.0.5.zip
"""
import argparse
import hashlib
import os
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = os.path.join(REPO, "package")
CANONICAL_PROFILE_REL = "external/data/import-1797220923647"
MIRROR_PROFILE_REL = "external/import-1797220923647"

PACKAGE_TOP_FILES = ["metadata.json", "rime-profiles.json"]
REPO_TOP_FILES = ["README.md", "PROJECT_CONTEXT.md", "NOTES.md"]
DOCS_AT_ROOT = [
    os.path.join("docs", "使用说明.txt"),
    os.path.join("docs", "词库来源与许可说明.txt"),
]
SKIP_NAMES = {"__pycache__"}
SKIP_FILE_NAMES = {"learned_phrases.tsv"}
SKIP_SUFFIXES = (".pyc", ".pyo", ".userdb", ".userdb.tmp", ".userdb.txt", ".table.bin", ".prism.bin", ".reverse.bin")
CANONICAL_BUILD_REL = CANONICAL_PROFILE_REL + "/build"


def skip_dir(dirpath: str, name: str) -> bool:
    if name in SKIP_NAMES or name == "sync" or name.endswith(".userdb") or ".userdb." in name:
        return True
    rel = os.path.relpath(os.path.join(dirpath, name), PACKAGE).replace(os.sep, "/")
    return rel == CANONICAL_BUILD_REL


def skip_file(name: str) -> bool:
    return name in SKIP_FILE_NAMES or ".userdb." in name or name.endswith(SKIP_SUFFIXES)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def add_file(z, arcname: str, data: bytes):
    arcname = arcname.replace(os.sep, "/")
    z.writestr(arcname, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, help="output ZIP path (relative to repo root unless absolute)")
    ap.add_argument("--report", action="append", default=[], help="report file(s) to include at ZIP root")
    args = ap.parse_args()

    out = args.output if os.path.isabs(args.output) else os.path.join(REPO, args.output)
    os.makedirs(os.path.dirname(out), exist_ok=True)

    canonical = os.path.join(PACKAGE, CANONICAL_PROFILE_REL)
    if not os.path.isdir(canonical):
        sys.exit(f"missing canonical profile: {canonical}")

    entries = {}  # arcname -> bytes

    # 1. package/ payload
    for dirpath, dirnames, filenames in os.walk(PACKAGE):
        dirnames[:] = sorted(d for d in dirnames if not skip_dir(dirpath, d))
        for fn in sorted(filenames):
            if skip_file(fn):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, PACKAGE).replace(os.sep, "/")
            if rel.startswith(MIRROR_PROFILE_REL + "/") or rel == MIRROR_PROFILE_REL:
                continue  # generated below from canonical
            with open(full, "rb") as f:
                entries[rel] = f.read()

    # 2. duplicate profile copy expected by the restore package
    canonical_files = {}
    for dirpath, dirnames, filenames in os.walk(canonical):
        dirnames[:] = sorted(d for d in dirnames if not skip_dir(dirpath, d))
        for fn in sorted(filenames):
            if skip_file(fn):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, canonical).replace(os.sep, "/")
            with open(full, "rb") as f:
                canonical_files[rel] = f.read()
    for rel, data in canonical_files.items():
        entries[f"{MIRROR_PROFILE_REL}/{rel}"] = data

    # 3. root docs / licenses / selected docs
    for rel in REPO_TOP_FILES + DOCS_AT_ROOT + args.report:
        full = rel if os.path.isabs(rel) else os.path.join(REPO, rel)
        if not os.path.isfile(full):
            sys.exit(f"missing file for ZIP: {full}")
        in_docs = (not os.path.isabs(rel)) and (rel.startswith("docs" + os.sep) or rel in DOCS_AT_ROOT)
        arcname = os.path.basename(rel) if (rel in args.report or in_docs) else rel.replace(os.sep, "/")
        with open(full, "rb") as f:
            entries[arcname] = f.read()
    for fn in PACKAGE_TOP_FILES:
        full = os.path.join(PACKAGE, fn)
        if not os.path.isfile(full):
            sys.exit(f"missing package file for ZIP: {full}")
        with open(full, "rb") as f:
            entries[fn] = f.read()
    lic_dir = os.path.join(REPO, "licenses")
    if os.path.isdir(lic_dir):
        for fn in sorted(os.listdir(lic_dir)):
            p = os.path.join(lic_dir, fn)
            if os.path.isfile(p):
                with open(p, "rb") as f:
                    entries[f"licenses/{fn}"] = f.read()

    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arcname in sorted(entries):
            add_file(z, arcname, entries[arcname])

    # 4. verify mirror copy inside ZIP
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        for rel, data in canonical_files.items():
            mirrored = f"{MIRROR_PROFILE_REL}/{rel}"
            if mirrored not in names or sha(z.read(mirrored)) != sha(data):
                sys.exit(f"mirror verification failed: {mirrored}")
        required = [
            "metadata.json",
            "rime-profiles.json",
            f"{CANONICAL_PROFILE_REL}/zhuyin_t9.schema.yaml",
            f"{CANONICAL_PROFILE_REL}/zhuyin_t9.dict.yaml",
            f"{CANONICAL_PROFILE_REL}/lua/zhuyin_t9/tone_cycle.lua",
            f"{CANONICAL_PROFILE_REL}/lua/zhuyin_t9/comment.lua",
            f"{CANONICAL_PROFILE_REL}/lua/zhuyin_t9/annotations.tsv",
            f"{MIRROR_PROFILE_REL}/zhuyin_t9.dict.yaml",
            "external/config/TextKeyboardLayout.ㄅ ㄆ ㄇ ㄈ.json",
        ]
        missing = [r for r in required if r not in names]
        if missing:
            sys.exit("missing in ZIP: " + ", ".join(missing))
        bad = [n for n in names if
               "learned_phrases.tsv" in n or ".userdb" in n or "/sync/" in n or
               n.startswith(CANONICAL_BUILD_REL + "/")]
        if bad:
            sys.exit("personal/runtime artifacts must not be packaged: " + ", ".join(bad[:5]))
        print(f"ZIP: {out}")
        print(f"size: {os.path.getsize(out)} bytes, entries: {len(names)}")
        print(f"mirror verified: {len(canonical_files)} files")
        print("reports:", ", ".join(os.path.basename(r) for r in args.report) or "(none)")


if __name__ == "__main__":
    main()
