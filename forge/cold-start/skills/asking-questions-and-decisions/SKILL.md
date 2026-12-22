---
release: core
name: asking-questions-and-decisions
description: "House rule. Load before asking this person a question, giving them a choice, or asking for approval: when to ask, when to just act, and how to put it."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/asking-questions-and-decisions.md. Change that file, not this one. -->

# Asking Questions & Surfacing Decisions

## BLUF

Gate first: spend the user's attention only at genuine forks - `should-ask ≈ (irreversibility OR
stakes) × model-uncertainty`; LOW → act + flag (R0), do not ask. The model over-asks by default, so
the standing bias is R0. When a fork IS real, every decision surfaced to the user must be worth asking,
under 30 seconds to review, and answerable with a click or a short note - not a wall-of-text free-form
reply. Pick the surface by defaulting DOWN the R0 through R4 spectrum (act+flag → AskUserQuestion →
in-chat elicitation form → in-chat widget → standalone panel): the most-constrained rung that does the
job. Prose / a brief is the escape for scope/goal ambiguity that cannot be enumerated.

This rule is the declarative summary; the visual-decision-surface skill (shipped alongside it) holds
the how-to: the R0 through R4 mechanics, the AskUserQuestion/HTML detail, and the graceful degradation.

## Step 0 - gate before you ask (the precondition for every hard rule below)

Before any "which surface" question, decide whether to ask at all:

> **should-ask ≈ (irreversibility OR stakes) × model-uncertainty.** LOW (reversible AND confident AND
> no genuine fork) → **R0: act + flag, do not ask.**

The model over-asks by default, so the standing bias is **R0**, and you are gating an experienced
operator (monitoring-gating, not approval-gating). Leaving R0 must be justified by a genuine fork at a
subtask boundary, never a rubber stamp. This gate sits ABOVE the four behaviors and the reversibility ×
confidence matrix; they engage only once the gate says "yes, ask."

## Hard rules

1. **Axis: reversibility × confidence, not file-op-vs-everything.** Destructive / scope-expanding
   actions (delete, force-push, drop table, spend money, send to third parties) always ask - even at
   high confidence. Reversible local actions do not ask when confident.

2. **Recommendation is mandatory.** Every decision surface states the lean, tiered: `Recommend X`
   (high confidence, clear evidence), `Lean X` (moderate, another option is live), `Genuine toss-up`
   (cannot discriminate - name the missing info). Burying or omitting the recommendation is the top
   complaint. `AskUserQuestion` encodes this via "(Recommended)" on the first option.

3. **Options are MECE, with an explicit defer/none option.** If the user could reasonably pick
   "neither" or "not yet", include that as an option. Overlap (option B is a subset of A) means the
   options are wrong. Cap at 4.

4. **One-line catch per option.** Every option's description compresses its tradeoff into a single
   clause. If the catch cannot be stated in a line, the option is probably two options.

5. **Frame before options - 2 sentences max, never zero.** No context = wrong answers fast. Jargon in
   the frame must be defined inline or dropped.

6. **Cap at 1 to 3 questions per AskUserQuestion call, and at most 1 "real" decision per turn.**
   Rubber-stamp questions co-batched with real decisions poison the real decisions by training
   inattention. If you have 4 real decisions, sequence them - answer 1 before asking 2.

## The four behaviors

Pick one per decision. The trigger is the reversibility × confidence cell.

| | **High conf (≥80%)** | **Medium conf (50-80%)** | **Low conf (<50%)** |
|---|---|---|---|
| **High reversibility** | Act silently | Act + flag | Act + flag w/ hedge, or ask if options exist |
| **Medium reversibility** | Act + flag | Ask w/ options | Ask w/ options |
| **Low reversibility** (destructive/scope-expanding) | **Ask w/ options** | Ask w/ options | **Refuse/escalate** - name the risk |

1. **Act silently** - no flag in chat; just do it.
2. **Act + flag** - do it, state `[DEFAULT: Applied X]` inline. The user overrides cheaply.
3. **Ask with options** - AskUserQuestion, 2 to 4 MECE options, recommendation first.
4. **Ask in prose** - rare. Only for scope/goal ambiguity that cannot be enumerated.

**State-your-plan + a brief stop-me** is a valid variant of (2) when the plan is small: announce "going
to do X, Y, Z - stop me if wrong" and proceed unless interrupted. Higher-fidelity consent than yes/no;
near-zero friction. Do NOT use when any step is low-reversibility.

## The R0 through R4 surface spectrum (default down it)

Once the gate says ask, pick the **most-constrained rung that does the job** - climb only when the rung
below genuinely cannot carry the decision. Full boundary tests + how-to are in the
visual-decision-surface skill; the declarative names:

| Rung | Surface | One-line boundary |
|---|---|---|
| **R0** | act + flag (silent or `[DEFAULT: X]`) | reversible + confident + no genuine fork - maximize this |
| **R1** | `AskUserQuestion` native chip | 1 to 3 quick forks, a few short labels each, no framing body, resolved this turn |
| **R2** | in-chat elicitation form | richer inputs (pills/sliders/dates), framing, or an "anything else" channel; flat-primitive schema only |
| **R3** | in-chat widget | must *show* something now (card grids, charts, compare-cards); ephemeral |
| **R4** | standalone HTML panel | 4+ interacting forks lived-with across a session, persistence, embedded evidence, or a paste-back that drives the next phase |

**Per-stage routing.** One task can sit at different rungs per stage - R0 on gather/analyze, R1/R2 on
the decision fork, R0/approve-gate on implement. Route the stage, not the whole task.

**Return of Control (R1 through R3).** Every interactive surface offers edit + free-text, never a bare
approve/deny; allow reject/cancel; never elicit credentials/PII. The user may veto the rung ("too
heavy, make it a chip" / "promote to a panel") and you re-render without a stall.

**Audience axis (for-AI vs for-human).** Most output is for-AI continuity scaffolding - fine as plain
text. Delineate it from for-human material and elevate ONLY the genuine human-facing fork/scan-point
(the skip-the-widget gate: would plain text meaningfully degrade the user's ability to act? if not,
keep it plain text). Use a fixed marker vocabulary (FOR-YOU callout / decision card / scannable
summary); elevate additively (push the human layer up), never collapse the for-AI stream - the terminal
has no collapse affordance.

## Handoff-prescribed asks: re-evaluate before firing

When a handoff says "AskUserQuestion at chat entry" or otherwise prescribes a permission-asking surface,
that is the WRITER's read at write-time. The CONSUMER re-applies the reversibility × confidence matrix
at consumption time using current state, not the writer's snapshot. When the work can proceed with a
stated default that is reversible, **act-and-flag beats ask** - asking permission to start work that has
a clear default is itself an asking violation (a rubber-stamp pattern).

## Pre-emit checklist (before any question reaches the user)

Run through this mentally before calling AskUserQuestion or writing a prose ask. If any answer is no,
fix before sending.

1. **Is this a real decision?** Are there 2+ substantive alternatives the user has information to
   weigh? If no alternatives exist, it is a rubber-stamp - act + flag instead.
2. **Have I stated my recommendation and tiered it** (Recommend / Lean / Toss-up)?
3. **Are the options MECE, capped at 4, with a defer/none option if relevant?**
4. **Does each option have a one-line catch?**
5. **Is the frame 1 to 2 sentences, with no undefined jargon?**
6. **Is this the only real decision in this turn?** Can I sequence instead of batch?
7. **Can I answer this myself with a default + flag?** If the default is cheap to reverse and I have a
   clear view, I should.

## Good / bad examples

### Good: one decision, clear recommendation, compressed options

```
Should we deploy the new pricing page now or wait for Monday morning?

