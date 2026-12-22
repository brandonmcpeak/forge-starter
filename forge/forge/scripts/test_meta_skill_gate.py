#!/usr/bin/env python3
# release: core
"""Tests for meta_skill_gate.py. Run: python3 -m pytest -q test_meta_skill_gate.py

Every test builds a fake ~/.claude (skills, agents, rules, logs) in a temp dir and runs the
script as a subprocess with MSG_* env overrides, so the real harness is never read or written.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "meta_skill_gate.py"


def w(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip())
    return path


class Fake:
    def __init__(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.claude = self.root / ".claude"
        self.skills = self.claude / "skills"
        self.logs = self.claude / "logs"
        (self.claude / "agents").mkdir(parents=True)
        (self.claude / "rules-conditional").mkdir(parents=True)
        (self.root / "launch").mkdir()

    def env(self, **extra: str) -> dict:
        e = dict(os.environ)
        e.update(MSG_CLAUDE_HOME=str(self.claude), MSG_SKILLS_DIR=str(self.skills), MSG_LOG_DIR=str(self.logs),
                 MSG_LAUNCH_DIR=str(self.root / "launch"), MSG_REVIEW_OUT_ROOT=str(self.root / "reviews"),
                 CCD_META_REVIEW="off")
        e.pop("CCD_REACH_CHECK", None)
        e.update(extra)
        return e

    def run(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=self.env(**env))

    def verdict(self, path: Path) -> dict:
        r = self.run("reach", "--json", str(path))
        return json.loads(r.stdout)[0]


class ReachTests(unittest.TestCase):
    def setUp(self) -> None:
        self.f = Fake()
        s = self.f.skills
        w(s / "forge" / "SKILL.md", """
            # Forge
            ## Process
            Run the sub-skills in order.
            ## Reference Files
            Load on-demand as needed:
            - `references/patterns.md` -- Proven workflow patterns
        """)
        self.patterns = w(s / "forge" / "references" / "patterns.md", "# Patterns\n## Agent-team shapes\n")
        w(self.f.claude / "agents" / "forge-architect.md", "Load `forge/references/patterns.md` for pattern selection.\n")
        w(s / "forge-plan" / "SKILL.md", "# Forge plan\n## Step 4\nDraw the tree.\n")

    def tearDown(self) -> None:
        self.f.tmp.cleanup()

    def test_replay_2026_12_04_index_list_and_unspawned_agent_do_not_count(self):
        v = self.f.verdict(self.patterns)
        self.assertEqual(v["verdict"], "unreached")

    def test_step_line_wires_it(self):
        w(self.f.skills / "forge-plan" / "SKILL.md",
          "# Forge plan\n**Step 4a.** Read `forge/references/patterns.md` § Agent-team shapes.\n")
        self.assertEqual(self.f.verdict(self.patterns)["verdict"], "reached")

    def test_spawned_agent_counts(self):
        w(self.f.skills / "forge-review" / "SKILL.md", "## Step 3\nSpawn the forge-architect sub-agent on the plan.\n")
        self.assertEqual(self.f.verdict(self.patterns)["verdict"], "reached")

    def test_templated_path_needs_a_literal_folder(self):
        s = self.f.skills
        pack = w(s / "work-order" / "references" / "domains" / "builds.md", "# builds\n")
        w(s / "work-order" / "SKILL.md", "## Step 1\nRead any `*.md` you like.\n")
        self.assertEqual(self.f.verdict(pack)["verdict"], "unreached")
        w(s / "work-order" / "SKILL.md", "## Step 1\nLoad `references/domains/<domain>.md` for the bound domain.\n")
        self.assertEqual(self.f.verdict(pack)["verdict"], "reached")

    def test_other_skill_same_basename_is_not_a_reader(self):
        s = self.f.skills
        target = w(s / "planning" / "scripts" / "thing_runner.py", "print(1)\n")
        w(s / "work-order" / "SKILL.md", "## Step 1\nRun `python3 scripts/thing_runner.py` here.\n")
        self.assertEqual(self.f.verdict(target)["verdict"], "unreached")
        w(s / "work-order" / "SKILL.md", "## Step 1\nRun `python3 ~/.claude/skills/planning/scripts/thing_runner.py`.\n")
        self.assertEqual(self.f.verdict(target)["verdict"], "reached")

    def test_script_called_by_reached_script(self):
        s = self.f.skills
        w(s / "outside-agents" / "SKILL.md", "## Step 2\nRun `scripts/launcher.sh` with the brief.\n")
        w(s / "outside-agents" / "scripts" / "launcher.sh", 'python3 "$DIR/route_helper.py" "$@"\n')
        helper = w(s / "outside-agents" / "scripts" / "route_helper.py", "print(1)\n")
        self.assertEqual(self.f.verdict(helper)["verdict"], "reached")

    def test_outside_rule_with_unique_basename(self):
        tgt = w(self.f.skills / "planning" / "scripts" / "partner_pr_watch.py", "print(1)\n")
        w(self.f.claude / "rules-conditional" / "loops.md", "The watcher runs `partner_pr_watch.py` in the 06:25 prep.\n")
        self.assertEqual(self.f.verdict(tgt)["verdict"], "reached")

    def test_on_demand_marker_needs_a_reason(self):
        s = self.f.skills
        good = w(s / "outside-agents" / "scripts" / "paid_route.py", "# reach: on-demand — run by hand after the operator approves the spend\n")
        bad = w(s / "outside-agents" / "scripts" / "lazy.py", "# reach: on-demand —\nprint(1)\n")
        self.assertEqual(self.f.verdict(good)["verdict"], "on_demand")
        self.assertEqual(self.f.verdict(bad)["verdict"], "unreached")

    def test_records_are_exempt(self):
        log = w(self.f.skills / "forge" / "references" / "changelog.md", "## 1.3.0\n")
        self.assertEqual(self.f.verdict(log)["verdict"], "exempt_record")

    def test_reach_exit_code(self):
        r = self.f.run("reach", str(self.patterns))
        self.assertEqual(r.returncode, 1)


class CommitGateTests(unittest.TestCase):
    """pre: shadow logs and allows; after BLOCK_FROM it blocks with the fix named."""

    def setUp(self) -> None:
        self.f = Fake()
        self.repo = self.f.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.email", "t@t"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.name", "t"], check=True)
        w(self.repo / "work-order" / "SKILL.md", "# Work order\n## Step 1\nDo the thing.\n")
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "commit", "-qm", "init"], check=True)
        self.f.skills.mkdir(parents=True, exist_ok=True)
        os.symlink(self.repo / "work-order", self.f.skills / "work-order")
        self.orphan = w(self.repo / "work-order" / "references" / "orphan.md", "# nobody reads me\n")
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True)

    def tearDown(self) -> None:
        self.f.tmp.cleanup()

    def test_shadow_allows_and_logs(self):
        r = self.f.run("pre", "--command", f'git -C "{self.repo}" commit -m "add orphan"', "--cwd", "/",
                       MSG_BLOCK_FROM="2999-01-01")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("shadow", r.stderr)
        row = json.loads((self.f.logs / "reach-check.jsonl").read_text().splitlines()[-1])
        self.assertEqual(row["failed"], 1)
        self.assertFalse(row["blocked"])
        self.assertTrue(row["capability"])

    def test_blocks_after_shadow_week(self):
        r = self.f.run("pre", "--command", f'cd "{self.repo}" && git commit -q -m "add orphan"', "--cwd", "/",
                       MSG_BLOCK_FROM="2000-01-01")
        self.assertEqual(r.returncode, 2)
        self.assertIn("REACH-CHECK BLOCKED", r.stderr)
        self.assertIn("orphan.md", r.stderr)

    def test_warn_switch_never_blocks(self):
        r = self.f.run("pre", "--command", f'git -C "{self.repo}" commit -m x', "--cwd", "/",
                       MSG_BLOCK_FROM="2000-01-01", CCD_REACH_CHECK="warn")
        self.assertEqual(r.returncode, 0)

    def test_wired_file_passes(self):
        w(self.repo / "work-order" / "SKILL.md", "# Work order\n## Step 1\nRead `references/orphan.md` first.\n")
        subprocess.run(["git", "-C", str(self.repo), "add", "-A"], check=True)
        r = self.f.run("pre", "--command", f'git -C "{self.repo}" commit -m x', "--cwd", "/", MSG_BLOCK_FROM="2000-01-01")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_non_meta_commit_is_ignored(self):
        other = self.f.root / "other"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        w(other / "notes.md", "x\n")
        subprocess.run(["git", "-C", str(other), "add", "-A"], check=True)
        r = self.f.run("pre", "--command", "git commit -m x", "--cwd", str(other), MSG_BLOCK_FROM="2000-01-01")
        self.assertEqual(r.returncode, 0)
        self.assertFalse((self.f.logs / "reach-check.jsonl").exists())

    def test_only_pathspec_mode(self):
        r = self.f.run("pre", "--command", f'git -C "{self.repo}" commit -o work-order/SKILL.md -m x', "--cwd", "/",
                       MSG_BLOCK_FROM="2000-01-01")
        self.assertEqual(r.returncode, 0, r.stderr)   # orphan.md is staged but not in this commit


class StatusTests(unittest.TestCase):
    def test_line_is_silent_when_nothing_open(self):
        f = Fake()
        r = f.run("status", "--line")
        self.assertEqual(r.stdout, "")
        f.tmp.cleanup()

    def test_line_names_open_review(self):
        f = Fake()
        f.logs.mkdir(parents=True)
        (f.logs / "meta-skill-reviews.jsonl").write_text(json.dumps(
            {"sha": "abcdef1234", "skill": "forge", "status": "done", "ts": "2026-12-08T00:00:00Z", "packet": "/x/P.md"}) + "\n")
        r = f.run("status", "--line")
        self.assertIn("[META-SKILL-GATE]", r.stdout)
        self.assertIn("forge abcdef12", r.stdout)
        f.tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
