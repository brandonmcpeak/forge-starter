---
release: core
---
# forge-track — wiring a Tier-2 close-out event (the forcing function)

Tier 2 works only if capture is forced by a real, deterministic event — not by "the agent
remembers to log". This guide shows how to wire the append into a close-out event, and
the exact three lines for the reference adopter, a site-parity loop called `convergence`.

## The rule of a good close-out event

A close-out event qualifies as a Tier-2 forcing function when it:
1. is a **script/process that hard-fails** unless the work genuinely reached its terminal
   state (so a run-record can't be written for work that didn't finish), and
2. is on the **only path** to the "done" state (so capture can't be bypassed).

The convergence instance's `integration:submit` script (`submit-candidate.mjs`)
is exactly this: it refuses to submit unless `gatePassed(ledger)` holds, and "In Review" is
unreachable without going through it.

## Where to wire the append

Append the run-record **after** the event has confirmed terminal success (after its own gate
passes), so the run-record is only ever written for genuinely-terminal work. Then, optionally,
call the evaluator with `--announce` so the event itself surfaces a crossed threshold (the F4
system-fired trigger) instead of waiting for someone to ask.

### Node worked example (`submit-candidate.mjs`)

After the ledger gate passes (the existing line `if (!g.passed) fail(...)`), add:

```js
import { execFileSync } from 'node:child_process';

// The folder forge-track is installed in, plus /scripts. Change it if yours is inside a plugin folder.
const FORGE_TRACK = `${process.env.HOME}/.claude/skills/forge-track/scripts`;
try {
  // 1) FORCING FUNCTION: append the run-record (single-writer; branch-immune default ledger)
  execFileSync('python3', [
    `${FORGE_TRACK}/track_run.py`, 'append',
    '--capability', 'convergence',
    '--run-id', a.issue,                         // e.g. TASK-12
    '--close-out-event', 'integration:submit',
    '--terminal-state', g.facts.terminalState,   // 'converged'
    '--harness-refinement', 'none',              // set to a description if this run forced a harness change
    '--residual', String(g.facts.residual ?? 0),
    '--branch', branch,
  ], { stdio: 'inherit' });

  // 2) SYSTEM-FIRED TRIGGER: announce if this append just crossed the graduation threshold.
  //    Exit 10 = gate met; anything else = not yet. Never blocks submit.
  execFileSync('python3', [
    `${FORGE_TRACK}/evaluate_gate.py`, '--capability', 'convergence', '--announce',
  ], { stdio: 'inherit' });
} catch (e) {
  if (e.status !== 10) info(`[forge-track] capture note: ${e.message}`); // exit 10 is the "gate met" signal, not an error
}
```

Notes:
- Capture is **best-effort and never blocks the primary event** — a maturation-capture
  hiccup must not fail a real submit. (Wrap in try/catch; only exit 10 from the evaluator is
  meaningful, and it means "gate met", not "error".)
- `harness_refinement` is `'none'` for a clean run. If the run forced a real harness change
  (a script fix, a template edit, a law added — the Tier-2-distilled kind), pass that
  description instead; the run then correctly does NOT count toward graduation.

## The attestation step (separate, later, independent — by design)

The submit event writes `attestation: pending`. The independent bit is a SEPARATE call made
when a human/independent process confirms — typically when the operator signs the ticket to
Done, or when an independent reviewer pass corroborates:

```bash
python3 ~/.claude/skills/forge-track/scripts/track_run.py attest \
  --capability convergence --run-id TASK-12 \
  --type eye-sign --verdict clean --by operator --ref "TASK-12 -> Done"
```

Use `--verdict not-clean` to negate a run that self-reported success but was caught broken. The separation is not incidental — it is design law #2: the close-out
event can never attest its own cleanliness.

## Enroll first

Before any of the above, enroll the capability once:

```bash
python3 ~/.claude/skills/forge-track/scripts/track_run.py enroll \
  --capability convergence --mode active \
  --close-out-event "integration:submit" --min-clean-runs 2 \
  --source "path/to/the/capability"
```

## Ownership note

This guide covers the capability side. Applying the three lines to a real close-out script belongs
to the repo that owns that script: enroll, wire the append + announce, and record the first real
attestation on its next submit.
