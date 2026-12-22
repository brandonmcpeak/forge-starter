---
release: core
name: forge-build
description: "Makes the thing: a skill, rule, helper, automatic step, connected tool or memory entry. Use for \"make me a skill that...\"."
---

# Harness Component Builder — Scaffold & Generate

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

**A plain correction ("it keeps doing X", "stop doing Y") is a RULE.** Check that no rule already says it, draft one short rule, show it, and on their yes write it to the rule home (see `forge/references/per-layer/build-rule.md`). Skip the steps below, unless a rule router exists.
**Never ask the user to pick a layer or a tier.** Decide it, and say it in plain words.

## Layer Awareness

This sub-skill operates across the 6 harness layers (hook, rule, skill, agent, mcp, memory).

### How to dispatch

1. Resolve the layer from `--layer <hook|rule|skill|agent|mcp|memory>` flag, or from the user's intent (route through `forge-triage` if ambiguous). Default for back-compat: `--layer skill`.
2. Load `forge/references/per-layer/build-<layer>.md` for layer-specific scaffolding mechanics.
3. Load the matching template family at `forge/assets/templates/<layer>/`.
4. Spawn the appropriate writer sub-agent (`forge-<layer>-writer`, defined in `agents/forge-<layer>-writer.md`) to draft the component body. Writers bypass parent hooks and embed output-discipline reminders inline.
5. Drop scaffolded output into `staging/<layer>/` for validator review before promotion to its live location.

### Layer applicability for this sub-skill

Full coverage on all 6 layers (✅ hook / ✅ rule / ✅ skill / ✅ agent / ✅ mcp / ✅ memory).

**Loops (composite, 2026-10-02):** ✅ glue only. `--layer loop` loads `forge/references/per-layer/build-loop.md`: prompt file in git, plist from `forge/assets/templates/loop/launchd-agent-template.plist`, registry row, bare-environment dry run, and a close-out gated on `forge/scripts/loop_receipt.py` returning ok. Forge does not generate runner code; the owning repo or the shared loop runner does.

## Process

### Step 0: Phase-0 Triage Gate (unless --no-triage)

Before any scaffolding work, run the triage gate to check for existing coverage.
Skip this step only if the user passed `--no-triage` or said "build a new skill" explicitly.

```bash
# Rebuild cache if stale, then check intent
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/ecosystem_index.py" --refresh 2>/dev/null || true
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/triage_intent.py" "<intent>" --json
```

Route based on `decision` field:
- `USE_EXISTING` → present the existing skill; do not scaffold unless user overrides
- `IMPROVE` → route to `forge-evolve` instead
- `COMPOSE` → route to `forge-plan` with compose context
- `CLARIFY` → ask a clarifying question, re-run triage with refined intent
- `CREATE` → proceed to Step 1 below

See `skills/forge-triage/SKILL.md` for the full triage process and user-facing messages.

### Step 0.5: Correctness Pre-mortem Gate

Before scaffolding, confirm the **correctness pre-mortem** exists (produced by `forge-plan` Step 3.5): what "correct" means for this component, the evidence it must produce per claim, the cost-of-wrong vs cost-of-staying-silent asymmetry, and the escalation boundary as a declared field. If building without a plan (`--no-triage` / direct build), run it inline now. Do not scaffold a component whose correct behavior is undefined — this is the upstream guard against premature-solutioning (`forge/references/guardrails.md`). Skip only for pure deterministic transforms (lint/format/validate).

### Step 1: Gather Inputs

Determine what we're building from:
- **Plan document**: Output from `/forge plan` (preferred)
- **Description**: Natural language description of the skill
- **Existing skill**: Path to a skill to use as foundation

If no plan exists, run a quick planning pass (ask 3 key questions; ask a plain-language user only the first, and settle the other two yourself):
1. What does the skill do? (1-2 sentences)
2. What commands should it have? (list)
3. Does it need scripts or external tools? (yes/no)

### Step 2: Generate Frontmatter

The most critical step. The description field determines activation.

**Framework for writing descriptions:**

```
[Capability statement] + [Detailed capabilities] + [Trigger phrases]
```

**Rules:**
- Under 1024 characters total
- No XML angle brackets (< >)
- Include 5-10 trigger phrases users would say
- Mention file types if relevant
- Add negative triggers if risk of over-triggering

**Use `forge/references/description-guide.md` for the full framework.**

### Step 3: Write Main SKILL.md

Structure the body following this template:

```markdown
# [Skill Name] -- [Tagline]

[1-2 sentence overview]

## Quick Reference

| Command | What it does |
|---------|-------------|
| /name cmd1 | Description |
| /name cmd2 | Description |

## Orchestration Logic

[How commands route to sub-skills]
[Decision trees for conditional routing]

## [Domain-Specific Section]

[Core rules, thresholds, quality gates]

## Reference Files

[List of on-demand reference files]

## Sub-Skills

[List of sub-skills with one-line descriptions]
```

**Critical SKILL.md rules:**
- Under 500 lines
- Under 5000 tokens
- Actionable instructions (not vague)
- Include error handling
- Link references, don't inline them
- No version/changelog section in the body: version history goes in `references/changelog.md`
  (`init_component.py` scaffolds it; convention in `forge/references/anatomy.md`)

### Step 4: Generate Sub-Skills (Tier 3-4)

For each sub-skill, generate a SKILL.md with:

```yaml
---
name: parent-child
description: >
  [What it does]. Use when user says "[trigger 1]", "[trigger 2]",
  "[trigger 3]", or "[trigger 4]".
---
```

