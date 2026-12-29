# GC UI consumer source integrity (pilot)

This read-only shared workflow helper compares an explicitly supported immutable consumer revision to current protected GoreeCloud/gc-ui main. It complements the upstream exact-source checkout checker, not application build, runtime, or release checks. No private source, consumer code execution, additional secrets, or deployment.

Supported targets: Launcher, Android Defaults APK Installer and Android Dialer; their exact native Compose source paths are fixed in the helper. Checks include declared upstream pin, complete module blob and file modes, missing/unexpected files, license, Launcher tokens, and unchanged upstream during verification. Exit 0 means source gate passed; 1 means source drift or mismatch; 2 means verification unavailable or refused. Reports describe source only.

Local review using an already authorized GitHub CLI:

```sh
python3 -m unittest discover -s tests -p test_gc_ui_verify.py -v
python3 -I scripts/gc_ui_verify.py launcher FULL_CONSUMER_COMMIT_SHA
```

The manual workflow dispatch is an opt-in pilot on shared main only after review and merge. It accepts a fixed target and exact SHA, checks out its own immutable workflow revision, and uses only the standard read-only job token. It never checks out or executes consumer code. Public cross-repository API access still requires hosted qualification. The workflow is not a required consumer PR check. No automatic upgrades, branch changes, or release approval occur.

Local regression suite: 9 tests passed, including stale pin, missing/modified files, symlink, extra entry, duplicate provenance, unsupported upstream, branch movement and unprotected branch controls. Live expected results at upstream 9ed54a850e84b0ded6dfe03d71efe1db07d65e74: Launcher PR #64 head 19eeb9a2f03d0b20331e59b7658d7bd086edfcfc and APK Installer PR #115 head e2bafaa131fe59ef5b05f9816a45f0f806d7b400 passed source verification; Dialer main 414e407dc2002555e2dea840ef2af1291bf0a2cf correctly failed (three of six files differ and stale pin). Consumer CI and release gates remain separate.

Review gates: existing shared regression CI must pass, hosted dispatch must be qualified with both pass and expected-fail inputs, consumer-specific integration must pin a reviewed verifier revision and bind the exact consumer build SHA before considering a required check. General operator CLI and Mesh integration belong in their owning projects; do not duplicate implementations. Other UI frameworks require reviewed mappings and tests. This is not ecosystem-wide coverage.
