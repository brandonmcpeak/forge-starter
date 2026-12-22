---
release: core
---
# forge-track — run-record schema + the "clean" definition

The ledger is an **append-only JSONL** file, one JSON object per line, one physical file per
capability. Records are only ever appended, never mutated — a later truth is a new record.
All writes go through `track_run.py` / `emit_signal.py` (flock-serialized, single-writer).

## Record types

Every record has `record`, `schema_version`, `capability_id`, and (except graduation, which
is capability-level) a `ts` the WRITER stamps.

### `run` — the forcing-function capture (written by the close-out event)

```json
{"record":"run","schema_version":"1.0","capability_id":"convergence","run_id":"TASK-12",
 "ts":"2026-07-10T18:03:11Z","close_out_event":"integration:submit","terminal_state":"converged",
 "residual":0,"harness_refinement":"none","branch":"claude/task-12","notes":null,
 "attestation":{"type":"pending","ref":null}}
```

- `run_id` — unique per run (a ticket or issue key is the natural choice). A later `run`
  record with the same `run_id` supersedes the earlier one (a re-run).
- `terminal_state` — e.g. `converged | residual | failed | abstained`. Only values in the
  enrolled `ok_terminal_states` set (default `["converged"]`) are clean-eligible.
- `harness_refinement` — the string `"none"` (this run forced no harness change → clean-eligible)
  or a description of the change it forced (→ not clean-eligible; the loop is still maturing).
- `attestation` — always `{"type":"pending"}` at capture. This placeholder NEVER counts as
  attested; it exists only so the field shape is stable.

### `attestation` — the independent bit (written when a human/independent process confirms)

```json
{"record":"attestation","schema_version":"1.0","capability_id":"convergence","run_id":"TASK-12",
 "ts":"2026-07-10T20:15:00Z","attestation":{"type":"eye-sign","ref":"TASK-12 -> Done"},
 "verdict":"clean","by":"operator"}
```

- `attestation.type` ∈ `{eye-sign, independent-review, no-miss-report}`. `eye-sign` = the operator
  (or an owner) signed it by eye; `independent-review` = a separate reviewer or agent
  confirmed; `no-miss-report` = a deterministic no-miss artifact exists.
- `verdict` ∈ `{clean, not-clean}`. **`not-clean` negates a run that self-reported success** —
  the case where a run reports "converged" while the result is visibly broken.
- The LATEST attestation (by `ts`) for a `run_id` wins.

### `graduation` — the loop closed (written by `emit_signal.py` on fire)

```json
{"record":"graduation","schema_version":"1.0","capability_id":"convergence",
 "ts":"2026-07-10T21:00:00Z","qualifying_runs":["TASK-12","TASK-19"],
 "what_changed":"converge EXPERIMENTAL -> default","aiops_ref":null}
```

A graduation record also makes `evaluate_gate.py` stop re-firing (`already_graduated`).

## The "clean" definition (single source of truth: `evaluate_gate.py`)

A `run_id` is **CLEAN** if and only if BOTH hold:

1. its `run` record has `terminal_state ∈ ok_terminal_states` **AND** `harness_refinement == "none"` — the self-reported success; **and**
2. its LATEST `attestation` record has `verdict == "clean"` **AND** `attestation.type ∈ {eye-sign, independent-review, no-miss-report}` — independent corroboration.

Per-run status the evaluator emits:

| status | meaning | counts? |
|---|---|---|
| `not-eligible` | residual / failed terminal, or it forced a harness refinement | no |
| `pending-attestation` | self-reported ok, but no independent attestation yet | no |
| `rejected` | latest attestation `verdict: not-clean` — self-report negated | no |
| `clean` | self-ok **and** independently attested clean | **yes** |

## The machine gate

`gate_met = mode == "active" AND clean_count >= min_clean_runs AND NOT already_graduated`.

There is **no `eval()` of a gate string** (deterministic + safe). The human `graduation_gate`
string is documentation; the machine gate is the structured `min_clean_runs` integer. The
`AND attestation AND no_new_refinement` clauses in the human string are STRUCTURALLY enforced
by the clean definition above (an unattested or refinement-forcing run simply isn't clean),
not re-parsed from prose.

## Storage layout

```
~/.claude/forge-track/                      # runtime dir (parallel to any ~/.claude/learning-loops, NOT inside it)
├── registry.jsonl                          # one enrollment line per capability (discovery)
├── ledgers/<capability_id>.jsonl           # per-capability run/attestation/graduation records
└── graduation-signals.jsonl                # thin outbox of graduation pointers (ticket-queue feed, where one exists)
```

Override the root with `FORGE_TRACK_HOME`. Override a single capability's ledger path via the
enrollment `--ledger` flag (co-locating inside a git repo reintroduces branch-fork risk — see
the enrollment convention's design law #4).
