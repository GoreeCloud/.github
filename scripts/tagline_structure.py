#!/usr/bin/env python3
"""Compare an explicitly supplied canonical tagline with a committed Markdown line."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import unicodedata

# Reuse the reviewed adjacent repository-read helper; never import target code.
_spec = importlib.util.spec_from_file_location(
    "_gc_license_structure", Path(__file__).resolve().with_name("license_structure.py")
)
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)

def validate(path, expected):
    if (len(path) > 240 or not re.fullmatch(r"[A-Za-z0-9._/-]+\.md", path)
            or any(part in ("", ".", "..") for part in path.split("/"))):
        raise ValueError("invalid_document_path")
    if (not expected or len(expected) > 512 or expected != expected.strip()
            or any(unicodedata.category(c).startswith("C") or c in "\u2028\u2029"
                   for c in expected)):
        raise ValueError("invalid_expected_tagline")

def read_document(repo, commit, path):
    entries = _shared.git(repo, "ls-tree", "-z", commit, "--", path)
    for record in entries.split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        if name != path.encode("ascii"):
            continue
        mode, kind, oid = meta.decode("ascii").split()
        if mode not in _shared.REGULAR_MODES or kind != "blob":
            return None
        if int(_shared.git(repo, "cat-file", "-s", oid)) > _shared.MAX_TEXT:
            return None
        try:
            return _shared.git(repo, "cat-file", "blob", oid).decode("utf-8")
        except UnicodeDecodeError:
            return None
    return None

def matching_lines(text, expected):
    accepted = {expected, "**" + expected + "**",
                "**Signature tagline:** " + expected}
    count = 0
    fence = None
    comment = False
    for line in text.splitlines():
        if comment or "<!--" in line:
            comment = "<!--" in line.rsplit("-->", 1)[-1] or (
                comment and "-->" not in line)
            continue
        marker = re.match(r"^ {0,3}(\x60{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        if line in accepted:
            count += 1
    return count

def inspect(repo, path, expected):
    validate(path, expected)
    commit = _shared.git(repo, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    text = read_document(repo, commit, path)
    matches = matching_lines(text, expected) if text is not None else 0
    finding = ("document_missing_or_unreadable" if text is None else
               "tagline_missing_or_different" if matches == 0 else
               "ambiguous_repeated_tagline" if matches > 1 else None)
    return {"commit": commit, "finding": finding, "matching_lines": matches,
            "structure_pass": finding is None, "rendered_compliance": "not_assessed",
            "canonical_authority": "caller_supplied_not_authenticated"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("--document", default="README.md")
    parser.add_argument("--expected", required=True,
                        help="Public wording independently verified against the owning record")
    args = parser.parse_args()
    try:
        result = inspect(args.repository, args.document, args.expected)
    except (OSError, ValueError, subprocess.SubprocessError):
        print(json.dumps({"error": "invalid_input_or_repository_read_failed"}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["structure_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
