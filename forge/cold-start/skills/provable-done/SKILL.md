---
release: core
name: provable-done
description: "House rule. Load before saying that work is done, fixed or live: what counts as proof."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/provable-done.md. Change that file, not this one. -->

# Provable-Done - the adversarial completion gate

**Load when:** about to claim any work is "done / wired / complete / shipped / live / deployed," or
when deciding how finely to decompose a multi-step task. Companion to `checkpoint-discipline.md`
(phased-work checkpoints) and `defense-in-depth.md` (hooks/skills/rules layering). Optionally backed by
a Stop-hook that enforces the gate on completion claims.

## BLUF

A "done" claim is worthless unless a proof exists that the producer did not control. Most
false-completions are not lies - the agent that believed the work was done screenshots the wrong
field, or never re-checked after the last change. This rule makes "done" mean **"externally
verified,"** and makes decomposition **countable instead of vibes**. Apply the full machinery only
where the claim-class warrants it (route / layout / data-wired / build / deploy / data-migration);
most work does not.

## 1. The Proof Decomposition Test (decomposition = verification, same axis)

Decompose a task to the granularity where **each unit has exactly ONE proof artifact**. The calibration
is countable:

- **unit-count ≈ distinct-proof-count.** That is the target.
- A unit planned as one step that needs **>1 proof** to call done = under-decomposed (one-shotting).
  **Split it.**
- **Two units that share one proof** = over-decomposed. **Merge them.**

This resists both failure poles by construction - you cannot one-shot (each unit must surface its own
proof) and you cannot over-split (a unit with no distinct proof of its own collapses into its
neighbor). Decomposition and verification are not separate phases; they are the same axis.

## 2. Producer ≠ verifier (the load-bearing rule)

**Self-generated proof is theater.** The agent (or sub-agent) that produced the work cannot be the one
that certifies it done - it will confirm what it already believes. The proof **check** must run through
a channel the producer did not control:

- a **fresh sub-agent** with no build context,
- a **local model** red-team,
- a **deterministic tool** (typecheck / test / build / screenshot / a data-store re-read), or
- a **human** spot-check.

When you finish building, you are not the right party to declare it done. Hand the proof to an
independent channel.

## 3. What qualifies as a second-channel proof artifact

A proof artifact is **an observation of the output through a channel the producer did not control.**
The litmus test: **could this artifact exist if the work were NOT actually done?** If yes, it is a
restated claim, not a proof.

| Medium | Proof artifact (second channel) |
|---|---|
| **Code / UI / route** | a render - a screenshot of the actual result, a passing typecheck/test/build, a route-handler baseline contrast |
| **Data wiring** | the live value re-read from the real store (a query/DB read of the field), not the field name matching |
| **Comms / copy** | the rendered draft in its real destination, re-read against the brief - not the markdown you wrote |
| **Research** | a source-trace to primary sources + adversarial falsification of the top claims |
| **Strategy** | a falsifiable prediction or a pre-mortem that could be proven wrong |

"It should work," "the field is named correctly," "I wrote the code that does X" are **claims**, not
proofs.

## 4. Proof-rot (a stale proof is no proof)

A proof goes stale the moment a relevant change lands after it. **A "done" older than the last change
to the thing it certifies is unverified** - re-run the proof before claiming complete. Do not cite
yesterday's screenshot for today's edit.

## 5. Front-of-process meta-cost triage (do not gate everything)

The machinery has a cost; applying fan-out + red-team + proof to *every* task is self-defeating (it
gets skipped wholesale). Run a complexity dial **first**:

- **Gate applies** when the claim is about a **deployable / load-bearing artifact**: route, layout,
  data-wired, build, deploy, data-migration, a user-facing send. These get the hard proof.
- **Gate is exempt** for low-stakes, easily-reversible, or conversational work: a note, a brainstorm, a
  one-line internal edit, a question answered. A proof here is ceremony.

When unsure, ask: *would a wrong "done" here cost real rework or reach production?* If no, skip the gate.

## Subagent bypass warning (defense-in-depth)

Hooks do **not** reach sub-agents (`anthropics/claude-code#43772`). A sub-agent can emit a "done" claim
that a Stop hook never sees. When you dispatch a sub-agent to build something, **embed this rule's
producer ≠ verifier requirement inline in its prompt**, or run an independent verification pass on its
output yourself. A hook is a backstop for the main loop; it is not a backstop for delegated work.
