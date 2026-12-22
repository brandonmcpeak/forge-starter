#!/usr/bin/env python3
# release: core
"""
Purpose: Orchestrate the Forge synthesis panel review.
         Reads SKILL.md, determines which agents activate, emits structured
         prompt files for each agent, collects verdicts, and enforces unanimity.
Input:   Path to a skill directory
Output:  panel-verdict.json in the skill directory + console summary
Usage:
  python3 scripts/panel_review.py skills/my-skill/
  python3 scripts/panel_review.py skills/my-skill/ --panel    (explicit flag, same behavior)
  python3 scripts/panel_review.py skills/my-skill/ --dry-run  (emit prompts only, no verdict)

Exit codes:
  0 — PANEL_PASS
  1 — PANEL_FAIL (unanimity not met or timelessness gate failed)
  2 — error (bad path, missing SKILL.md)

Note: This script prepares structured review prompts but does NOT invoke Claude
directly. Actual agent review is orchestrated by the forge-review sub-skill,
which runs this script and then uses the Task tool with each prompt file.
In standalone mode (--dry-run), it emits prompts to review-prompts/ for manual use.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TIMELESSNESS_THRESHOLD = 7  # Hard gate — must score ≥7 to pass
MAX_ITERATIONS = 3  # producer-reviewer cap; revfactory caps at 2 to 3 (after-sweep 2026-12-10; was 5)

# Panel agents and when they activate
PANEL_AGENTS = [
    {
        "id": "design",
        "name": "Design Agent",
        "agent_file": "forge-panel-design.md",
        "activates": "always",
        "primary_lenses": ["activation_boundary", "composability", "inversion"],
    },
    {
        "id": "usability",
        "name": "Usability Agent",
        "agent_file": "forge-panel-usability.md",
        "activates": "always",
        "primary_lenses": ["persona", "regression_questioning", "signal_to_noise"],
    },
    {
        "id": "evolution",
        "name": "Evolution Agent",
        "agent_file": "forge-panel-evolution.md",
        "activates": "always",
        "primary_lenses": ["prompt_pattern_fragility", "spec_authority", "second_order"],
    },
    {
        "id": "script",
        "name": "Script Agent",
        "agent_file": "forge-panel-script.md",
        "activates": "scripts_present",
        "primary_lenses": ["error_path", "minimum_footprint", "inversion"],
    },
]


def _skill_has_scripts(skill_dir: Path) -> bool:
    scripts_dir = skill_dir / "scripts"
    if not scripts_dir.exists():
        return False
    return any(scripts_dir.rglob("*.py")) or any(scripts_dir.rglob("*.sh"))


def _read_skill_md(skill_dir: Path) -> str:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return ""
    return skill_md.read_text(encoding="utf-8")


def _parse_name(skill_content: str) -> str:
    m = re.search(r"^name\s*:\s*(.+)$", skill_content, re.MULTILINE)
    if m:
        return m.group(1).strip().strip("\"'")
    return "unknown"


def _load_iteration_count(verdict_path: Path) -> int:
    if not verdict_path.exists():
        return 0
    try:
        data = json.loads(verdict_path.read_text())
        return int(data.get("iteration", 0))
    except (json.JSONDecodeError, OSError, ValueError):
        return 0


def _build_agent_prompt(
    agent: dict[str, Any],
    skill_name: str,
    skill_content: str,
    agents_dir: Path,
    references_dir: Path,
) -> str:
    """
    Build the full review prompt for an agent by combining:
    1. The agent definition (from agents/)
    2. The skill content to review
    3. The verdict JSON schema the agent must return
    """
    # Try to load agent definition file
    agent_def_path = agents_dir / agent["agent_file"]
    if agent_def_path.exists():
        agent_def = agent_def_path.read_text(encoding="utf-8")
    else:
        agent_def = f"# {agent['name']}\n\nAgent definition not found at {agent_def_path}.\n"

    # Try to load thinking lenses reference
    lenses_path = references_dir / "thinking-lenses.md"
    lenses_excerpt = ""
    if lenses_path.exists():
        lenses_content = lenses_path.read_text(encoding="utf-8")
        # Extract only the lenses relevant to this agent
        lenses_excerpt = f"\n## Relevant Thinking Lenses\n\nFocus on: {', '.join(agent['primary_lenses'])}\n\n{lenses_content[:2000]}"

    verdict_schema = _verdict_schema(agent["id"])

    prompt = f"""{agent_def}