**Sub-skill body guidelines:**
- Self-contained instructions for ONE workflow
- Cross-reference other sub-skills by name (not inline their content)
- Reference shared files in the parent skill's `references/` directory
- Include explicit input/output definitions

### Step 5: Generate Scripts (Tier 2-4)

For each script:

```python
#!/usr/bin/env python3
"""
Purpose: [What this script does]
Input: [Expected input format]
Output: [Expected output format]
Usage: python3 scripts/script_name.py [args]
"""

import argparse
import json
import sys
from typing import Any


def main(args: argparse.Namespace) -> dict[str, Any]:
    """Main execution function."""
    # Validate inputs
    # Do the work
    # Return structured output
    pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="[Script description]")
    parser.add_argument("input", help="[Input description]")
    parser.add_argument("--output", "-o", help="Output file path")
    args = parser.parse_args()

    try:
        result = main(args)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)
```

**Script rules:**
- One script, one responsibility
- CLI interface with argparse
- Structured JSON output
- Clear error messages
- No dependencies beyond stdlib when possible

### Step 6: Generate Reference Files

For each reference file:
- Focus on ONE topic
- Under 200 lines
- Include concrete examples
- Use tables for thresholds and specifications
- Mark with "Load on-demand" in parent SKILL.md

### Step 6.5: Assessment Instrumentation (optional)

If the skill makes a judgment whose quality is not self-evident from its output, runs repeatedly, and has a "did it help?" an operator can answer in one breath, make it **self-evidencing**: inject a run-log + operator-verdict block and, where an AIOps queue folder sits beside the Forge folder (`ls "${CLAUDE_SKILL_DIR}/../../.."`), scaffold a paired re-assessment queue entry (not a personal to-do: a skill's own performance re-assessment is a build-outcome observation, 2026-09-16). No queue → the run-log block goes in and the entry is only printed; tell the user when to look back instead.

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/instrument_skill.py" <skill-path> --apply   # omit --apply for a dry-run
```

This appends the run-log section (`forge/assets/instrumentation/skill-run-log-section.md`) to the new SKILL.md and, where the queue exists, writes the entry there (id resolved via that queue's own `next-id.sh`). The run-log uses the shared envelope (`forge/assets/run-log.schema.json`), so `forge-eval` and other tools read the same format. Full doctrine: `forge/references/assessment-instrumentation.md`. Skip for pure-mechanical skills (the verdict is noise there).

### Step 7: Generate Agent Definitions (Tier 4)

Agent files use YAML frontmatter (different from skills):

```markdown
---
name: [skill-name]-[role]
description: >
  [What this agent analyzes].
  <example>User says: "[trigger]"</example>
model: inherit
color: blue
tools:
  - Read
  - Grep
  - Glob
---

You are a [role] specialist.

## Your Role
[What this agent does]

## Process
1. [Steps...]

## Output Format
Return structured markdown with findings and recommendations.
```

**Key differences from skills:** Agent `name` is 3-50 chars, descriptions CAN use
`<example>` blocks, agent-only fields include `tools`, `color`, `permissionMode`,
`maxTurns`, `memory`. Body becomes the system prompt (second person).

### Step 8: Generate Install Script

Create `install.sh` that copies files to `~/.claude/skills/` and `~/.claude/agents/`.

If it is only for this user, skip the script: after Step 9 passes, and on their yes, copy the files there yourself. They never need a terminal. (Other layers go live through `forge/references/per-layer/publish-<layer>.md`.)

### Step 9: Validate

Run the full gate sequence on the generated skill:

```bash
# Structural validation
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" <path>

# Security scan (blocks publish on HIGH)
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/security_scan.py" <path>

# Synthesis panel (auto at Tier 3-4; add --panel flag at Tier 1-2)
# panel_review.py emits prompt files; review sub-skill runs them as Task agents
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/panel_review.py" <path> [--panel]
```

Resolve any blocking issues before proceeding to Step 10.

### Step 9.5: Register it (MANDATORY for the skill layer, where a registry exists)

This step runs only when the script below exists; if it does not, this setup keeps no skills registry, so go to Step 10. Check with `ls` in the shell, not with Read or Glob: through a linked skill folder those two can say a file is missing when it is there. A skill that reaches `~/.claude/skills/` without a `SKILLS_REGISTRY.md` row is not done. Add the
row, then **prove it**:

```bash
python3 "${CLAUDE_SKILL_DIR}/../../../skills-library/scripts/registry_drift.py"        # must exit 0
```

Match the target section's own column schema — sections differ in width (the Forge table is 5
columns, a custom-skills table is 6 with a Source Bundle column). The script reports `unregistered`,
`orphaned`, and `duplicate` rows; all three must be empty.

**Why this is a step and not a reminder.** "Always update the registry" is easy to write down and
easy to skip. Without a step that runs it, the list drifts away from what is really installed.

### Step 10: Output Summary

Present the user with:
1. Generated file tree
2. Key files and their purposes
3. Installation instructions
4. Suggested test queries (3 that should trigger, 3 that should NOT)
5. Next steps (test, iterate, publish)
6. **Registry row added + `registry_drift.py` exit 0** (skill layer, only when Step 9.5 ran)

## Scaffolding Command

For quick scaffolding (`--path` must be a folder that already exists):
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/init_component.py" <skill-name> --tier <1-4> --path <output-path>
```

The skill name is **positional** — there is no `--layer` or `--name` flag. Add `--sub <a,b,c>` for
Tier 3+ sub-skills. This creates the full directory structure with placeholder content.