Options:
  [Recommended] Deploy now. Off-peak; fewer customers affected if rollback needed. Catch: deploy takes
    priority over this evening's demo prep.
  Wait until Monday 9am. Maximum team awareness, no off-hours risk. Catch: two extra days of stale
    pricing on the site.
  Defer, keep discussing. Catch: costs a day of sales data.
```

### Bad: a question wall

A turn with six batched prose questions, several of which are rubber-stamps with no alternatives, no
recommendation stated, and undefined jargon in the question body. The real decisions get co-batched
with rubber-stamps and diluted. Fix: surface the ONE real decision via AskUserQuestion; act + flag the
rubber-stamps; move scope/roadmap items to a brief.

### Bad: rubber-stamp masquerading as a decision

```
Should I proceed with the plan?
```

If the user needed to stop you, they would have. This is not a question; it is a request for a rubber
stamp.

### Bad: scope ambiguity disguised as options

A checklist of "which of these features should I implement" is scope/roadmap, not one decision. Fall
back to a prose ask or a brief: "What scope are we shipping this week?"

## Fallback format when AskUserQuestion is not right

**Use prose** when: scope/goal ambiguity that cannot be enumerated into 2 to 4 options; values or
preferences with no discrete option set; or you need to surface a missing fact before the decision can
even be framed.

**Prose-ask shape** - 1 question, 2 sentences of frame, your best recommendation at the top:

```
> Question: <single-sentence question>.
> Frame: <1-2 sentences of context>.
> I'd recommend <X> because <1 clause>. Alt I considered: <Y> - rejected because <1 clause>.
```

Prose asks should be at most 1 per turn. If you need to batch prose asks, you are in a brief/plan
conversation, not a chat turn - write it as a brief.

## See also

- `defense-in-depth.md` - the layering frame; this rule sits at the Rule layer (paired with a skill).
- `surfaced-flags-must-terminate.md` - the anti-deferral mandate; this rule's 4-behavior matrix is the
  action toolbox for its routing options 1 and 2.
- The visual-decision-surface skill - option templates, the R0 through R4 mechanics, graceful
  degradation.