---

## Skill Under Review: `{skill_name}`

```yaml
{skill_content[:6000]}
```
{lenses_excerpt}

---

## Your Task

Review the skill above from the perspective of the {agent['name']}.
Apply your primary lenses: {', '.join(agent['primary_lenses'])}.

Return ONLY a JSON object matching this schema:

```json
{verdict_schema}
```

Rules:
- `vote` must be exactly "APPROVE" or "REJECT"
- `issues` must be non-empty if vote is "REJECT"
- Each issue must have: severity ("BLOCKING" or "ADVISORY"), description, suggestion
- `notes` is free-form, 1-3 sentences
- If you are the Evolution agent, `timelessness_score` and `timelessness_breakdown` are required
- Do not include any text outside the JSON object
"""
    return prompt


def _verdict_schema(agent_id: str) -> str:
    base = {
        "agent": agent_id,
        "vote": "APPROVE | REJECT",
        "issues": [
            {
                "severity": "BLOCKING | ADVISORY",
                "description": "...",
                "suggestion": "..."
            }
        ],
        "notes": "..."
    }
    if agent_id == "evolution":
        base["timelessness_score"] = "1-10"
        base["timelessness_breakdown"] = {
            "model_version_coupling": "1-10",
            "api_coupling": "1-10",
            "file_format_coupling": "1-10",
            "prompt_pattern_coupling": "1-10"
        }
    return json.dumps(base, indent=2)


def _validate_verdict(verdict: dict[str, Any], agent_id: str) -> list[str]:
    """Return list of validation errors in the verdict structure."""
    errors = []
    if verdict.get("vote") not in ("APPROVE", "REJECT"):
        errors.append(f"vote must be APPROVE or REJECT, got: {verdict.get('vote')!r}")
    if verdict.get("vote") == "REJECT" and not verdict.get("issues"):
        errors.append("REJECT vote must include at least one issue")
    if agent_id == "evolution":
        score = verdict.get("timelessness_score")
        if score is None:
            errors.append("evolution agent must provide timelessness_score")
        elif not (isinstance(score, (int, float)) and 1 <= score <= 10):
            errors.append(f"timelessness_score must be 1-10, got: {score!r}")
    return errors


def _aggregate_verdicts(
    verdicts: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Aggregate individual agent verdicts into a panel result.
    Returns dict with: status, reason, timelessness_score, failing_agent, verdicts
    """
    # Check timelessness gate first
    evolution_verdict = next((v for v in verdicts if v.get("agent") == "evolution"), None)
    timelessness_score = None
    if evolution_verdict:
        timelessness_score = evolution_verdict.get("timelessness_score")
        if timelessness_score is not None and timelessness_score < TIMELESSNESS_THRESHOLD:
            return {
                "status": "PANEL_FAIL",
                "reason": "timelessness_gate",
                "timelessness_score": timelessness_score,
                "failing_agent": "evolution",
                "verdicts": verdicts,
            }

    # Check unanimity
    for verdict in verdicts:
        if verdict.get("vote") == "REJECT":
            return {
                "status": "PANEL_FAIL",
                "reason": "unanimous_not_met",
                "timelessness_score": timelessness_score,
                "failing_agent": verdict.get("agent"),
                "verdicts": verdicts,
            }

    return {
        "status": "PANEL_PASS",
        "reason": "all_approved",
        "timelessness_score": timelessness_score,
        "failing_agent": None,
        "verdicts": verdicts,
    }


