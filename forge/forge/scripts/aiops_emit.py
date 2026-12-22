#!/usr/bin/env python3
# release: core
"""
Purpose: Write a Forge event to the /aiops queue, where the setup has one. No queue folder at the
         default location: nothing is written, and the script says so (exit 3).
         Called automatically by Forge gates at defined trigger points.
         Also usable as a standalone CLI for manual queue entries.
Input:   Type, title, tags, priority, body text
Output:  AIOPS-NNN_kebab-title.md in the aiops-queue/queue/ directory
         Prints the created file path and ID to stdout as JSON.
Usage:
  python3 forge/scripts/aiops_emit.py \\
    --type issue \\
    --title "Security scan HIGH: hardcoded token in my-skill" \\
    --tags "security,skill-gap" \\
    --priority p1-critical \\
    --body "Details of the finding..."

  python3 forge/scripts/aiops_emit.py --dry-run --type issue --title "test"

Environment:
  AIOPS_QUEUE_PATH — override default queue directory path

Exit codes:
  0 — entry created (or dry run)
  1 — error
  2 — blocked (should not happen here, but consistent with other Forge scripts)
  3 — skipped: this setup has no ticket queue, nothing written
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


# Default queue location, resolved relative to the repo root.
# _SCRIPT_DIR is <repo>/forge/scripts; its parents[3] is the repo root.
# Override with the AIOPS_QUEUE_PATH env var when running outside that tree.
_SCRIPT_DIR = Path(__file__).resolve().parent
_AIOPS_ROOT = _SCRIPT_DIR.parents[3]  # = repo root
DEFAULT_QUEUE_PATH = _AIOPS_ROOT / "projects" / "aiops-queue" / "queue"

AIOPS_QUEUE_PATH = Path(os.environ.get("AIOPS_QUEUE_PATH", str(DEFAULT_QUEUE_PATH)))

VALID_TYPES = {"issue", "goal"}
PRIORITY_MAP = {
    "p1": "p1-critical",
    "p2": "p2-high",
    "p3": "p3-medium",
    "p4": "p4-low",
    "p1-critical": "p1-critical",
    "p2-high": "p2-high",
    "p3-medium": "p3-medium",
    "p4-low": "p4-low",
}

# Trigger definitions (from plan — 9 auto-emission points)
TRIGGER_CONFIGS = {
    "triage_duplicate": {
        "type": "issue",
        "tags": ["duplication", "triage"],
        "priority": "p3-medium",
        "description": "User attempted to create a duplicate skill. Triage returned USE_EXISTING but user proceeded.",
    },
    "panel_fail": {
        "type": "issue",
        "tags": ["quality-gate", "panel-fail"],
        "priority": "p2-high",
        "description": "Synthesis panel failed to reach unanimous approval after iteration.",
    },
    "timelessness_low": {
        "type": "issue",
        "tags": ["timelessness", "evolve-needed"],
        "priority": "p3-medium",
        "description": "Skill timelessness score below 7 threshold.",
    },
    "security_high": {
        "type": "issue",
        "tags": ["security", "skill-gap"],
        "priority": "p1-critical",
        "description": "Security scan found HIGH-severity finding. Publish blocked.",
    },
    "validator_error": {
        "type": "issue",
        "tags": ["bug", "forge-validator"],
        "priority": "p2-high",
        "description": "Skill validator returned structural error.",
    },
    "eval_regression": {
        "type": "issue",
        "tags": ["eval-regression"],
        "priority": "p2-high",
        "description": "Eval pipeline regression detected.",
    },
    "activation_miss": {
        "type": "issue",
        "tags": ["activation-miss", "trigger-tuning"],
        "priority": "p3-medium",
        "description": "User reported activation miss (skill didn't fire when expected).",
    },
    "upstream_adoption": {
        "type": "goal",
        "tags": ["upstream-adoption"],
        "priority": "p3-medium",
        "description": "Upstream gap report recommends adoption.",
    },
    "staleness": {
        "type": "goal",
        "tags": ["staleness", "refresh"],
        "priority": "p4-low",
        "description": "Skill staleness threshold exceeded.",
    },
}


def _next_id(queue_dir: Path) -> str:
    """Find the next available AIOPS-NNN ID."""
    if not queue_dir.exists():
        return "AIOPS-001"
    existing = [f.name for f in queue_dir.glob("AIOPS-*.md")]
    nums = []
    for name in existing:
        m = re.match(r"AIOPS-(\d+)", name)
        if m:
            nums.append(int(m.group(1)))
    next_num = max(nums, default=0) + 1
    return f"AIOPS-{next_num:03d}"


def _kebab(title: str, max_len: int = 50) -> str:
    """Convert title to kebab-case filename slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:max_len]


