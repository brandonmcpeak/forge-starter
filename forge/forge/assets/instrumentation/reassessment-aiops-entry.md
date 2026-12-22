---
release: core
---
# Template: re-assessment ticket-queue entry (2026-09-16)

Only where the setup has a ticket queue. Written as a whole file to its `queue/` folder when a
skill is instrumented. `instrument_skill.py` resolves `{{AIOPS_ID}}` via the queue's own
`scripts/next-id.sh` (never hand-scanned) and fills `{{SKILL}}`, `{{MIN_RUNS}}`,
`{{BY_DATE}}`, `{{TODAY}}`. The block between the INJECT markers is the entry body; the
markers/this header are not copied.

**Why a queue entry and not a personal reminder.** A skill's own performance re-assessment —
"did N runs of this prove it out?" — is a build/implementation-outcome observation, not a human
commitment. On a personal list, findings like this one crowd out the promises only a person can keep.

<!-- INJECT-START -->
---
id: {{AIOPS_ID}}
type: goal
status: inbox
priority: null
created: {{TODAY}}T00:00:00
updated: {{TODAY}}T00:00:00
tags: [self-evidencing, re-assessment, skill-instrumentation]
affected-systems: [{{SYSTEM}}]
affects-skills: [{{SKILL}}]
affects-rules: []
affects-hooks: []
harness-component: {{SKILL}}
resolution-ref: null
cross-ref:
  origin: "forge/scripts/instrument_skill.py — self-evidencing instrumentation"
---

## Description

`{{SKILL}}` was instrumented as self-evidencing on {{TODAY}} (mechanism A). Its run-log
is at `~/.claude/logs/{{SKILL}}-runs.jsonl`. This entry is the re-assessment trigger: on
**`{{MIN_RUNS}}` runs OR {{BY_DATE}}** (whichever comes first), read the log and decide.

## Why it passes the admission bar

**1 — Recurrence or real cost.** Every instrumented skill gets exactly one of these; the class
recurs by construction, and an un-read run-log is instrumentation that cost tokens for no signal.

**2 — Behavior change.** The verdict changes what happens to the skill: promote (graduate / lock
in), iterate (`/forge evolve {{SKILL}}`), or descope (narrow or retire) — never a no-op read.

## Action

```bash
python3 forge/scripts/reassessment_check.py ~/.claude/logs/{{SKILL}}-runs.jsonl \
  --min-runs {{MIN_RUNS}} --by-date {{BY_DATE}}
```
Act on the verdict it emits. Resolve this entry (`status: resolved` + `RESOLUTIONS.md` row) with
the verdict and what was done.

## Evidence

- Run-log: `~/.claude/logs/{{SKILL}}-runs.jsonl`
- Instrumentation doctrine: `forge/references/assessment-instrumentation.md`
<!-- INJECT-END -->
