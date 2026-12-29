# Optimization evidence for Stable releases

> Internal document revision: rev.1 · External document version: 1.0.0 (active guidance) · Last edited: 2026-12-29T23:09:26+00:00

GoreeCloud requires measurable optimization before a deliverable earns Stable or Anchor. This repository supplies a narrowly scoped validation helper for release CI. It does not create a release, run a benchmark or determine whether a target is representative.

## Adoption

The owning repository defines a reviewed, versioned measurement plan before qualification. Include every supported target and applicable workload, explicit units, justified performance and resource budgets, comparable baseline and release-mode runs, measurement method, repeat count and evidence expiry. Document why a measurement is not applicable outside the helper; no applicable case may be silently omitted. Product owners keep the plan and raw results under their appropriate access controls.

The helper compares the separately supplied plan and result in memory. It requires the exact expected source SHA and artifact SHA-256 from a trusted caller, a separate baseline identity, scope, reviewed and measured dates, repeat samples, context and evidence references. It accepts minimum or maximum budgets; every final sample must satisfy its budget. Define distribution statistics such as p95 as the metric for each trial when appropriate. Review baseline/final comparability, variability, regressions, material bottleneck remediation and other release gates separately.

## Contract (schema 1)

- Plan: schema, scope, reviewed_at, expires_at, cases. Each case supplies id, target, workload, metric, unit, method, direction (max/min), budget, budget_rationale and min_samples (2–100).
- Report: schema, scope, source_sha, artifact_sha256, baseline_source_sha, baseline_artifact_sha256, measured_at, release_mode, correctness_rechecked, material_bottlenecks_resolved and cases. Each case repeats id, target, workload, metric, unit and method and supplies baseline and final sample arrays, tool_version and evidence_ref.
- Call validate(plan, report, source_sha=..., artifact_sha256=..., now=...) from a reviewed CI adapter. Malformed, expired or mismatched inputs raise ValueError; exceeded budgets yield BLOCKED; satisfying all recorded budgets yields BUDGETS_MET. Neither outcome grants release authorization. Reject exceptions and BLOCKED when integrating a required check.
- Bounds: 256 cases, 100 samples per metric/run, finite nonnegative values up to 1e18, bounded labels. Adapters must bound serialized input size, reject duplicate JSON keys, use trusted immutable plan and artifact identity, and protect raw evidence. Never accept a plan rewritten by an untrusted candidate to hide failure.

## Verification limits

This initial implementation has synthetic unit tests only. It has no deployed consumer, benchmark runner, artifact hashing, signed evidence, independent source verification, plan provenance verification, or automatic coverage inference. A report can claim unperformed tests; the helper is not an attestation system. It does not replace security, privacy, accessibility, MIPS, correctness or recovery gates. Adopt through a reviewed product-specific change and verify exact-head CI plus representative target measurements before enforcing a required release check.
