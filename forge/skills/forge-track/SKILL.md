---
release: core
name: forge-track
description: "Keeps a simple record of how often something works, and says when it can be trusted on its own."
target: claude-code
target-envs:
  - claude-code
allowed-tools:
  - Read
  - Bash
  - Edit
metadata:
  author: forge
  version: 0.1.0
  last_verified: 2026-07-09
  status: v1 (name provisional until a 2nd adopter firms it)
  source: forge-track v1 / June 2026 harness-learning-loops research
---

# forge-track — the capability maturation loop

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Start here: the plain record (no Python, Git or ticket system)

Use this when there is no Python, on Windows (the scripts lock files in a way only Mac and Linux have), or when the person
only wants to know "does this rule or skill work for me?". Everything below this section is the scripted version.
The by-hand ledger in `forge/references/without-python.md` "Track" is only for a capability that already has a scripted ledger.

The record is one small file per rule or skill, in the person's own folder: `forge-records/<name>.md`. Nobody else needs it.

```markdown
# Does it work? <name>

What it should do: <one sentence, in the person's words>
Count: worked 2 of 3 · confirmed in a row: 1

| Date | What happened | Worked? | Said by |
|---|---|---|---|
| 2026-01-05 | Drafted the Friday email in my style | yes | me |
| 2026-01-09 | Used the wrong greeting | no | me |
| 2026-01-12 | Greeting was right | yes | me |
```

| Command | Plain result |
|---|---|
| `enroll` | Make the file. Ask one question: "What should it do when it works?" |
| `append` | Add a row for what just happened. Leave "Worked?" empty until the person answers. |
| `attest` | Fill in "Worked?" with the person's own yes or no. Claude never answers it for them. |
| `status` | Count the rows again from the table, fix the Count line, and say it in one sentence: "It worked 2 of 3 times." |
| `check` | Two or more confirmed "yes" rows since it last changed: "ready to rely on". Otherwise say what is missing. After a "no", offer to fix it (`forge/references/per-layer/evolve-rule.md` or `evolve-skill.md`). |
| `graduate` | Only on the person's yes: add the line `Relied on since <date>` under the count, and stop asking. |

Rules for the plain record: an empty "Worked?" is not a yes; count rows, never guess from memory; ask once and never nag.

Turn "I think this capability is maturing" into a system-fired, evidence-backed graduation
event. `forge-track` gives a capability (1) a single-writer capture trail, and (2) — if it has
a real close-out event — a deterministic counter that fires a decision-surface + handoff when
enough **independently-attested** clean runs accumulate. It is the productized, automated form
of the convergence ledger, minus the four ways that ad-hoc version failed (prose logging law,
self-report graduation, forked ledgers, human-only trigger).

## Quick Reference

| Command | What it does |
|---------|-------------|
| `/forge track enroll <capability>` | Declare the `maturation:` block; register the capability (learning mode / active mode). Validates the eligibility test. |
| `/forge track status [<capability>]` | Deterministic read (`evaluate_gate.py`): run count, clean count, per-run status, gate state. Writes nothing. |
| `/forge track check <capability>` | Same evaluator read, THEN — only if the gate is met — render the decision-surface + scaffold the handoff. Re-runnable; writes nothing, burns nothing. |
| `/forge track graduate <capability>` | The confirmed commit — run ONLY after the human OKs the maturity change. Records the graduation + leaves a pointer in the ticket queue, where one exists. Guarded: refuses unless the gate is genuinely met. |
| (capture) `track_run.py append` / `attest` | The forcing function — `append` wired into a close-out event (active) or called opportunistically (learning); `attest` adds the independent bit (may negate a false self-report). |

## The two modes (eligibility gates the mode, not adoption)

(These are maturation modes — distinct from forge skill build-tiers. The `(Tier N)` labels are
secondary aliases only.)

