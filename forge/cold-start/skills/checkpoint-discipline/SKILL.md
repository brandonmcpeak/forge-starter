---
release: core
name: checkpoint-discipline
description: "House rule. Load for work with several stages or stopping points: what to show at each stop."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/checkpoint-discipline.md. Change that file, not this one. -->

# Checkpoint Discipline

When executing multi-step work with stop-points (plan execution, phased work, "do X then report"), the
checkpoint is a contract: the user reviews and redirects. The contract fails when messages summarize
work instead of presenting reviewable evidence. Evidence-first, always.

## Checkpoint message shape

Lead with the thing the user looks at, not prose about what you did.

```
Phase N: <one-line status> (SHA: abc1234 | N/A for non-committing phases)

<evidence block - see by change-type below>

Report: <repo-relative link to PHASE_N_report.md>   ← omit line if no report file
Next: <one-line next step + time estimate>
<question, if any>
```

Long-form explanation belongs in the report file. Do not paste report bodies into chat. The report file
is optional: create one when evidence is long, archival, or future phases / handoffs will reference it.
Skip for trivial fixes and pure-exploration phases; inline evidence suffices and the `Report:` line
drops.

## Evidence by change-type

- **UI** → a screenshot at the breakpoints that matter, a source-file link, and a local URL so the user
  can pull it up.
- **Data** (JSON / DB / a content store) → a `before:` / `after:` code block of actual query results.
  Not "patched successfully."
- **Config / env** → before/after values of the specific keys + an observable-effect probe ("renders
  instead of erroring", with a screenshot).
- **Tests** → raw runner output with the new assertions visible. Not "11/11 passing".
- **Ops** (commit, deploy, publish) → SHA + files-changed stat. Detail belongs in the report.

The by-type defaults are starting points, not a checklist. Pick evidence that shows what actually
changed. One screenshot of the touched surface beats three device-sizes of the same view.

## Exit codes are not optional

- `cmd 2>&1 | tail -N` returns tail's exit code, not cmd's. Never pipe on verification gates.
- Always append `; echo "EXIT=$?"` or run unpiped.
- "Green" without an explicit same-message exit code is a hallucination.

## Factual claims require same-turn verification

- Assertions about coordinates, IDs, API state, prices, schema shape, row counts need the probe output
  in the same message.
- Re-verify load-bearing claims inherited from other chats or prior turns before building on them.
- "API X enabled" must be backed by the actual use-case call succeeding, not a bundle-fetch returning
  200.

## Multi-layer data writes

Any write crossing layers (source of truth + mirror + cache + CDN) closes with a layers table:

```
layers:
  source:  done - <doc> published (rev abc…)
  mirror:  done - <path> set
  cache:   done - <cache path> wiped
  verify:  done - round-trip probe returns new data
```

No "and cache wiped" without a post-wipe probe.

## When evidence is impossible

State the blocker explicitly, name the constraint, propose at least one alternative: a unit test with a
clock mock, a scheduled probe, a tunneled endpoint, a manual waiting period. Never accept "looks fine"
approval when nothing was verified.

Time-gated UI specifically: components whose state depends on wall-clock time need a mockable-time
strategy (a system-time mock, a dev-only time prop, a mock-clock provider). Screenshots taken before
hydration do not count as verification.

## Checkpoint stop-vs-continue

A checkpoint exists only when (a) evidence is ready for the user to review, OR (b) a decision is
required that cannot be inferred from the plan, OR (c) friction worth noting happened (multiple tries, a
tooling quirk, a surprise blocker that was resolved but shapes future work). If none of those apply,
fold the phase into the next. If evidence is minimal ("schema deployed, nothing user-visible changed"),
the message is minimal too: one line + "continuing unless you stop me in the next N seconds." Still a
stop-point, not ceremony.

## Scope-match verification depth

Verification depth scope-matches the work. Cold-start "verify state" gates that demand a build + a dev
server spin-up + a multi-route spot-check are appropriate before high-risk work (route-handler changes,
schema migrations, data writes that cross layers). They are friction before low-stakes work (a copy
rewrite, a deploy of an already-built artifact, a one-line config edit).

## Elevate to chat

These ALWAYS surface in the chat message with a warning prefix, regardless of phase size or
routineness. They override the "prose belongs in the report" default. The user must acknowledge before
work proceeds past the next action.

- **Scope change** beyond the written plan (added / removed / substituted work).
- **Destructive action pending** (delete, drop, force-push, reset, truncate, unpublish).
- **Unilateral ambiguity resolution** (plan said X, reality said Y, I picked one).
- **Cost, time, or risk surprise** (phase took 4x the estimate; remaining phases likely similar).
- **Security / credential exposure** (a token logged, a `.env` staged, a key in git history).
- **Instruction conflict resolved unilaterally** (a config said X, a live instruction said Y).
- **Load-bearing assumption falsified** (an API / claim / artifact from prior work was wrong).

Elevation shape: `<category>: <one-line fact>. <one-line impact>. <Continue? | Change approach? |
Confirm?>` Do not bury elevations in the report. Do not proceed past the NEXT action until the user
acknowledges.

## Playbook at write-time

Any pipeline or procedure the user will need again periodically (data extraction, integration setup, a
launch runbook, a migration) gets a playbook committed when first built - not retroactively. It saves
the "how did we do this last time" ask months later.
