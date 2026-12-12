#!/usr/bin/env python3
"""Read-only protected-main native Compose dependency gate (GitHub CLI)."""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys

OWNER = 'GoreeCloud'
UPSTREAM = 'gc-ui'
MODULE = 'android/material3-expressive/gc-ui-compose/'
TARGETS = {
    'launcher': ('launcher', 'vendor/gc-ui/gc-ui-compose/', 'vendor/gc-ui/source.json', 'vendor/gc-ui/LICENSE', 'vendor/gc-ui/gc.tokens.json'),
    'apk-installer': ('android-defaults', 'apk-installer/gc-ui-compose/', 'apk-installer/gc-ui-compose/UPSTREAM.md', 'apk-installer/gc-ui-compose/LICENSE', None),
    'dialer': ('android-defaults', 'dialer/gc-ui-compose/', 'dialer/gc-ui-compose/UPSTREAM.md', 'dialer/gc-ui-compose/LICENSE', None),
}
SHA = re.compile(r'[0-9a-f]{40}\Z')
REGULAR = {'100644', '100755'}


def checked_sha(s):
    if not isinstance(s, str) or not SHA.fullmatch(s):
        raise ValueError('Invalid immutable Git SHA')
    return s


def unique_json(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError('Duplicate JSON key')
        result[k] = v
    return result


def api(path):
    response = subprocess.run(['gh', 'api', '--hostname', 'github.com', '--method', 'GET', path],
                              check=True, capture_output=True, timeout=30)
    return json.loads(response.stdout, object_pairs_hook=unique_json)


def upstream(fetch):
    obj = fetch(f'repos/{OWNER}/{UPSTREAM}/branches/main')
    if obj['name'] != 'main' or obj['protected'] is not True:
        raise ValueError('Protected main not established')
    return checked_sha(obj['commit']['sha'])


def tree(fetch, repo, sha):
    obj = fetch(f'repos/{OWNER}/{repo}/git/trees/{checked_sha(sha)}?recursive=1')
    if obj.get('truncated') is not False:
        raise ValueError('Incomplete Git tree')
    result = {}
    for item in obj['tree']:
        path = item['path']
        if not isinstance(path, str) or not path or path.startswith('/') or any(p in ('', '.', '..') for p in path.split('/')) or path in result:
            raise ValueError('Invalid or duplicate Git tree path')
        result[path] = (checked_sha(item['sha']), item['mode'], item['type'])
    return result


def regular(entry):
    return entry is not None and entry[1] in REGULAR and entry[2] == 'blob'


def matches(a, b):
    return regular(a) and regular(b) and a == b


def blob(fetch, repo, entry):
    if not regular(entry):
        raise ValueError('Provenance is not a regular Git blob')
    obj = fetch(f'repos/{OWNER}/{repo}/git/blobs/{entry[0]}')
    if obj['encoding'] != 'base64' or not isinstance(obj['size'], int) or not 0 <= obj['size'] <= 65536:
        raise ValueError('Unsupported provenance blob')
    encoded = obj['content']
    if not isinstance(encoded, str) or len(encoded) > 100000:
        raise ValueError('Oversized provenance encoding')
    data = base64.b64decode(''.join(encoded.split()), validate=True)
    if len(data) != obj['size'] or hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() != entry[0]:
        raise ValueError('Provenance blob digest mismatch')
    return data.decode('utf-8')


def pin_from(text, path):
    if path.endswith('.json'):
        obj = json.loads(text, object_pairs_hook=unique_json)
        if obj.get('repository') != f'{OWNER}/{UPSTREAM}':
            raise ValueError('Unexpected upstream repository')
        return checked_sha(obj['commit'])
    if not re.search(r'(?m)^Source: https://github\.com/GoreeCloud/gc-ui[ \t]*$', text):
        raise ValueError('Unexpected upstream repository')
    pins = re.findall(r'(?m)^Pinned upstream commit: `([0-9a-f]{40})`[ \t]*$', text)
    # Reject additional malformed or conflicting pin declarations, even if one is valid.
    if len(pins) != 1 or len(re.findall(r'(?m)^Pinned upstream commit:', text)) != 1:
        raise ValueError('Missing or ambiguous upstream pin')
    return checked_sha(pins[0])


def audit(target, ref, fetch=api):
    repo, prefix, prov, lic, token = TARGETS[target]
    ref = checked_sha(ref)
    start = upstream(fetch)
    source = tree(fetch, UPSTREAM, start)
    dest = tree(fetch, repo, ref)
    expected = {p[len(MODULE):]: entry for p, entry in source.items() if p.startswith(MODULE) and entry[2] != 'tree'}
    if not expected or not all(regular(e) for e in expected.values()):
        raise ValueError('Unsupported or empty upstream module')
    actual = {p[len(prefix):]: entry for p, entry in dest.items() if p.startswith(prefix) and entry[2] != 'tree'}
    # Permit only the actual consumer-side metadata files outside the upstream module.
    allowed = {p[len(prefix):] for p in (prov, lic) if p.startswith(prefix)}
    extras = sorted(set(actual) - set(expected) - allowed)
    missing = sorted(set(expected) - set(actual))
    different = sorted(p for p in set(expected) & set(actual) if not matches(expected[p], actual[p]))
    pin = pin_from(blob(fetch, repo, dest[prov]), prov) if prov in dest else None
    license_match = matches(source.get('LICENSE'), dest.get(lic))
    token_match = matches(source.get('tokens/gc.tokens.json'), dest.get(token)) if token else None
    stable = upstream(fetch) == start
    passed = not (missing or different or extras) and pin == start and license_match and token_match is not False and stable
    return dict(target=target, consumer_repository=f'{OWNER}/{repo}', consumer_commit=ref,
                upstream_commit=start, declared_pin=pin, pin_current=pin == start,
                expected=len(expected), matched=len(expected)-len(missing)-len(different),
                missing=missing, different=different, unexpected=extras,
                license_match=license_match, tokens_match=token_match, upstream_stable=stable,
                source_gate_passed=passed, scope='Current Compose module snapshot and explicit metadata only; not build, CI, release, or ecosystem certification.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=TARGETS)
    parser.add_argument('consumer_commit', help='Full immutable consumer commit SHA')
    args = parser.parse_args()
    try:
        report = audit(args.target, args.consumer_commit)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({'source_gate_passed': False, 'error_type': type(exc).__name__}), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report['source_gate_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