- **Learning mode (Tier 1) — universal.** Any capability. Capture is opportunistic (`append`
  called by a real event, a human, or an agent at a natural close-out). Structured, single-writer,
  countable — but **no automated threshold fire** (do not promise reliability the mechanism
  can't back). The value: the trail is already there when you go to improve it.
- **Active mode (Tier 2) — eligible only.** Requires a declared `close_out_event` + a single-writer
  ledger. Capture is FORCED by the event's own process; the counter fires the graduation loop.

Full convention: `references/enrollment-convention.md`. Record schema + the exact "clean"
definition: `references/run-record-schema.md`.

## Correctness contract (what "correct" means for this component)

- **Correct** = the gate fires **iff** there are ≥ `min_clean_runs` runs that are both
  self-reported-ok (terminal in the ok-set, `harness_refinement: none`) **and** independently
  attested `clean`. The falsifiable failure modes it must never do: (a) graduate on a
  self-report, (b) count a run twice or across a stale branch (F3), (c) fire again
  after it already graduated.
- **Evidence** each claim rests on: the append-only ledger records — never the model's memory.
  `status`/`check` print the per-run table so every count is traceable to records on disk.
- **Cost asymmetry / escalation boundary:** a wrong graduation (declaring a broken capability
  mature) is far costlier than a missed one (it re-fires next clean run). So the machine gate
  is deliberately conservative — attestation-required, no-eval, no fuzzy matching — and the flow
  is **two-step: `check` only SURFACES (re-runnable, writes nothing, burns nothing); `graduate`
  COMMITS the loop-close, and only after the human OKs the maturity change.** A decline never
  runs `graduate`, so the gate stays armed. It never auto-applies the maturity change; the human
  makes the flip.

## Workflows

### enroll

1. Read `references/enrollment-convention.md`. Decide the tier with the user: active requires a
   real `close_out_event` (a script/process that hard-fails unless the work is terminal, on the
   only path to "done"). If there's no such event, enroll `learning` — do not fake Tier 2.
2. Run:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/track_run.py" enroll --capability <id> --mode <learning|active> \
     [--close-out-event "<event>"] [--min-clean-runs N] [--source <path>]
   ```
   (active without `--close-out-event` is a hard error — the eligibility test.)
3. Add the `maturation:` block to the capability's own frontmatter/config/AGENTS.md as the
   human-visible declaration (the registry line is the machine copy).

### capture (append) + attest

Capture is NOT an interactive command — it's the forcing function. For Tier 2, wire
`scripts/track_run.py append` into the close-out event per `references/integration-guide.md`
(a Node submit-script worked example). For Tier 1, call it opportunistically at a natural
close-out. The independent attestation is a SEPARATE, later `track_run.py attest` when a
human/independent process confirms — `--verdict not-clean` negates a false self-report.

### status

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/evaluate_gate.py" --capability <id>
```
Present the per-run table and the gate reasons plainly. This never fires anything.

### check (surface the graduation decision — re-runnable, writes nothing)

`check` NEVER records anything or burns the gate. It is a safe, idempotent surface: run it as
often as you like: while pending it just reports what's missing.

1. Run the evaluator: `python3 "${CLAUDE_SKILL_DIR}/scripts/evaluate_gate.py" --capability <id>`.
2. **If `gate_met` is false:** report status (clean vs pending vs rejected runs, what's needed).
   Stop. Do not fabricate readiness.
3. **If `gate_met` is true:** compose the existing surfaces — do not rebuild them.
   - **Render the decision-surface** via the `visual-output-and-decision-surface` skill (not installed: the same
     numbers as a short table in chat, then one question): a
     scorecard from the verdict JSON (per-run clean/pending/rejected, `clean_count/min_clean`,
     the qualifying runs), a one-line recommendation, and action buttons ("scaffold the
     graduation handoff", "open the ledger"). This is the "we hit the threshold, here are the
     numbers — what now?" surface.
   - **Scaffold the handoff** via the `handoff` skill (not installed: fill the scaffold file yourself) using `assets/handoff-scaffold.md`, filling
     the slots from the verdict (it now carries `graduation_gate`, `min_clean_runs`, `clean_runs`,
     and `per_run`) → `HANDOFF_<capability>-graduation_<date>.md`.
4. Present evidence + the handoff. **Nothing is recorded and the gate is NOT burned** — the human
   decides. If they decline, `check` simply re-fires on the next clean run.

### graduate (the confirmed commit — the ONLY step that records the graduation)

Run **only after the human OKs the maturity change** — typically at the END of the scaffolded
integration handoff's pass, after the change (e.g. EXPERIMENTAL → default) is actually made and
verified. Never as part of `check`.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/emit_signal.py" --capability <id> --run-ids <clean,runs> --what-changed "<summary>"
```

`emit_signal.py` re-invokes the evaluator and **refuses unless the gate is genuinely met and the
run-ids are in the evaluator's clean set** (it never re-derives "clean" — single source of truth
stays in `evaluate_gate.py`). On success it appends the `graduation` record (which stops the gate
re-firing) and drops a thin pointer into the setup's ticket queue where one exists, plus a durable
outbox line either way. If the human declined, this is never run — the gate stays armed. **Never auto-apply
the maturity change; the human makes the flip, then runs this to close the loop.**

## Design laws (non-negotiable — see the enrollment convention for the full statement)

1. Deterministic detection — never a model judging itself (the counting is `evaluate_gate.py`).
2. A run is clean only with an independent attestation bit (self-report never graduates).
3. NONE-by-default capture (a real event, never an ambient scraper).
4. Single-writer run records (flock + a branch-immune default ledger location).

## Reference Files

Load on-demand:
- `references/enrollment-convention.md` — the `maturation:` block, the eligibility test, the tiers, the four laws.
- `references/run-record-schema.md` — the JSONL record types and the exact "clean" definition.
- `references/integration-guide.md` — wiring a Tier-2 close-out event (a Node submit script).

## Scripts

- `scripts/track_run.py` — single-writer capture: `enroll` / `append` / `attest`.
- `scripts/evaluate_gate.py` — pure-read deterministic gate evaluator (`--announce` for the close-out trigger).
- `scripts/emit_signal.py` — graduation recorder + ticket-queue pointer feed (reuses `forge/scripts/aiops_emit.py`; with no queue, the outbox line is the whole record).

## What this is NOT

- **Not a harness-wide learning loop** — that's ambient, error-centric, observe-only, harness-wide.
  This is opt-in, semantic, per-capability, lifecycle-bounded. Parallel dir, distinct signal class.
- **Not the ticket queue itself** — where a setup has one, this FEEDS it with a pointer. Don't copy the
  substrate; don't become one more silo.
- **Not a one-run review** — that verifies one run/list; forge-track counts attested runs over time.
- **Not forge-eval/benchmark** — those measure a component's quality; this watches a capability mature.
