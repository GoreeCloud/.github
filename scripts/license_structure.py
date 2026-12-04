#!/usr/bin/env python3
"""Check committed root license structure without claiming legal compliance."""
import argparse
import json
import re
import subprocess

MAX_TEXT = 128 * 1024
LICENSE_NAMES = ("LICENSE", "LICENSE.md")
REGULAR_MODES = {"100644", "100755"}


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", repo, *args], stderr=subprocess.DEVNULL, timeout=15
    )


def inspect(repo):
    commit = git(repo, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    entries = {}
    for record in git(repo, "ls-tree", "-z", commit).split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        entries[name] = (mode, kind, oid)

    def read(name):
        entry = entries.get(name.encode())
        if not entry or entry[0] not in REGULAR_MODES or entry[1] != "blob":
            return None
        oid = entry[2]
        if int(git(repo, "cat-file", "-s", oid)) > MAX_TEXT:
            return None
        try:
            return git(repo, "cat-file", "blob", oid).decode("utf-8")
        except UnicodeDecodeError:
            return None

    findings = []
    present = [name for name in LICENSE_NAMES if name.encode() in entries]
    if len(present) != 1:
        findings.append("missing_root_license" if not present else "ambiguous_root_license")
    else:
        name = present[0]
        license_text = read(name)
        if not license_text or not license_text.strip():
            findings.append("unreadable_or_empty_license")
        readme = read("README.md")
        if not readme or not re.search(
            r"\]\(\s*(?:\./)?" + re.escape(name) + r"\s*\)", readme
        ):
            findings.append("missing_explicit_readme_license_link")
    return {
        "commit": commit,
        "root_license_files": present,
        "findings": findings,
        "structure_pass": not findings,
        "legal_compliance": "not_assessed",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="Explicit local Git repository; committed HEAD only")
    args = parser.parse_args()
    try:
        result = inspect(args.repository)
    except (OSError, ValueError, subprocess.SubprocessError):
        print(json.dumps({"error": "repository_read_failed", "legal_compliance": "not_assessed"}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["structure_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
