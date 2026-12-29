"""Pure validation for release-quality evidence in repository CI.

Checks a reviewed plan against reported measurements. Does not run benchmarks,
authenticate results, inspect artifacts or authorize a release.
"""
import datetime as dt
import math
import re

MAX_CASES = 256
MAX_SAMPLES = 100
HEX = re.compile(r"[0-9a-f]+", re.ASCII)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value, size):
    return isinstance(value, str) and len(value) == size and HEX.fullmatch(value) is not None


def label(value):
    return isinstance(value, str) and 1 <= len(value) <= 256 and bool(value.strip())


def number(value):
    return type(value) in (float, int) and 0 <= value <= 1e18 and math.isfinite(value)


def timestamp(value):
    require(label(value), "timestamp missing")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("timestamp invalid") from None
    require(parsed.tzinfo is not None, "timestamp must be timezone-aware")
    return parsed


def index(rows):
    require(isinstance(rows, list) and 0 < len(rows) <= MAX_CASES, "case count invalid")
    result = {}
    for row in rows:
        require(isinstance(row, dict), "case invalid")
        key = row.get("id")
        require(label(key) and key not in result, "case identity invalid or duplicated")
        result[key] = row
    return result


def validate(plan, report, *, source_sha, artifact_sha256, now):
    """Return a structural/budget result; malformed or mismatched input raises ValueError.

    Caller must supply independently verified exact source, artifact, reviewed
    plan, and trusted time. A successful result is not release admission.
    """
    require(isinstance(plan, dict) and isinstance(report, dict), "record invalid")
    require(type(plan.get("schema")) is int and plan["schema"] == 1, "plan schema invalid")
    require(type(report.get("schema")) is int and report["schema"] == 1, "report schema invalid")
    require(digest(source_sha, 40) and digest(artifact_sha256, 64), "expected identity invalid")
    require(report.get("source_sha") == source_sha and report.get("artifact_sha256") == artifact_sha256,
            "report identity mismatch")
    require(isinstance(now, dt.datetime) and now.tzinfo is not None, "trusted time required")
    approved = timestamp(plan.get("reviewed_at"))
    measured = timestamp(report.get("measured_at"))
    expires = timestamp(plan.get("expires_at"))
    require(approved <= measured <= now < expires, "evidence stale or dates inconsistent")
    require(label(plan.get("scope")) and report.get("scope") == plan["scope"], "scope mismatch")
    require(digest(report.get("baseline_source_sha"), 40)
            and digest(report.get("baseline_artifact_sha256"), 64), "baseline identity missing")
    require(report.get("release_mode") is True, "release-mode evidence required")
    require(report.get("correctness_rechecked") is True, "correctness recheck missing")
    require(report.get("material_bottlenecks_resolved") is True, "material bottlenecks unresolved")
    expected, observed = index(plan.get("cases")), index(report.get("cases"))
    require(expected.keys() == observed.keys(), "missing or unexpected case")
    failed = []
    for key, case in expected.items():
        result = observed[key]
        for field in ("target", "workload", "metric", "unit", "method"):
            require(label(case.get(field)) and result.get(field) == case[field], "case context mismatch")
        direction = case.get("direction")
        require(direction in ("max", "min"), "budget direction invalid")
        budget = case.get("budget")
        repeats = case.get("min_samples")
        require(number(budget), "budget invalid")
        require(type(repeats) is int and 2 <= repeats <= MAX_SAMPLES, "sample count invalid")
        require(label(case.get("budget_rationale")) and label(result.get("evidence_ref"))
                and label(result.get("tool_version")), "rationale or evidence missing")
        for name in ("baseline", "final"):
            samples = result.get(name)
            require(isinstance(samples, list) and repeats <= len(samples) <= MAX_SAMPLES
                    and all(number(v) for v in samples), "measurement sample invalid")
        # All final samples must meet the reviewed bound. The plan selects
        # the metric (e.g. a p95 per trial) before the measurements are taken.
        passes = all(v <= budget if direction == "max" else v >= budget for v in result["final"])
        if not passes:
            failed.append(key)
    return {"status": "BLOCKED" if failed else "BUDGETS_MET",
            "checked_cases": len(expected), "failed_cases": failed,
            "release_authorized": False}
