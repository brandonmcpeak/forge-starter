---
release: core
type: LOOP_SPEC
status: Draft
version: 0.1
date: {{YYYY-MM-DD}}
loop_id: {{kebab-case-id}}
owning_repo: {{repo that owns the runner}}
shape: {{unattended-model-pass | state-armed-card | event-driven-handoff | in-session-convergence | pipeline}}
tags: [loop]
usage: "Design spec for one loop, from forge/assets/templates/loop/loop-spec-template.md. Not done until §8's receipts are pasted."
---

# Loop spec: {{name}}

## 1 · What it does, in one paragraph

{{What advances without the operator, what it produces, and where the operator meets it.}}

## 2 · The manual walk (first spec input)

Walked on {{N}} real items on {{date}}.

| # | Step | Deterministic or judgment | What the last hand pass did here (or skipped) |
|---|---|---|---|
| 1 | | | |

- System of record each step reads: {{source, never a summary of it}}.
- Other writers of the store this loop writes: {{who, and their transition rules}}.

## 3 · Stages

| Stage | Shape | Trigger | Actor (clock / model / human) | Reads | Writes |
|---|---|---|---|---|---|
| 1 | | | | | |

### Handoff contract per boundary (trigger-selection §Pipelines rules 1-8)

| Boundary | Handoff state | Armed from state? | Stale-input check | Human expiry + invalidation (if human) | Unanswered marker (if human) |
|---|---|---|---|---|---|
| 1→2 | | | | | |

## 4 · Oracle, budget, autonomy

- **Done/healthy oracle:** {{exit code / count / sentinel / file check; never the model's own opinion}}
- **Budget:** watchdog {{secs}} (real runs measured at {{secs}}, headroom {{secs}}); max passes {{n}}; no-progress cutoff {{rule}}
- **Model cell per model stage:** `--model {{m}} --effort {{e}}` (or "no model"). Picked from the harness's model and effort rule where it has one, with one line on why that rung. Never blank, never "default": an unset desktop routine runs on whatever model the app has as its default, however small the job. For a desktop routine, write the model the operator must set in the UI (the tool cannot) and put it in the routine title.
- **Autonomy rung:** decides alone: {{list}} · proposes: {{list}} · never touches: {{list}}

## 5 · Surfacing per outcome

| Outcome | Surface | Fired by |
|---|---|---|
| Success | silence (or the artifact itself) | — |
| A fork only the operator can settle | decision body | the attended ritual |
| Runner broken | same-day alert + fix body | the runner's dead-man |
| Next step needs an attended chat | card | the attended ritual |

## 6 · Runner checklist (loop-checklist §B)

{{Copy §B. Mark each ✅ with the file:line where it is implemented, or N/A with a reason.}}

## 7 · Dead-man (loop-checklist §C)

- Heartbeat path: {{path}} · written every run, exercising: {{the whole dependency path}}
- Independent reader: {{process}} · goes loud after {{hours}} · does not depend on {{the thing it checks}}
- Artifacts checked for authorship (mtime ≥ run start): {{list}}

## 8 · Definition of Done: receipts, pasted (loop-checklist §D)

Not built until every row has a pasted receipt. "Will register later" is the failure this section exists to stop.

| Receipt | Command | Pasted output |
|---|---|---|
| Registered | `python3 forge/scripts/loop_receipt.py --label {{label}} --json` (launchd) or the `list_scheduled_tasks` row | |
| First REAL fire | `launchctl kickstart gui/$(id -u)/{{label}}` then the log line | |
| Failure path forced once | {{how it was forced}} → {{where it surfaced}} | |
| Prompt in git | `git log -1 -- {{prompt path}}` | |
| Bare-environment run | `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin {{runner}} --dry-run`. 🔴 **Never on a loop whose path calls `gws` (any Gmail/Google step):** under `env -i` gws cannot reach the keychain and DELETES `~/.config/gws/credentials.enc` (seen twice). Prove PATH for those with a test run under real launchd instead | |
| Loop registry row | {{registry path + row}}, where the harness keeps one | |
| Heartbeat reader green | {{reader command}} | |
