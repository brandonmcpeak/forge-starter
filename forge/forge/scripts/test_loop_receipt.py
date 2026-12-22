#!/usr/bin/env python3
# release: core
"""Tests for loop_receipt.py. Pure: drives evaluate() with fixture plists and fake
`launchctl list` text, so no real launchd state is read or changed.

Run: python3 -m pytest forge/scripts/test_loop_receipt.py -q
"""

from __future__ import annotations

import os
import plistlib
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loop_receipt as lr  # noqa: E402

LABEL = "com.example.nightly"


class LoopReceiptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.runner = self.tmp / "run.sh"
        self.runner.write_text("#!/bin/bash\nexit 0\n")
        self.out_log = self.tmp / "out.log"
        self.out_log.write_text("x")
        self.now = time.time()

    def _plist(self, **overrides) -> Path:
        d = {
            "Label": LABEL,
            "ProgramArguments": ["/bin/bash", str(self.runner)],
            "StartCalendarInterval": {"Hour": 2, "Minute": 10},
            "StandardOutPath": str(self.out_log),
            "StandardErrorPath": str(self.tmp / "err.log"),
        }
        d.update(overrides)
        for k in [k for k, v in d.items() if v is None]:
            del d[k]
        p = self.tmp / f"{LABEL}.plist"
        with p.open("wb") as fh:
            plistlib.dump(d, fh)
        return p

    def _lc(self, pid: str = "-", status: str = "0", label: str = LABEL) -> str:
        return f"PID\tStatus\tLabel\n{pid}\t{status}\t{label}\n123\t0\tcom.other.job\n"

    def test_healthy_loaded_job_is_ok(self):
        r = lr.evaluate(LABEL, self._plist(), self._lc(), None, 26, self.now)
        self.assertEqual(r["verdict"], "ok", r["reasons"])
        self.assertTrue(r["loaded"])
        self.assertEqual(r["last_exit"], 0)

    def test_not_loaded_fails(self):
        r = lr.evaluate(LABEL, self._plist(), self._lc(label="com.something.else"), None, 26, self.now)
        self.assertEqual(r["verdict"], "fail")
        self.assertTrue(any("not loaded" in x for x in r["reasons"]))

    def test_nonzero_last_exit_fails(self):
        r = lr.evaluate(LABEL, self._plist(), self._lc(status="1"), None, 26, self.now)
        self.assertEqual(r["verdict"], "fail")
        self.assertTrue(any("last exit status 1" in x for x in r["reasons"]))

    def test_running_job_with_old_nonzero_status_is_not_failed_on_status(self):
        r = lr.evaluate(LABEL, self._plist(), self._lc(pid="4630", status="1"), None, 26, self.now)
        self.assertFalse(any("last exit" in x for x in r["reasons"]))

    def test_missing_program_fails(self):
        p = self._plist(ProgramArguments=["/bin/bash", str(self.tmp / "moved.sh")])
        r = lr.evaluate(LABEL, p, self._lc(), None, 26, self.now)
        self.assertTrue(any("do not exist" in x for x in r["reasons"]))

    def test_missing_plist_fails(self):
        r = lr.evaluate(LABEL, self.tmp / "nope.plist", self._lc(), None, 26, self.now)
        self.assertFalse(r["plist_exists"])
        self.assertEqual(r["verdict"], "fail")

    def test_label_mismatch_fails(self):
        p = self._plist(Label="com.example.other")
        r = lr.evaluate(LABEL, p, self._lc(), None, 26, self.now)
        self.assertTrue(any("Label is" in x for x in r["reasons"]))

    def test_no_logs_fails(self):
        p = self._plist(StandardOutPath=None, StandardErrorPath=None)
        r = lr.evaluate(LABEL, p, self._lc(), None, 26, self.now)
        self.assertTrue(any("unauditable" in x for x in r["reasons"]))

    def test_no_trigger_fails(self):
        p = self._plist(StartCalendarInterval=None)
        r = lr.evaluate(LABEL, p, self._lc(), None, 26, self.now)
        self.assertTrue(any("no trigger" in x for x in r["reasons"]))

    def test_stale_heartbeat_fails(self):
        hb = self.tmp / "state.json"
        hb.write_text("{}")
        old = self.now - 30 * 3600
        os.utime(hb, (old, old))
        r = lr.evaluate(LABEL, self._plist(), self._lc(), hb, 26, self.now)
        self.assertTrue(any("heartbeat is" in x for x in r["reasons"]))

    def test_missing_heartbeat_fails(self):
        r = lr.evaluate(LABEL, self._plist(), self._lc(), self.tmp / "none.json", 26, self.now)
        self.assertTrue(any("heartbeat missing" in x for x in r["reasons"]))

    def test_fresh_heartbeat_ok(self):
        hb = self.tmp / "state.json"
        hb.write_text("{}")
        r = lr.evaluate(LABEL, self._plist(), self._lc(), hb, 26, self.now)
        self.assertEqual(r["verdict"], "ok", r["reasons"])

    def test_watchpaths_trigger_recognized(self):
        p = self._plist(StartCalendarInterval=None, WatchPaths=[str(self.tmp)])
        r = lr.evaluate(LABEL, p, self._lc(), None, 26, self.now)
        self.assertIn("WatchPaths", r["trigger"])
        self.assertEqual(r["verdict"], "ok", r["reasons"])

    def test_parse_launchctl_handles_negative_signal_status(self):
        rows = lr.parse_launchctl_list("PID\tStatus\tLabel\n-\t-15\tcom.x\n")
        self.assertEqual(rows["com.x"], {"pid": None, "last_exit": -15})


if __name__ == "__main__":
    unittest.main()
