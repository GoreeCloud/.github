"""Deterministic qualification contract tests; no real scanner, phone or key access."""
import contextlib
import datetime as dt
import io
import json
import pathlib
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUALIFY = ROOT / "scripts/gc-dev-qualify"
CHECK = ROOT / "scripts/gc-dev-check"
NOW = dt.datetime(2026, 12, 4, 17, tzinfo=dt.timezone.utc)
FRESH = {
    "Version": 2,
    "UpdatedAt": "2026-12-04T13:10:37Z",
    "NextUpdate": "2026-12-05T13:10:37Z",
    "DownloadedAt": "2026-12-04T16:28:37Z",
}


class DatabaseContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = pathlib.Path(self.tmp.name)
        self.db = self.home / ".cache/trivy/db"
        self.db.mkdir(parents=True)
        self.meta = self.db / "metadata.json"
        self.data = self.db / "trivy.db"
        self.data.write_bytes(b"synthetic database")
        self.meta.write_text(json.dumps(FRESH))
        self.module = runpy.run_path(str(QUALIFY))
        self.status = self.module["db_status"]

    def assert_status(self, expected):
        self.assertEqual(self.status(self.db, NOW)["status"], expected)

    def test_fresh(self):
        self.assert_status("fresh")
        self.assertEqual(self.status(self.db, NOW)["database_bytes"], self.data.stat().st_size)

    def test_missing(self):
        self.meta.unlink()
        self.assert_status("missing")

    def test_expired(self):
        self.meta.write_text(json.dumps(dict(FRESH, NextUpdate="2026-12-04T16:00:00Z")))
        self.assert_status("stale")

    def test_exact_expiry(self):
        self.meta.write_text(json.dumps(dict(FRESH, NextUpdate=NOW.isoformat())))
        self.assert_status("stale")

    def test_old_database_even_if_next_update_future(self):
        self.meta.write_text(json.dumps(dict(FRESH, UpdatedAt="2026-12-01T13:00:00Z")))
        self.assert_status("stale")

    def test_invalid_fields(self):
        cases = [
            {"Version": 1}, {"Version": "2"}, {"Version": True},
            {"UpdatedAt": "2026-12-04T13:10:37"},
            {"UpdatedAt": "2026-12-04T18:00:00Z"},
            {"DownloadedAt": "2026-12-04T18:00:00Z"},
            {"DownloadedAt": "2026-12-04T12:00:00Z"},
            {"NextUpdate": "2026-12-03T13:00:00Z"},
            {"UpdatedAt": None},
        ]
        for overrides in cases:
            with self.subTest(overrides=overrides):
                self.meta.write_text(json.dumps(dict(FRESH, **overrides)))
                self.assert_status("invalid")

    def test_missing_field(self):
        metadata = dict(FRESH)
        del metadata["DownloadedAt"]
        self.meta.write_text(json.dumps(metadata))
        self.assert_status("invalid")

    def test_malformed(self):
        self.meta.write_text("{")
        self.assert_status("invalid")

    def test_oversize(self):
        self.meta.write_text(" " * 17000)
        self.assert_status("invalid")

    def test_empty_db(self):
        self.data.write_bytes(b"")
        self.assert_status("invalid")

    def test_db_symlink(self):
        self.data.unlink()
        self.data.symlink_to(self.meta)
        self.assert_status("invalid")

    def test_metadata_symlink(self):
        self.meta.unlink()
        self.meta.symlink_to(self.data)
        self.assert_status("invalid")

    def test_status_mode_never_invokes_subprocess(self):
        # Make the fixture current for the actual clock used by main().
        now = dt.datetime.now(dt.timezone.utc)
        self.meta.write_text(json.dumps({
            "Version": 2,
            "UpdatedAt": (now-dt.timedelta(hours=1)).isoformat(),
            "DownloadedAt": now.isoformat(),
            "NextUpdate": (now+dt.timedelta(hours=12)).isoformat(),
        }))
        output = io.StringIO()
        with mock.patch.object(pathlib.Path, "home", return_value=self.home), \
             mock.patch.object(sys, "argv", [str(QUALIFY), "--db-status"]), \
             mock.patch.object(subprocess, "run") as run, contextlib.redirect_stdout(output):
            self.assertEqual(self.module["main"](), 0)
            run.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["status"], "fresh")

    def test_status_missing_fails_without_subprocess(self):
        self.meta.unlink()
        output = io.StringIO()
        with mock.patch.object(pathlib.Path, "home", return_value=self.home), \
             mock.patch.object(sys, "argv", [str(QUALIFY), "--db-status"]), \
             mock.patch.object(subprocess, "run") as run, contextlib.redirect_stdout(output):
            self.assertEqual(self.module["main"](), 1)
            run.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["status"], "missing")

    def test_status_android_conflict(self):
        with mock.patch.object(sys, "argv", [str(QUALIFY), "--db-status", "--android"]), \
             mock.patch.object(subprocess, "run") as run, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as error:
                self.module["main"]()
            self.assertEqual(error.exception.code, 2)
            run.assert_not_called()

    def test_missing_db_blocks_vulnerability_scan(self):
        self.meta.unlink()
        output = io.StringIO()
        # Force other mock tool failures without executing any external commands.
        with mock.patch.object(pathlib.Path, "home", return_value=self.home), \
             mock.patch.object(sys, "argv", [str(QUALIFY)]), \
             mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "")) as run, \
             contextlib.redirect_stdout(output):
            self.assertEqual(self.module["main"](), 1)
        calls = [c.args[0] for c in run.call_args_list]
        self.assertFalse(any("trivy" in argv for argv in calls))
        self.assertFalse(any("adb" in argv or "scrcpy" in argv for argv in calls))
        report = json.loads(output.getvalue())
        scan = next(x for x in report["checks"] if x["check"] == "network-isolated vulnerability scan")
        self.assertEqual(scan["status"], "fail")
        self.assertIn("explicit refresh required", scan["reason"])


class SmokeContract(unittest.TestCase):
    def test_missing_tools_fail_without_running_them(self):
        import shutil
        module = runpy.run_path(str(CHECK))
        output = io.StringIO()
        with mock.patch.object(sys, "argv", [str(CHECK), "--json"]), \
             mock.patch.object(shutil, "which", return_value=None), \
             mock.patch.object(subprocess, "run") as run, contextlib.redirect_stdout(output):
            self.assertEqual(module["main"](), 1)
            run.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual((report["passed"], report["failed"]), (0, 19))
        self.assertTrue(all(x["exit"] is None for x in report["checks"]))

    def test_false_clean_positive_control_is_rejected(self):
        import shutil
        module = runpy.run_path(str(CHECK))
        output = io.StringIO()
        with mock.patch.object(sys, "argv", [str(CHECK), "--json"]), \
             mock.patch.object(shutil, "which", return_value="/synthetic/tool"), \
             mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "{}", "")), \
             contextlib.redirect_stdout(output):
            self.assertEqual(module["main"](), 1)
        report = json.loads(output.getvalue())
        checks = {x["check"]: x["status"] for x in report["checks"]}
        self.assertEqual(checks["gitleaks detects synthetic secret"], "fail")
        self.assertEqual(checks["trivy detects synthetic secret"], "fail")


if __name__ == "__main__":
    unittest.main()
