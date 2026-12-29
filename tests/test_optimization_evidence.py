import copy
import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from optimization_evidence import validate


class OptimizationEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.sha, self.art = "a" * 40, "b" * 64
        self.now = dt.datetime(2026, 1, 3, tzinfo=dt.timezone.utc)
        common = dict(id="case-a", target="synthetic-linux", workload="fixture", metric="latency",
                      unit="ms", method="fixture trials")
        self.plan = dict(schema=1, scope="fixture", reviewed_at="2026-01-01T00:00:00Z",
                         expires_at="2026-01-04T00:00:00Z",
                         cases=[dict(common, direction="max", budget=10, min_samples=2,
                                     budget_rationale="synthetic limit")])
        self.report = dict(schema=1, scope="fixture", source_sha=self.sha, artifact_sha256=self.art,
                           baseline_source_sha="c"*40, baseline_artifact_sha256="d"*64,
                           measured_at="2026-01-02T00:00:00Z", release_mode=True,
                           correctness_rechecked=True, material_bottlenecks_resolved=True,
                           cases=[dict(common, baseline=[12, 13], final=[8, 9],
                                       tool_version="fixture 1", evidence_ref="synthetic evidence")])

    def run_check(self):
        return validate(self.plan, self.report, source_sha=self.sha,
                        artifact_sha256=self.art, now=self.now)

    def test_pass_never_authorizes_release(self):
        self.assertEqual(self.run_check(), dict(status="BUDGETS_MET", checked_cases=1,
                                                failed_cases=[], release_authorized=False))

    def test_one_failed_trial_blocks(self):
        self.report["cases"][0]["final"] = [1, 11]
        self.assertEqual(self.run_check()["status"], "BLOCKED")

    def test_minimum_budget(self):
        self.plan["cases"][0].update(direction="min", budget=8)
        self.assertEqual(self.run_check()["status"], "BUDGETS_MET")
        self.report["cases"][0]["final"] = [8, 7]
        self.assertEqual(self.run_check()["status"], "BLOCKED")

    def test_malformed_and_unverified(self):
        original = copy.deepcopy(self.report)
        for key, value in (("schema", True), ("source_sha", "c"*40), ("artifact_sha256", "c"*64),
                           ("baseline_source_sha", None), ("baseline_artifact_sha256", None), ("release_mode", False), ("correctness_rechecked", False),
                           ("material_bottlenecks_resolved", False), ("scope", "other"),
                           ("measured_at", "2026-01-05T00:00:00Z"), ("measured_at", "2026-01-02"),
                           ("cases", [])):
            with self.subTest(key=key, value=value):
                self.report = copy.deepcopy(original)
                self.report[key] = value
                with self.assertRaises(ValueError):
                    self.run_check()
        self.report = original

    def test_duplicate_missing_and_context_mismatch(self):
        original = copy.deepcopy(self.report)
        for cases in ([original["cases"][0]]*2,
                      [dict(original["cases"][0], id="other")],
                      [dict(original["cases"][0], target="other")]):
            self.report = dict(original, cases=cases)
            with self.assertRaises(ValueError):
                self.run_check()

    def test_invalid_numbers_and_sample_count(self):
        for value in ([True, 2], [float("nan"), 2], [float("inf"), 2], [-1, 2], [2], [1]*101):
            with self.subTest(value=value):
                self.report["cases"][0]["final"] = value
                with self.assertRaises(ValueError):
                    self.run_check()

    def test_expiry_and_missing_rationale(self):
        self.plan["expires_at"] = self.now.isoformat()
        with self.assertRaises(ValueError):
            self.run_check()
        self.plan["expires_at"] = "2026-01-04T00:00:00Z"
        self.plan["cases"][0]["budget_rationale"] = ""
        with self.assertRaises(ValueError):
            self.run_check()

    def test_multiple_targets_required(self):
        self.plan["cases"].append(dict(self.plan["cases"][0], id="case-b", target="other"))
        with self.assertRaises(ValueError):
            self.run_check()
        self.report["cases"].append(dict(self.report["cases"][0], id="case-b", target="other"))
        self.assertEqual(self.run_check()["checked_cases"], 2)


if __name__ == "__main__":
    unittest.main()