def _format_tags(tags_input: str | list) -> str:
    """Format tags as YAML list."""
    if isinstance(tags_input, str):
        tags = [t.strip() for t in tags_input.split(",") if t.strip()]
    else:
        tags = list(tags_input)
    return "[" + ", ".join(tags) + "]"


def emit(
    entry_type: str,
    title: str,
    tags: str | list,
    priority: str,
    body: str,
    affected_systems: str | list | None = None,
    queue_dir: Path = AIOPS_QUEUE_PATH,
    dry_run: bool = False,
) -> dict:
    """
    Create an AIOPS queue entry.

    Returns dict with: id, path, status (created | dry_run | error)
    """
    if entry_type not in VALID_TYPES:
        return {"status": "error", "message": f"Invalid type '{entry_type}'. Must be: {VALID_TYPES}"}

    # Normalize priority
    priority_normalized = PRIORITY_MAP.get(priority, "p3-medium")

    # Generate ID and filename
    if not dry_run:
        aiops_id = _next_id(queue_dir)
    else:
        aiops_id = "AIOPS-DRY"

    kebab_title = _kebab(title)
    filename = f"{aiops_id}_{kebab_title}.md"

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

    tags_yaml = _format_tags(tags)
    if affected_systems:
        if isinstance(affected_systems, str):
            systems = [s.strip() for s in affected_systems.split(",") if s.strip()]
        else:
            systems = list(affected_systems)
        systems_yaml = "[" + ", ".join(systems) + "]"
        systems_line = f"affected-systems: {systems_yaml}"
    else:
        systems_line = "affected-systems: [forge]"

    content = f"""---
id: {aiops_id}
type: {entry_type}
status: inbox
priority: {priority_normalized}
title: "{title}"
created: {now}
updated: {now}
tags: {tags_yaml}
{systems_line}
resolution-ref: null
---

{body.strip()}
"""

    if dry_run:
        return {
            "status": "dry_run",
            "id": aiops_id,
            "filename": filename,
            "content": content,
        }

    # The default path is only a guess from this file's location. If it is not there, this setup has
    # no queue: do not create one. An explicit --queue or AIOPS_QUEUE_PATH is still created as before.
    if queue_dir == DEFAULT_QUEUE_PATH and "AIOPS_QUEUE_PATH" not in os.environ and not queue_dir.exists():
        return {"status": "skipped", "message": "This setup has no ticket queue; nothing was written."}

    queue_dir.mkdir(parents=True, exist_ok=True)
    entry_path = queue_dir / filename
    entry_path.write_text(content)

    return {
        "status": "created",
        "id": aiops_id,
        "path": str(entry_path),
        "filename": filename,
    }


# --- Convenience wrappers for Forge's 9 trigger points ---

