---
release: core
---
# Assessment-Instrumented Skills — the self-evidencing capability

> Make any Forge-built skill **born self-evidencing**: it records its own runs and captures a one-line operator verdict, so "did this skill actually help?" is answered from accumulated evidence, not memory. This operationalizes Forge key-principle 5 (**self-annealing** — "learn from failures; fold discoveries back into the component"), which until now had no concrete mechanism.

Reference instance: a writing-review skill (the MVP that proved the loop, 2026-06-18). MVP scope built here = **Mechanism A** below. Mechanisms B and C are opt-in / deferred.

> **No Python, or no ticket queue?** Do not instrument the skill. Use `/forge track` instead: it keeps a small "did it work this time?" record with a count, and needs neither.

## The three mechanisms (only A is the generalizable primitive)

| | Mechanism | What it is | Status |
|---|---|---|---|
| **A** | Run-log + operator-verdict + re-assessment queue entry | Every invocation appends one JSONL line; a one-line verdict is captured; a paired ticket-queue entry (where the setup has a queue) fires on `N runs OR T elapsed` to decide promote / iterate / descope. | **Built (MVP).** The reusable primitive. |
| **B** | Pre-edit authorization gate | A reversibility×stakes gate that halts before structural edits. | Deferred — Forge already covers this via `asking-and-deciding` / `visual-decision-surface`. |
| **C** | Blind-calibration harness | Operator blind-rates a held-out set; compute human↔judge agreement (α); gate a judgment-bearing rule on ≥0.8. | **Built for operator decisions (2026-10-07) as decision graduation:** the operator's logged decisions are the rated set, a blind schedule removes the anchor, and a routing rule graduates per class on agreement + zero harm + the operator's yes. See `decision-graduation/method.md`. The general judge-calibration form stays opt-in. |

## The shared run-log envelope (the substrate)

One JSONL line per invocation → `~/.claude/logs/<skill>-runs.jsonl`. The **envelope is universal**; only the `skill_ext` block is skill-specific. Canonical schema: `forge/assets/run-log.schema.json`.

| Field | Type | Meaning |
|---|---|---|
| `ts` | ISO 8601 string | Write-time stamp (`date -u` / `isoformat`); never hand-stamped. |
| `skill` | string | Skill slug = SKILL.md `name` = log filename stem. |
| `mode` | string \| null | Skill-defined invocation mode (e.g. generate/diagnose/full). |
| `primary_metric_before` / `_after` | number \| null | The skill's single headline metric, pre/post run. |
| `incident` | `{hit:bool, note:str}` | Did a guardrail / failure mode fire. |
| `operator_verdict` | helped \| neutral \| worse \| **unset** | The cheapest "did it work" signal. |
| `skill_ext` | object | Open block for skill-specific fields. |

**Why a shared envelope (load-bearing).** Two sibling capabilities can consume or extend this exact envelope; building it once prevents three incompatible log formats:

- **Shadow-mode eval** — Tier-1 passive shadow-logging writes "what a change *would* have done" using this same envelope (`mode: "shadow"`, the would-be result in `skill_ext`).
- **A self-improving agent** — its `extract` / `review` surface is the natural **consumer** of per-skill run-logs; it reads this envelope.
- **An older run-log with its own verdict field** is this envelope pre-generalization. Retrofit: rename that field → `operator_verdict`, move the skill-specific fields into `skill_ext` (a back-compat alias is acceptable during migration).

## When to instrument

Instrument a skill when ALL hold: (1) it makes a **judgment** whose quality is not self-evident from the output; (2) it runs **repeatedly**, so evidence accrues; (3) there is a **headline metric or a yes/no "did it help"** an operator can answer in one breath. Do NOT instrument pure-mechanical skills (deterministic transforms with an obvious-correct output) — the verdict is noise there.

## The re-assessment queue entry (Mechanism A, part 3)

Instrumentation is worthless if nobody reads the log. Every instrumented skill gets a paired
**ticket-queue entry**, where the setup has an AIOps queue (no queue: `instrument_skill.py` prints the entry instead
of writing it; put the date in the person's own notes). It fires on
`N runs OR T elapsed` and runs the gate:

```
python3 forge/scripts/reassessment_check.py ~/.claude/logs/<skill>-runs.jsonl --min-runs 5 --by-date 2026-07-10
```

It emits **promote** (graduate / lock in), **iterate** (evolve via `/forge evolve`), or **descope**
(the skill is not earning its keep). Template: `forge/assets/instrumentation/reassessment-aiops-entry.md`.

**Not a personal reminder (changed 2026-09-16).** A skill's own performance re-assessment is a
build/implementation-outcome observation, not a promise the operator made. It goes to the ticket
queue, never to a list of the operator's own commitments, whether the instrumented skill was built
by hand or via `forge-triage`/`forge-evolve`/`forge plan`. `instrument_skill.py` writes the queue
entry directly.

## The operator-must-respond fragility (honest caveat)

The value rests on the operator actually answering the verdict prompt and on runs being **real** (not manufactured). The design makes non-response **cheap and graceful**:

- `operator_verdict` defaults to `unset`; an un-answered run still logs (metrics + incident are captured).
- The re-assessment gate treats `unset` as **no-signal, not failure** — it never blocks on them, and reports the answered/total ratio so thin evidence is visible rather than silently assumed.
- Never nag. One lightweight end-of-run line, skippable.

## How it wires into Forge

- **`forge-build`** — when building a skill that meets the "when to instrument" test, inject the run-log section (`forge/assets/instrumentation/skill-run-log-section.md`) into the new SKILL.md and scaffold the re-assessment queue entry: `python3 forge/scripts/instrument_skill.py <skill-path>`.
- **`forge-eval`** — run-logs are a **real-traffic evidence source** that complements the offline golden/edge/adversarial eval set: the eval set proves "works on held-out cases"; the run-log proves "helped on real work." `reassessment_check.py` is the read side.

## Scripts

- `forge/scripts/instrument_skill.py` — inject the run-log section into a target SKILL.md, ensure the log path, and scaffold the re-assessment queue entry (printed, not written, where there is no queue). Idempotent (safe to re-run).
- `forge/scripts/reassessment_check.py` — read a `<skill>-runs.jsonl`, apply the `N runs OR T elapsed` gate, emit `promote | iterate | descope` with an evidence summary (verdict tallies, answered ratio, incident rate, metric delta) as JSON.
