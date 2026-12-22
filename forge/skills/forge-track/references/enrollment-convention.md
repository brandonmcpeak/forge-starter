---
release: core
---
# forge-track — the enrollment convention

How a capability opts into the maturation loop. This is the declarative half of the
capability (the skill body is the procedural half; the scripts are the deterministic half).

## The `maturation:` block

A capability declares enrollment with a `maturation:` block — in its SKILL.md frontmatter,
its config, or a one-line pointer in the nearest AGENTS.md. The block is a DECLARATION; the
machine copy of record is the registry line `track_run.py enroll` writes.

```yaml
maturation:
  mode: learning | active          # Tier 1 or Tier 2 — see below
  close_out_event: <string|null>   # REQUIRED for active: the deterministic event whose
                                    #   process appends the run-record (e.g. "integration:submit")
  graduation_gate: <string|null>   # active only: human-readable, e.g.
                                    #   "clean_count >= 2 AND attestation AND no_new_refinement"
  min_clean_runs: <int>            # active only: the MACHINE gate (default 2)
  ledger: <path>                   # single-writer run-record location (default is branch-immune; see below)
```

## Two tiers, one instrument (the eligibility test gates the TIER, not adoption)

Enrollment is universal — any capability may enroll. The eligibility test decides which
**tier** it qualifies for, never whether it may participate.

(Maturation modes — distinct from forge skill build-tiers; the `Tier N` labels are secondary aliases.)

| | **Learning mode (Tier 1)** | **Active mode (Tier 2)** |
|---|---|---|
| Eligibility | none (any capability) | a declared `close_out_event` + a single-writer ledger |
| Capture | opportunistic — a real event, a human, or an agent calls `track_run.py append` at a natural close-out | forced — the `close_out_event`'s own process calls `append`; it cannot be skipped |
| Threshold fire | **none** (no auto-graduation — do not fake reliability the mechanism can't provide) | deterministic: `evaluate_gate.py` fires when the gate is met |
| The value | "a structured, single-writer capture trail is already there when you go to improve this" | the full noisy-threshold → decision-surface → handoff loop |

**Why the eligibility test exists.** A capability with no machine-owned close-out boundary
has nothing to force capture and nothing for a counter to watch. Automating a "graduation
fire" on top of unreliable capture would graduate on a lie. So such a capability rides in
learning mode (structured trail, no false promise) until it earns a close-out event — or is
left to ordinary observation. `track_run.py enroll --mode active` without
`--close-out-event` is a hard error, by design.

## The four design laws (non-negotiable)

1. **Deterministic detection — never a model judging itself.** Counting and gate evaluation
   are `evaluate_gate.py` (pure Python, pattern/threshold logic). No LLM re-reads the ledger
   to decide "are we done." (Self-report is not verification.)
2. **A run is "clean" only with an independent attestation bit.** A `run` record's own
   `terminal_state: converged` is a SELF-REPORT and never counts alone. An independent
   `attestation` record (eye-sign / independent-review / no-miss-report) with
   `verdict: clean` is required — and its `verdict: not-clean` can OVERRIDE a false
   self-report. A run that reports "converged" while visibly
   broken is rejected the moment an independent eye catches it.
3. **NONE-by-default capture.** Nothing is captured unless a real event calls `append`.
   There is no ambient scraper. Over-capture is the dominant failure mode; a missed run
   re-surfaces, a junk run pollutes every future count.
4. **Single-writer run records.** Every write goes through `track_run.py` (flock-serialized),
   and the default ledger lives OUTSIDE any git working tree — one physical file, immune to
   the per-branch forking that rotted the convergence markdown ledger (F3). Co-locating the
   ledger inside a repo is an opt-in override that reintroduces that risk.

## Relationship to the rest of the harness (stay pointer-thin)

- **Feeds the ticket queue where a setup has one, is not it.** forge-track is active / opt-in /
  per-capability / lifecycle-bounded. On graduation it emits a THIN pointer (capability id, what
  changed, ledger pointer) into the existing queue — never a copy of the run history. With no queue,
  the outbox line is enough. Do not let this become one more tracking silo.
- **Parallel to a harness-wide learning loop, does not extend it.** Where a setup keeps
  `~/.claude/learning-loops/`, its candidate queue is generic, error-centric, observe-only.
  forge-track's runtime dir `~/.claude/forge-track/` is a distinct signal class (skill-scoped,
  semantic, lifecycle-bounded). Keep them separate; do not write into candidate-queue.json.
- **Composes existing surfaces.** The graduation fire renders through
  `visual-output-and-decision-surface` and scaffolds through `handoff` where those skills are
  installed (otherwise a table in chat and the scaffold file) — it does not rebuild them.

## Naming is provisional (v1)

"forge-track" is a working name. Per its own doctrine (ship on ≥2 adopters before promoting
to shared), a standalone rule + a pointer to it for this convention are
DEFERRED until a second real adopter firms the name. Until then this reference file is the
single source of truth for the convention.

## See also (sibling references)

- `run-record-schema.md` — the JSONL record types and the exact "clean" definition
- `integration-guide.md` — wiring a close-out event (a Node submit-script worked example)