def run_panel(
    skill_dir: Path,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Prepare panel review. In normal mode, emits prompt files to review-prompts/.
    Returns the panel configuration (not a verdict — verdict requires Task tool invocation).

    In a full Forge session, the forge-review sub-skill reads these prompts
    and runs each agent as a Task-tool subagent, then calls collect_verdicts().
    """
    skill_content = _read_skill_md(skill_dir)
    if not skill_content:
        return {"error": f"SKILL.md not found at {skill_dir}"}

    skill_name = _parse_name(skill_content)
    has_scripts = _skill_has_scripts(skill_dir)

    # Locate agents/ and references/ relative to this script
    scripts_dir = Path(__file__).resolve().parent
    project_root = scripts_dir.parent.parent  # forge/ (the project root)
    agents_dir = project_root / "agents"
    references_dir = scripts_dir.parent / "references"

    # Determine active agents
    active_agents = [
        a for a in PANEL_AGENTS
        if a["activates"] == "always" or (a["activates"] == "scripts_present" and has_scripts)
    ]

    # Build prompts
    prompts_dir = skill_dir / "review-prompts"
    if not dry_run:
        prompts_dir.mkdir(exist_ok=True)

    prompt_files = []
    for agent in active_agents:
        prompt = _build_agent_prompt(
            agent, skill_name, skill_content, agents_dir, references_dir
        )
        prompt_file = prompts_dir / f"panel-{agent['id']}.md"
        if not dry_run:
            prompt_file.write_text(prompt, encoding="utf-8")
        prompt_files.append(str(prompt_file))

    return {
        "skill_name": skill_name,
        "skill_dir": str(skill_dir),
        "has_scripts": has_scripts,
        "active_agents": [a["id"] for a in active_agents],
        "prompts_dir": str(prompts_dir),
        "prompt_files": prompt_files,
        "dry_run": dry_run,
        "status": "prompts_ready" if not dry_run else "dry_run",
    }


def collect_verdicts(
    skill_dir: Path,
    verdict_jsons: list[str],  # list of raw JSON strings from agent outputs
    iteration: int = 1,
) -> dict[str, Any]:
    """
    Parse and aggregate agent verdict JSONs into a final panel verdict.
    Writes panel-verdict.json to skill_dir.
    """
    verdicts = []
    parse_errors = []

    for i, raw in enumerate(verdict_jsons):
        try:
            # Extract JSON if wrapped in markdown code fences
            m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
            json_str = m.group(1) if m else raw.strip()
            verdict = json.loads(json_str)
            agent_id = verdict.get("agent", f"agent_{i}")
            errors = _validate_verdict(verdict, agent_id)
            if errors:
                parse_errors.append({"agent": agent_id, "errors": errors})
            else:
                verdicts.append(verdict)
        except (json.JSONDecodeError, AttributeError) as e:
            parse_errors.append({"agent": f"agent_{i}", "errors": [str(e)]})

    if parse_errors:
        result = {
            "status": "PANEL_ERROR",
            "reason": "verdict_parse_failure",
            "parse_errors": parse_errors,
            "iteration": iteration,
        }
    else:
        result = _aggregate_verdicts(verdicts)
        result["iteration"] = iteration
        result["max_iterations"] = MAX_ITERATIONS
        result["timestamp"] = datetime.now(timezone.utc).isoformat()

    verdict_path = skill_dir / "panel-verdict.json"
    verdict_path.write_text(json.dumps(result, indent=2))

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Forge synthesis panel review orchestrator"
    )
    parser.add_argument("path", help="Path to skill directory")
    parser.add_argument(
        "--panel",
        action="store_true",
        help="Explicit panel flag (same behavior as default, kept for caller compatibility)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Emit prompt files without writing to skill directory",
    )
    parser.add_argument(
        "--collect",
        metavar="VERDICT_FILE",
        action="append",
        help="Collect verdict from file (can be repeated per agent); triggers aggregation",
    )
    args = parser.parse_args()

    skill_dir = Path(args.path).resolve()
    if not skill_dir.is_dir():
        print(json.dumps({"error": f"Not a directory: {args.path}"}), file=sys.stderr)
        sys.exit(2)

    if args.collect:
        # Collect mode: read verdict files and aggregate
        verdict_jsons = []
        for vf in args.collect:
            try:
                verdict_jsons.append(Path(vf).read_text())
            except OSError as e:
                print(json.dumps({"error": f"Cannot read {vf}: {e}"}), file=sys.stderr)
                sys.exit(2)
        existing_iteration = _load_iteration_count(skill_dir / "panel-verdict.json")
        result = collect_verdicts(skill_dir, verdict_jsons, iteration=existing_iteration + 1)
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["status"] == "PANEL_PASS" else 1)
    else:
        # Prepare mode: build prompts
        result = run_panel(skill_dir, dry_run=args.dry_run)
        print(json.dumps(result, indent=2))
        if "error" in result:
            sys.exit(2)
        sys.exit(0)
