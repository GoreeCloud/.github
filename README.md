# GoreeCloud GitHub Shared Workflows

**Status: first-party repository-maintenance tooling; not a deployed GoreeCloud application.**

This repository holds shared GitHub Actions workflows, bounded editorial-advisory scripts and internal development governance for the public GoreeCloud repositories. The authoritative project policies remain in the founder's authoritative OpenCloud GoreeCloud directory; repository content is subordinate to those instructions.

## Included tooling

- [Shared SlopMonster advisory](docs/slopmonster-advisory.md) is a non-blocking writing-pattern review and **not** a security scan or proof of AI authorship. Its reusable workflow fetches the external SlopMonster scorer separately at a reviewed commit; upstream scorer source is **not** vendored in this repository.
- [GoreeCloud advisory adapter](scripts/slopmonster_advisory.py) is original bounded Python tooling for the shared review, with [synthetic tests](tests/test_slopmonster_advisory.py).
- [Shared engineering agent instructions](AGENTS.md) define repository-scoped first-party selection, capability-gap remediation and verification rules.
- [Autonomous repository development guidance](docs/autonomous-repository-development.md) includes the reusable capability-gap checklist and six MIPS responsibilities. Neither document grants elevated permissions or bypasses branch protections.

The scanner evaluates tracked prose in a read-only manner. Its results may be unavailable or incomplete; a green non-blocking job is **not** evidence that the scanner actually ran or that findings were cleared.

## Development quality pilot

Optional Go-module source vulnerability assessment: callers may set go_source_vulnerability_assessment: true on the pinned reusable workflow. It refreshes a separate Trivy DB from the upstream GHCR repository, refuses stale/invalid metadata, and runs a source-only scan with explicit configuration and offline dependency lookup. Every tracked Go module must have a nonempty package inventory; missing/invalid coverage or any reported vulnerability blocks this check. No raw findings or database contents are logged. This remains public-repository-only and does not verify binaries, images, runtime, source-code security, other language ecosystems, provenance attestation, or Stable/Anchor eligibility. A non-requested scan is explicitly not evidence. Existing callers remain unchanged until they explicitly opt in.

The [reusable static-quality workflow](.github/workflows/development-quality.yml) is an opt-in, public-repository-only pilot, not a replacement for existing protected release gates. It stages bounded tracked files, checks workflow, Dockerfile and shell syntax/quality, verifies a synthetic positive secret control before secret scanning, and validates SBOM generation. Tool release bytes are checksum-pinned; external analyzer signatures have not been independently attested. Explicit scanner configuration excludes repository-level configuration overrides, but inline lint suppressions and analyzer-specific default exclusions still require review. No raw scanner findings or SBOM contents are published. A check with no applicable files is not a coverage pass. The workflow does not run project source, perform production vulnerability admission, sign releases, or deploy workloads. Pin caller references to reviewed immutable commits and inspect actual CI steps before adoption.

## Local development qualification

The first-party [gc-dev-check](scripts/gc-dev-check) and [gc-dev-qualify](scripts/gc-dev-qualify) commands preserve the reviewed local implementation. The repository files are Python source, not an automatic installer. Review an immutable revision, verify its expected SHA-256 and install into an authorized user-local executable directory only after checking the existing installation and preserving rollback. No elevated permissions are needed.

- `gc-dev-check --json`: 19 synthetic scanner, lint and tool checks; nonzero on failure.
- `gc-dev-qualify --db-status`: read-only local Trivy database freshness check; nonzero for stale, missing or invalid metadata. No subprocess, download or phone interaction.
- `gc-dev-qualify`: extended synthetic qualification with a freshness gate, network-isolated vulnerability scanning, and disposable signing/tamper rejection. Requires installed tools and supported user/network namespaces.
- `gc-dev-qualify --android`: explicit USB virtual-display preview; requires a single authorized device and local graphical session. No recording, audio, clipboard synchronization or input control. Never run this automatically in hosted CI.

These commands are development aids, not production release or security certifications. The freshness check does not authenticate database contents. The disposable offline signing fixture intentionally excludes public transparency-log verification; production policy must not inherit that exclusion. No production credentials or source files are required. The [regression tests](tests/test_development_qualification.py) mock tool execution and use temporary synthetic metadata, without accessing real caches, keys or devices.

## Offline visual comparison

[gc-visual-compare](scripts/gc-visual-compare) compares two explicitly selected, digest-bound single-frame RGB/RGBA PNG screenshots using an isolated, hash-pinned Pillow 13.0.0 environment on Linux x86-64/Python 3.12. It reports exact changed-pixel count, fraction, maximum channel delta and bounding rectangle. Exit 0 means decoded pixels match, 1 means differences exist, and 2 means input or comparison was rejected. Dimensions must match; each input is limited to 16 MiB and 8 million pixels. No network requests, uploads, automatic baseline updates or output screenshots.

```sh
python3 scripts/gc-visual-compare baseline.png candidate.png \\
  --baseline-sha256 REVIEWED_BASELINE_SHA256 \\
  --candidate-sha256 REVIEWED_CANDIDATE_SHA256
```

Use verified source/build and capture metadata, same viewport/theme/scale/content and comparable runtime conditions; digest matching alone cannot establish those conditions. A matching image does not prove aesthetic quality, accessibility or functional acceptance. Keep baselines owner-approved, private screenshots private, and continue manual visual inspection. The tool does not supersede GC UI's existing browser evidence verifier. The source-integrity CI installs the exact hash-pinned wheel from requirements/visual-decoder.txt into a temporary virtual environment; all tests must execute without skips. Use a separately verified local environment for the CLI, not the system decoder. The hash identifies release bytes, not publisher attestation or complete vulnerability coverage. Process trusted screenshots only; no untrusted-image sandbox qualification is claimed.

## Optimization evidence validation

The [release-quality evidence helper](docs/optimization-evidence.md) checks reviewed target-specific budgets and exact release identity against reported baseline/final samples. It is a repository CI building block, not a benchmark or release authorization; no consumer is automatically enabled.

## Local verification

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 -m py_compile scripts/slopmonster_advisory.py
```

## License structure qualification (opt-in)

Run `python3 scripts/license_structure.py /path/to/reviewed/repository` against an explicitly selected local Git repository. The read-only check inspects committed HEAD, requires exactly one readable nonempty root LICENSE or LICENSE.md and an explicit relative README.md link. Exit 0 indicates structural checks pass, 1 indicates findings, and 2 means the repository could not be read. It never executes project code, reads untracked contents, assigns a license, or certifies ownership, correct legal text, compatibility, SPDX metadata, or distribution rights. Existing repository and release safeguards remain unchanged. Synthetic tests exercise positive and negative controls. Adopt as an advisory check before considering a required gate.

## License and provenance

The first-party GoreeCloud-authored repository source and documentation are licensed under the [MIT License](LICENSE), copyright (c) 2026 GoreeCloud. External SlopMonster source remains owned and separately licensed by its original authors and is downloaded only through the reviewed CI checkout. Other providers' GitHub Actions retain their own licenses and terms.
