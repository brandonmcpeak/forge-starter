#!/usr/bin/env python3
# release: core
"""
Purpose: Make a skill self-evidencing: inject the run-log section into its SKILL.md
         and scaffold the paired re-assessment ticket-queue entry (printed, not written, where the
         setup has no queue). Idempotent.
Input: Path to a skill directory or its SKILL.md.
Output: JSON summary (skill, run-log path, AIOps entry text + id, actions). Dry-run by default.
Usage: python3 scripts/instrument_skill.py <skill-path> [--min-runs N] [--by-date YYYY-MM-DD]
                                          [--aiops-queue-dir PATH] [--apply]

Default is DRY-RUN (prints what it would do). --apply writes the run-log section into SKILL.md,
creates ~/.claude/logs/, resolves the next AIOPS id via that queue's own scripts/next-id.sh
(never hand-scanned), and writes the entry file to queue/AIOPS-<id>_<slug>.md.

NOT A PERSONAL REMINDER (changed 2026-09-16). A skill's own performance re-assessment is a
build/implementation-outcome observation, not a human commitment, so it goes to the ticket queue
and never to the operator's own reminder list. See forge/references/assessment-instrumentation.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

INJECT_RE = re.compile(r"<!--\s*INJECT-START\s*-->\n(.*?)\n<!--\s*INJECT-END\s*-->", re.DOTALL)
RUN_LOG_MARKER = "## Run-log (the assessment substrate)"
DEFAULT_AIOPS_QUEUE_DIR = Path(__file__).resolve().parents[3] / "aiops-queue"


def _templates_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "instrumentation"


def _next_aiops_id(queue_dir: Path) -> Optional[str]:
    """Resolve the next AIOPS-NNN id via that repo's own next-id.sh (union of queue/ +
    queue/archive/ + RESOLUTIONS.md — never a hand-scan). Returns None
    (never raises) if the script or queue dir is unreachable — a degrade, not a failure, matching
    this file's existing posture toward optional dependencies."""
    script = queue_dir / "scripts" / "next-id.sh"
    if not script.exists():
        return None
    try:
        out = subprocess.run([str(script)], capture_output=True, text=True, check=True,
                             cwd=str(queue_dir)).stdout.strip()
        return out or None
    except (subprocess.CalledProcessError, OSError):
        return None


def _extract_inject(template_path: Path) -> str:
    text = template_path.read_text(encoding="utf-8")
    m = INJECT_RE.search(text)
    if not m:
        raise ValueError("no INJECT block in template: " + str(template_path))
    return m.group(1).strip("\n")


def _skill_name_from(skill_md: Path) -> Optional[str]:
    text = skill_md.read_text(encoding="utf-8")
    m = re.search(r"^name:\s*(.+?)\s*$", text, re.MULTILINE)
    if m:
        return m.group(1).strip().strip('"').strip("'")
    return None


def _resolve_skill_md(skill_path: str) -> Path:
    p = Path(skill_path).expanduser().resolve()
    if p.is_dir():
        p = p / "SKILL.md"
    if not p.exists():
        raise FileNotFoundError("SKILL.md not found at " + str(p))
    return p


def main(args: argparse.Namespace) -> Dict[str, Any]:
    skill_md = _resolve_skill_md(args.skill_path)
    skill_name = _skill_name_from(skill_md) or skill_md.parent.name
    body = skill_md.read_text(encoding="utf-8")
    already = RUN_LOG_MARKER in body or (skill_name + "-runs.jsonl") in body

    by_date = args.by_date or (date.today() + timedelta(days=21)).isoformat()
    today = date.today().isoformat()
    run_log_path = "~/.claude/logs/" + skill_name + "-runs.jsonl"
    queue_dir = Path(args.aiops_queue_dir).expanduser().resolve() if args.aiops_queue_dir \
        else DEFAULT_AIOPS_QUEUE_DIR
    aiops_id = _next_aiops_id(queue_dir)

    section = _extract_inject(_templates_dir() / "skill-run-log-section.md").replace("{{SKILL}}", skill_name)
    aiops_entry = (
        _extract_inject(_templates_dir() / "reassessment-aiops-entry.md")
        .replace("{{SKILL}}", skill_name)
        .replace("{{MIN_RUNS}}", str(args.min_runs))
        .replace("{{BY_DATE}}", by_date)
        .replace("{{TODAY}}", today)
        .replace("{{SYSTEM}}", queue_dir.parent.parent.name)
        .replace("{{AIOPS_ID}}", aiops_id or "AIOPS-<unresolved — next-id.sh unreachable>")
    )

    actions = []
    if already:
        actions.append("skill already instrumented (run-log marker present) — no SKILL.md change")

    aiops_entry_path: Optional[Path] = None
    if args.apply:
        if not already:
            insert_at = body.find("\n## Reference Files")
            if insert_at == -1:
                insert_at = body.find("\n## Reference")
            if insert_at == -1:
                new_body = body.rstrip() + "\n\n" + section + "\n"
            else:
                new_body = body[:insert_at] + "\n\n" + section + "\n" + body[insert_at:]
            skill_md.write_text(new_body, encoding="utf-8")
            actions.append("injected run-log section into " + str(skill_md))
        os.makedirs(os.path.expanduser("~/.claude/logs"), exist_ok=True)
        actions.append("ensured " + run_log_path)
        if aiops_id:
            slug = re.sub(r"[^a-z0-9]+", "-", skill_name.lower()).strip("-") + "-reassessment"
            aiops_entry_path = queue_dir / "queue" / f"{aiops_id}_{slug}.md"
            aiops_entry_path.write_text(aiops_entry, encoding="utf-8")
            actions.append("wrote AIOps queue entry to " + str(aiops_entry_path))
        else:
            actions.append(
                "AIOps id unresolved (next-id.sh unreachable at " + str(queue_dir) + ") — "
                "entry printed, not written; re-run once the queue dir is reachable"
            )
    else:
        actions.append("DRY-RUN — pass --apply to write")

    return {
        "skill": skill_name,
        "skill_md": str(skill_md),
        "already_instrumented": already,
        "run_log_path": run_log_path,
        "aiops_id": aiops_id,
        "aiops_entry_path": str(aiops_entry_path) if aiops_entry_path else None,
        "trigger": {"min_runs": args.min_runs, "by_date": by_date},
        "dry_run": not args.apply,
        "actions": actions,
        "aiops_entry": aiops_entry,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Instrument a skill to be self-evidencing.")
    parser.add_argument("skill_path", help="Path to a skill directory or its SKILL.md")
    parser.add_argument("--min-runs", type=int, default=5, help="Re-assessment run-count trigger (default 5)")
    parser.add_argument("--by-date", help="Re-assessment date trigger YYYY-MM-DD (default: today + 21d)")
    parser.add_argument("--aiops-queue-dir",
                        help="Path to the aiops-queue project (default: resolved relative to "
                             "this script — projects/aiops-queue)")
    parser.add_argument("--apply", action="store_true", help="Write changes (default: dry-run)")
    args = parser.parse_args()
    try:
        result = main(args)
        print(json.dumps(result, indent=2))
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)
