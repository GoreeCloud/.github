# GoreeCloud GitHub Shared Workflows

**Status: first-party repository-maintenance tooling; not a deployed GoreeCloud application.**

This repository holds shared GitHub Actions workflows, bounded editorial-advisory scripts and internal development governance for the public GoreeCloud repositories. The authoritative project policies remain in the founder's authoritative OpenCloud GoreeCloud directory; repository content is subordinate to those instructions.

## Included tooling

- [Shared SlopMonster advisory](docs/slopmonster-advisory.md) is a non-blocking writing-pattern review and **not** a security scan or proof of AI authorship. Its reusable workflow fetches the external SlopMonster scorer separately at a reviewed commit; upstream scorer source is **not** vendored in this repository.
- [GoreeCloud advisory adapter](scripts/slopmonster_advisory.py) is original bounded Python tooling for the shared review, with [synthetic tests](tests/test_slopmonster_advisory.py).
- [Autonomous repository development guidance](docs/autonomous-repository-development.md) describes proposed workflows but does not grant elevated permissions or bypass branch protections.

The scanner evaluates tracked prose in a read-only manner. Its results may be unavailable or incomplete; a green non-blocking job is **not** evidence that the scanner actually ran or that findings were cleared.

## Development quality pilot

The [reusable static-quality workflow](.github/workflows/development-quality.yml) is an opt-in, public-repository-only pilot, not a replacement for existing protected release gates. It stages bounded tracked files, checks workflow, Dockerfile and shell syntax/quality, verifies a synthetic positive secret control before secret scanning, and validates SBOM generation. Tool release bytes are checksum-pinned; external analyzer signatures have not been independently attested. Explicit scanner configuration excludes repository-level configuration overrides, but inline lint suppressions and analyzer-specific default exclusions still require review. No raw scanner findings or SBOM contents are published. A check with no applicable files is not a coverage pass. The workflow does not run project source, perform production vulnerability admission, sign releases, or deploy workloads. Pin caller references to reviewed immutable commits and inspect actual CI steps before adoption.

## Local development qualification

The first-party [gc-dev-check](scripts/gc-dev-check) and [gc-dev-qualify](scripts/gc-dev-qualify) commands preserve the reviewed local implementation. The repository files are Python source, not an automatic installer. Review an immutable revision, verify its expected SHA-256 and install into an authorized user-local executable directory only after checking the existing installation and preserving rollback. No elevated permissions are needed.

- `gc-dev-check --json`: 19 synthetic scanner, lint and tool checks; nonzero on failure.
- `gc-dev-qualify --db-status`: read-only local Trivy database freshness check; nonzero for stale, missing or invalid metadata. No subprocess, download or phone interaction.
- `gc-dev-qualify`: extended synthetic qualification with a freshness gate, network-isolated vulnerability scanning, and disposable signing/tamper rejection. Requires installed tools and supported user/network namespaces.
- `gc-dev-qualify --android`: explicit USB virtual-display preview; requires a single authorized device and local graphical session. No recording, audio, clipboard synchronization or input control. Never run this automatically in hosted CI.

These commands are development aids, not production release or security certifications. The freshness check does not authenticate database contents. The disposable offline signing fixture intentionally excludes public transparency-log verification; production policy must not inherit that exclusion. No production credentials or source files are required. The [regression tests](tests/test_development_qualification.py) mock tool execution and use temporary synthetic metadata, without accessing real caches, keys or devices.

## Local verification

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 -m py_compile scripts/slopmonster_advisory.py
```

## License and provenance

The first-party GoreeCloud-authored repository source and documentation are licensed under the [MIT License](LICENSE), copyright (c) 2026 GoreeCloud. External SlopMonster source remains owned and separately licensed by its original authors and is downloaded only through the reviewed CI checkout. Other providers' GitHub Actions retain their own licenses and terms.
