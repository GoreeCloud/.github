# Product tagline structure advisory

The authoritative product identity remains in the owner's project documentation. This opt-in local checker compares one independently verified, public tagline with one explicitly selected committed Markdown file. It reuses the existing license-structure Git read helper, does not fetch remote files, execute target code, read untracked files, mutate source, or disclose document contents. It supports nested product paths in monorepos.

```sh
python3 -I scripts/tagline_structure.py /path/to/reviewed/repository --document apps/example/README.md --expected 'Synthetic purpose. Synthetic control.'
```

Use a reviewed immutable checker revision and the intended committed HEAD. Accepted forms are one exact standalone line, its bold equivalent, or an explicit bold Signature tagline label followed by the wording. The checker skips simple fenced code and HTML comments; it is not a full Markdown parser or rendered UI test. Repeated matching lines are flagged for review. Exit 0 means the structural check passes, 1 means a finding, 2 means invalid input or read failure. Only aggregate results and the commit identity are printed. A positive result does not authenticate the supplied canonical wording, confirm publication or UI presentation, or establish release readiness. The 512-character input limit is an implementation bound, not a new branding standard. Do not pass private wording or secrets as arguments.

Run synthetic tests with `python3 -m unittest discover -s tests -p test_tagline_structure.py -v`. Existing license and release gates remain unchanged. This candidate is not automatically enforced in consumer repositories.
