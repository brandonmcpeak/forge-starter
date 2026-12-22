---
release: core
---
# Synthesis Panel

The synthesis panel is a multi-agent review layer that runs after `forge-build`
completes, before publish. It catches design issues that single-pass review misses.

**Unanimous approval required.** All agents that activate must vote APPROVE.
Any REJECT routes back to `forge-evolve`. Max 3 iteration rounds before human escalation (was 5 until 2026-12-10; producer-reviewer loops past 2 to 3 rounds rarely converge, per revfactory and `patterns.md` § Agent-team shapes).

## Agents

| Agent | Role | Activates |
|---|---|---|
| **Design** | Architecture, structure, scope, tier fit | Always |
| **Usability** | Trigger phrases, activation quality, UX of the skill | Always |
| **Evolution** | Longevity, timelessness, model coupling, API coupling | Always |
| **Script** | Script quality, security surface, shell safety | Only when `scripts/` is non-empty |

Each agent produces a structured JSON verdict (see format below). The orchestrator
(`panel_review.py`) collects votes and enforces the unanimity rule.

## Timelessness Gate (Evolution Agent)

The Evolution agent scores **timelessness** on a 1–10 scale. This is a **hard gate**:
if the score is < 7, the panel cannot approve regardless of other votes.

**Timelessness axes (each scored 0–10, averaged):**

| Axis | What it measures | High-risk signals |
|---|---|---|
| **Model-version coupling** | Does the skill break if the model improves? | Mentions specific model behaviors, prompt-pattern hacks, workarounds for known model limits |
| **API coupling** | Does the skill break if an external API changes? | Hardcoded API endpoints, field names, version strings, format assumptions |
| **File-format coupling** | Does the skill break if input/output formats evolve? | Assumes specific JSON shapes, CSV column names, doc structures |
| **Prompt-pattern coupling** | Does the skill rely on a specific invocation pattern that may change? | Relies on exact slash command syntax, specific hook names, precise activation phrases that could conflict |

**Scoring rubric:**

| Score | Meaning |
|---|---|
| 9–10 | Wraps stable primitives (POSIX, well-established specs). Effectively timeless. |
| 7–8 | Minor version coupling acceptable — references things that change slowly. Low maintenance burden. |
| 5–6 | Moderate coupling — will likely need an update within 6–12 months. |
| 3–4 | High coupling — will break when upstream changes. |
| 1–2 | Extremely fragile — may already be wrong. |

Threshold: **≥7 required.** Skills scoring 5–6 can be approved with an explicit
`staleness_exempt_reason` in frontmatter documenting why coupling is intentional and
accepted. Skills scoring ≤4 must be evolved before the panel can pass.

## Verdict Format

Each agent returns a JSON object:

```json
{
  "agent": "evolution",
  "vote": "APPROVE",
  "timelessness_score": 8,
  "timelessness_breakdown": {
    "model_version_coupling": 8,
    "api_coupling": 9,
    "file_format_coupling": 8,
    "prompt_pattern_coupling": 7
  },
  "issues": [],
  "notes": "Score slightly reduced on prompt-pattern axis: skill references slash command syntax that may evolve. Risk is low given how stable these patterns have been."
}
```

For REJECT votes, `issues` contains at least one item:

```json
{
  "agent": "usability",
  "vote": "REJECT",
  "issues": [
    {
      "severity": "BLOCKING",
      "description": "Only 2 trigger phrases defined — minimum is 3.",
      "suggestion": "Add at least one more trigger phrase covering the 'how do I...' phrasing pattern."
    }
  ],
  "notes": "Skill intent is clear but discovery will be poor without additional triggers."
}
```

## Panel Orchestration (panel_review.py)

`panel_review.py` coordinates agent execution and enforces the panel rules:

1. Load the skill from `<skill-path>/SKILL.md`
2. Determine which agents activate (Script agent only if `scripts/` is non-empty)
3. Run each agent as a Task-tool subagent with its agent definition (from `agents/`)
4. Collect all verdicts into `panel-verdict.json` in the skill directory
5. Apply rules:
   - If timelessness_score < 7: PANEL_FAIL with `reason: timelessness_gate`
   - If any vote is REJECT: PANEL_FAIL with `reason: unanimous_not_met`
   - If all votes are APPROVE and timelessness ≥ 7: PANEL_PASS
6. On PANEL_FAIL: increment iteration count; if iteration_count >= 3, escalate to human
7. On PANEL_PASS: write `panel-verdict.json`, return pass status to caller

```bash
# Manual panel review
python3 forge/scripts/panel_review.py skills/my-skill/

# With panel flag (used internally by forge-build at Tier 3-4)
python3 forge/scripts/panel_review.py skills/my-skill/ --panel
```

## Cost Control

The panel is **gated by tier and flags**:

| Tier | Default behavior | Override |
|---|---|---|
| Tier 1–2 | Panel skipped unless `--panel` flag passed | `/forge build --panel` forces it |
| Tier 3–4 | Panel runs automatically | `--skip-panel` to bypass (not recommended) |

Full panel execution ≈ 4× Task-tool cost of a standard build. For quick iteration
on Tier 1–2 skills, the validator's 3–5 trigger rule and security scan run regardless —
only the multi-agent verdict is deferred.

## Iteration Limit

On PANEL_FAIL, the workflow routes back to `forge-evolve`. The panel tracks
iteration count in `panel-verdict.json`:

```json
{
  "status": "PANEL_FAIL",
  "iteration": 2,
  "max_iterations": 3,
  "reason": "unanimous_not_met",
  "failing_agent": "evolution",
  "timelessness_score": 5
}
```

If `iteration >= 3` and the panel still fails:
1. Panel stops routing automatically
2. Where a ticket queue exists, `aiops_emit.py` creates a P2 issue: `type: issue, tags: [quality-gate, panel-fail], priority: p2`
3. User receives an escalation message with the full verdict and a suggestion to redesign
   the failing dimension

## Panel Agent Definitions

Agent prompts live in `agents/forge-panel-*.md`. Each defines:

- **Role and scope** of this agent's review lens
- **What to look for** (acceptance criteria and anti-patterns)
- **Verdict schema** the agent must return

See individual agent files:
- `agents/forge-panel-design.md`
- `agents/forge-panel-usability.md`
- `agents/forge-panel-evolution.md`
- `agents/forge-panel-script.md`
