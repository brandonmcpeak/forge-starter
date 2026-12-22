#!/usr/bin/env python3
# release: core
"""Tests for rules_sync.py (load scopes, generated native copies, fail-closed validation)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("rules_sync.py")

REGISTRY = """version: 1
caps: {auto_load_kb: 10, eager_chain_kb: 12, eager_single_kb: 3, session_alert_ktok: 20}
subtrees:
  proj: {root: "~/proj", repo: "~/proj", commit_policy: auto, copies_tracked: true}
  inner: {root: "~/proj/inner", repo: "~/proj", commit_policy: auto, copies_tracked: true}
unmanaged_eager:
  - "~/proj/legacy/.claude/rules"
"""


def rule(scope=None, paths=None, targets=None, extra="", body="Body line.\n", pad=0):
    fm = ["release: core", "type: RULE"]
    if scope:
        fm.append(f"load_scope: {scope}")
    if targets is not None:
        fm.append(f"load_targets: [{', '.join(targets)}]")
    if paths is not None:
        fm.append("paths:")
        fm += [f'  - "{p}"' for p in paths]
    if extra:
        fm.append(extra)
    return "---\n" + "\n".join(fm) + "\n---\n# Rule\n" + body + ("x" * pad)


class RulesSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.canon = self.home / ".claude" / "rules-conditional"
        self.user = self.home / ".claude" / "rules"
        self.logs = self.home / ".claude" / "logs"
        self.canon.mkdir(parents=True)
        (self.canon / "_subtrees.yaml").write_text(REGISTRY)
        (self.home / "proj" / "inner").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *args):
        env = {**os.environ, "RULES_SYNC_HOME": str(self.home), "RULES_SYNC_CANON": str(self.canon),
               "RULES_SYNC_USER_DIR": str(self.user), "RULES_SYNC_LOG_DIR": str(self.logs)}
        p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)
        try:
            out = json.loads(p.stdout) if p.stdout.strip().startswith(("{", "[")) else p.stdout
        except json.JSONDecodeError:
            out = p.stdout
        return p.returncode, out

    def write(self, name, text):
        (self.canon / name).write_text(text)

    # -- shape
    def test_shape_rule_gets_a_generated_copy(self):
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"]))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0, out)
        copy = (self.user / "wc.md").read_text()
        self.assertIn("generated_from: " + str(self.canon / "wc.md"), copy)
        self.assertIn("source_sha256: ", copy)
        self.assertTrue(copy.endswith("# Rule\nBody line.\n"))
        self.assertTrue(copy.startswith("---\n"))

    def test_sync_is_idempotent(self):
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"]))
        self.run_cmd("sync")
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0)
        self.assertEqual(out["written"], [])
        self.assertEqual(len(out["unchanged"]), 1)

    def test_stripping_paths_fails_closed_and_removes_copy(self):
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"]))
        self.run_cmd("sync")
        self.write("wc.md", rule("shape", None))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 1)
        self.assertFalse((self.user / "wc.md").exists(), "an unscoped copy must never stay in ~/.claude/rules")
        self.assertTrue(any("non-empty paths" in e for e in out["errors"]))

    def test_shape_glob_must_start_with_doublestar(self):
        self.write("a.md", rule("shape", ["WORKING-CONTEXT.md"]))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 1)
        self.assertFalse((self.user / "a.md").exists())

    def test_catchall_and_absolute_globs_rejected(self):
        self.write("c.md", rule("shape", ["**/*.md"]))
        self.write("d.md", rule("subtree-lazy", ["/abs/**"], ["proj"]))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 1)
        self.assertFalse((self.user / "c.md").exists())
        self.assertFalse((self.home / "proj/.claude/rules/d.md").exists())
        self.write("c.md", rule("shape", ["**/*.md"], extra="catchall_approved: 2026-12-03"))
        self.write("d.md", rule("router"))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0, out)

    def test_size_cap_needs_approval(self):
        self.write("big.md", rule("shape", ["**/x.md"], pad=11 * 1024))
        rc, _ = self.run_cmd("sync")
        self.assertEqual(rc, 1)
        self.assertFalse((self.user / "big.md").exists())
        self.write("big.md", rule("shape", ["**/x.md"], extra="size_approved: 2026-12-03", pad=11 * 1024))
        rc, _ = self.run_cmd("sync")
        self.assertEqual(rc, 0)
        self.assertTrue((self.user / "big.md").exists())

    # -- subtrees
    def test_subtree_lazy_copy_lands_in_subtree_folder(self):
        self.write("s.md", rule("subtree-lazy", ["workers/**"], ["proj"]))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0, out)
        self.assertTrue((self.home / "proj/.claude/rules/s.md").exists())
        self.assertFalse((self.user / "s.md").exists())

    def test_unknown_target_rejected(self):
        self.write("s.md", rule("subtree-lazy", ["workers/**"], ["nope"]))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 1)

    def test_switch_to_router_removes_copies(self):
        self.write("s.md", rule("subtree-lazy", ["workers/**"], ["proj"]))
        self.run_cmd("sync")
        self.write("s.md", rule("router"))
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0)
        self.assertFalse((self.home / "proj/.claude/rules/s.md").exists())
        self.assertEqual(len(out["removed"]), 1)

    def test_router_and_unscoped_rules_get_nothing(self):
        self.write("r.md", rule())
        self.write("loose.md", "---\ntitle: bad: yaml: here\n---\nbody\n")
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.user.exists() and any(self.user.iterdir()))

    def test_eager_chain_cap(self):
        small = rule("subtree-eager", None, ["proj"], pad=2000)
        self.write("e1.md", small)
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 0, out)
        legacy = self.home / "proj/legacy/.claude/rules"
        legacy.mkdir(parents=True)
        (legacy / "old.md").write_text("x" * 11000)
        rc, out = self.run_cmd("sync")
        self.assertEqual(rc, 1, "managed eager + hand-made eager over the chain cap must fail")
        self.assertFalse((self.home / "proj/.claude/rules/e1.md").exists())

    def test_eager_single_size_needs_approval(self):
        self.write("e.md", rule("subtree-eager", None, ["proj"], pad=4000))
        rc, _ = self.run_cmd("sync")
        self.assertEqual(rc, 1)

    def test_always_needs_approval(self):
        self.write("a.md", rule("always", None))
        rc, _ = self.run_cmd("sync")
        self.assertEqual(rc, 1)
        self.assertFalse((self.user / "a.md").exists())

    # -- check
    def test_check_flags_stale_copy_and_handmade_file(self):
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"]))
        self.run_cmd("sync")
        rc, out = self.run_cmd("check")
        self.assertEqual(rc, 0, out)
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"], body="Changed.\n"))
        rc, out = self.run_cmd("check")
        self.assertEqual(rc, 1)
        self.assertTrue(any("stale" in p or "needs sync" in p for p in out["problems"]))
        self.run_cmd("sync")
        (self.user / "handmade.md").write_text("---\npaths: ['**/x']\n---\nhi\n")
        rc, out = self.run_cmd("check")
        self.assertEqual(rc, 1)
        self.assertTrue(any("hand-made" in p for p in out["problems"]))

    def test_single_rule_sync_leaves_others_alone(self):
        self.write("a.md", rule("shape", ["**/a.md"]))
        self.write("b.md", rule("shape", ["**/b.md"]))
        self.run_cmd("sync")
        rc, out = self.run_cmd("sync", "--rule", "a")
        self.assertEqual(rc, 0, out)
        self.assertTrue((self.user / "b.md").exists())

    # -- telemetry
    def test_report_flags_session_start_path_rule_and_tripwire(self):
        self.logs.mkdir(parents=True)
        import datetime as dt
        day = dt.date.today().isoformat()
        f = self.user / "wc.md"
        self.write("wc.md", rule("shape", ["**/WORKING-CONTEXT.md"]))
        self.run_cmd("sync")
        rows = [{"session_id": "s1", "file_path": str(f), "load_reason": "path_glob_match"},
                {"session_id": "s2", "file_path": str(f), "load_reason": "session_start", "globs_in_file": True}]
        (self.logs / f"instructions-loaded-{day}.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        rc, out = self.run_cmd("report", "--json")
        self.assertEqual(rc, 1)
        self.assertEqual(out["rules"][0]["loads"], 2)
        self.assertTrue(any("session start" in x for x in out["flags"]))
        (self.logs / "rules-tripwire.jsonl").write_text(json.dumps({"ts": "2026-12-03T00:00:00Z", "reason": "x", "file_path": "y"}))
        rc, out = self.run_cmd("check")
        self.assertEqual(rc, 1)
        self.run_cmd("ack-tripwire")
        rc, out = self.run_cmd("check")
        self.assertEqual(rc, 0, out)


if __name__ == "__main__":
    unittest.main()