def emit_triage_duplicate(skill_intent: str, matched_skill: str, confidence: float, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["triage_duplicate"]
    return emit(
        entry_type=cfg["type"],
        title=f"Duplicate skill attempt: {skill_intent[:60]}",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

User attempted to create a skill for '{skill_intent}' despite triage returning USE_EXISTING.

**Matched existing skill:** `{matched_skill}` (confidence: {confidence:.1f}%)
**Intent:** {skill_intent}

## Expected Behavior

Triage gate should surface the duplicate cleanly. If the user consistently overrides,
the existing skill may have gaps that need closing.

## Suggested Action

Review `{matched_skill}` against the user's stated intent. If there's a real gap,
run `/forge evolve {matched_skill}` to extend it.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


def emit_panel_fail(skill_name: str, failing_agent: str, reason: str, iteration: int, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["panel_fail"]
    return emit(
        entry_type=cfg["type"],
        title=f"Panel fail: {skill_name} ({failing_agent}, iter {iteration})",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

Synthesis panel failed to reach unanimous approval for `{skill_name}`.

**Failing agent:** {failing_agent}
**Reason:** {reason}
**Iteration:** {iteration}/{5}

## Expected Behavior

All 4 panel agents should APPROVE. Skill should be evolved until panel passes.

## Suggested Action

Run `/forge evolve {skill_name}` addressing the {failing_agent} agent's blocking issues.
Check `{skill_name}/panel-verdict.json` for full verdict details.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


def emit_timelessness_low(skill_name: str, score: float, breakdown: dict, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["timelessness_low"]
    breakdown_text = "\n".join(f"- {k}: {v}/10" for k, v in breakdown.items())
    return emit(
        entry_type=cfg["type"],
        title=f"Timelessness below threshold: {skill_name} ({score}/10)",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

Skill `{skill_name}` timelessness score {score}/10 is below the required ≥7 threshold.

**Breakdown:**
{breakdown_text}

## Expected Behavior

Timelessness ≥7 is required for panel approval. Skill should be redesigned to reduce
coupling before publish.

## Suggested Action

Run `/forge evolve {skill_name}` with focus on the lowest-scoring axes.
See `references/synthesis-panel.md` for the timelessness rubric.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


def emit_security_high(skill_name: str, finding: dict, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["security_high"]
    return emit(
        entry_type=cfg["type"],
        title=f"Security HIGH: {finding.get('description', 'unknown')[:60]} in {skill_name}",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

Security scan found a HIGH-severity finding in `{skill_name}`. Publish is blocked.

**Finding:**
- Source: {finding.get('source', 'unknown')}
- Line: {finding.get('line', '?')}
- Description: {finding.get('description', '')}
- Snippet: `{finding.get('snippet', '')}`

## Expected Behavior

HIGH security findings must be resolved before publish. See `references/security-scan.md`
for resolution guidance per finding type.

## Suggested Action

Fix the finding in `{skill_name}`, re-run `security_scan.py`, then re-attempt publish.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


def emit_validator_error(skill_name: str, issues: list, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["validator_error"]
    issues_text = "\n".join(f"- {i}" for i in issues[:10])
    return emit(
        entry_type=cfg["type"],
        title=f"Validator error: {skill_name}",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

Skill validator returned structural errors for `{skill_name}`.

**Issues ({len(issues)}):**
{issues_text}

## Expected Behavior

`validate_component.py` should pass (score ≥60) before review or publish.

## Suggested Action

Fix the listed issues, then re-run `python3 forge/scripts/validate_component.py <path>`.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


def emit_staleness(skill_name: str, last_verified: str, days_old: int, queue_dir: Path = AIOPS_QUEUE_PATH, dry_run: bool = False) -> dict:
    cfg = TRIGGER_CONFIGS["staleness"]
    return emit(
        entry_type=cfg["type"],
        title=f"Staleness: {skill_name} ({days_old}d since last_verified)",
        tags=cfg["tags"],
        priority=cfg["priority"],
        body=f"""## Description

Skill `{skill_name}` has not been verified in {days_old} days (last_verified: {last_verified}).
Staleness threshold exceeded per `references/staleness-policy.md`.

## Suggested Action

Run the skill against a real use case, then update `last_verified` in SKILL.md frontmatter.
Or mark `staleness_exempt: true` if the skill wraps a stable interface.
""",
        queue_dir=queue_dir,
        dry_run=dry_run,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Emit a Forge event to the /aiops queue")
    parser.add_argument("--type", required=True, choices=list(VALID_TYPES))
    parser.add_argument("--title", required=True)
    parser.add_argument("--tags", default="forge", help="Comma-separated tags")
    parser.add_argument("--priority", default="p3", help="p1/p2/p3/p4 or full form")
    parser.add_argument("--body", default="No details provided.", help="Entry body text")
    parser.add_argument("--systems", default="", help="Comma-separated affected systems")
    parser.add_argument("--queue", default=str(AIOPS_QUEUE_PATH), help="Queue directory path")
    parser.add_argument("--dry-run", action="store_true", help="Print without writing")
    args = parser.parse_args()

    result = emit(
        entry_type=args.type,
        title=args.title,
        tags=args.tags,
        priority=args.priority,
        body=args.body,
        affected_systems=args.systems or None,
        queue_dir=Path(args.queue),
        dry_run=args.dry_run,
    )

    print(json.dumps(result, indent=2))
    if result["status"] == "skipped":
        print(result["message"], file=sys.stderr)
        sys.exit(3)
    sys.exit(0 if result["status"] in ("created", "dry_run") else 1)
