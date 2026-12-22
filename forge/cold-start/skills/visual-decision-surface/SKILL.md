---
release: core
name: visual-decision-surface
description: >
  Narrowed building-block for surfacing decisions and visual output in Claude Code. Use when about to
  ask the user a question, present a decision, or render a status/report/panel: pick the rung on the
  R0 through R4 surface spectrum, decide for-AI vs for-human output, and pick the medium (AskUserQuestion
  chip, in-chat widget, or standalone HTML panel) with graceful degradation when the visual MCP is
  absent. Triggers on "which surface", "build a decision panel", "ask the user", "should I", "decision
  point", "render this as HTML", "visual output", "show me the choices".
target: claude-code
allowed-tools:
  - Read
  - Write
  - Edit
  - AskUserQuestion
  - show_widget
metadata:
  version: 1.0.0
---

# Visual & Decision Surface - the narrowed building-block

The shared block any skill or flow consults before it **surfaces a decision or produces a visual
output.** It answers three questions in one place: *which surface rung* (R0 through R4), *for which
audience* (for-AI continuity vs for-human decision), and *in which medium* (chip / in-chat widget /
standalone HTML panel) - with **graceful degradation** so the behavior works whether or not a visual
MCP is available in the host.

This is a self-contained narrow extract. It carries the R0 through R4 model and the
AskUserQuestion/HTML mechanics inline. The deeper option-templates and case corpus live in
`../../rules-conditional/asking-questions-and-decisions.md` (the backing rule shipped alongside this bundle).

## 0. Gate first - is this even a decision to surface?

Before picking any rung, decide whether to surface at all:

> **should-ask ≈ (irreversibility OR stakes) × model-uncertainty.** LOW (reversible AND confident AND
> no genuine fork) → **R0: act + flag, do not ask.**

Models over-ask by default, so the standing bias is **R0**. Leaving R0 must be justified by a genuine
fork the user has information to weigh, never a rubber stamp. Destructive or scope-expanding actions
(delete, force-push, drop table, spend money, send to third parties) always surface, even at high
confidence.

## 1. The R0 through R4 surface spectrum (default DOWN it)

The ladder is autonomy × medium-constraint × durability. Pick the **most-constrained rung that does
the job**; climb only when the rung below genuinely cannot carry the decision.

| Rung | Surface | Lives | Best for | Hard limit |
|---|---|---|---|---|
| **R0** | act + flag (silent or `[DEFAULT: X]`) | chat text | reversible + confident + no fork - **maximize this** | the gate above is LOW |
| **R1** | `AskUserQuestion` native chip | blocking chip | 1 to 3 quick forks, each up to a few short labels, resolved-and-done this turn | no framing body; 2 to 4 options/question; not for "should I proceed" |
| **R2** | in-chat elicitation form | inline | forks needing richer inputs (pills/sliders/dates), framing, or an "anything else" channel | flat-primitive schema only (no nesting); never credentials/PII |
| **R3** | in-chat `show_widget` (HTML+JS) | inline | making THIS turn graspable now: card grids, compare-cards, charts, `sendPrompt()` actions | ephemeral - not a durable file; no reliable persistence (sandbox localStorage fails silently) |
| **R4** | standalone HTML panel file | a file → browser | 4+ interacting forks lived-with across a session, persistence, embedded evidence, or a paste-back driving the next phase | requires opening a file; REQUIRED (not preferred) whenever persistence is needed |

**Boundary tests (the graduations):**
- **R0 → R1+:** only when the gate says it is the user's call AND there is a real fork at a subtask
  boundary.
- **R1 → R2:** input types richer than a few labels, framing matters, or a meaningful free-text channel.
- **R2 → R3:** the schema needs nesting/logic, or the surface must *show* something a locked form cannot.
- **R3 → R4:** the user needs the *same* surface next session - persistence, embedded evidence, or a
  consolidated paste-back that drives the next phase.

**Per-stage routing.** One task can sit at different rungs per stage - R0 on gathering/analysis,
R1/R2 on the actual fork, R0/approve-gate on implementation. Route the stage, not the whole task.

## 2. The audience axis (for-AI vs for-human)

Most output is legitimately **for-AI**: continuity scaffolding that keeps the work coherent turn to
turn. That is correct as plain text. Before elevating anything, run the skip-the-widget gate:

> *Would replacing this with plain text meaningfully degrade the user's ability to act? If not, keep
> it plain text.*

If it passes, elevate only the human-facing slice using a small fixed vocabulary (do not invent ad-hoc
variants): a **FOR-YOU callout** (a visually-distinct "this is meant for you" block), a **decision
card** (a single fork elevated for a quick call), or a **scannable summary** (a BLUF block compressing
the detail below). In a terminal, elevate ADDITIVELY (push the human layer up) - never try to collapse
the for-AI stream in place; the terminal has no collapse affordance.

## 3. Graceful degradation - pick the medium by what the host supports

The same decision renders differently depending on what is available. Resolve in this order:

1. **Is `show_widget` available?** (Claude Code and other MCP-Apps hosts.) If yes, R3/R4 surfaces
   render as a live widget/panel inline. This is the preferred path for a rich decision.
2. **Is `show_widget` absent but a browser available?** Write a **standalone HTML panel file**, open it
   for them (Mac: `open "<file>"`; Windows: `Start-Process "<file>"`), and ask them to make picks and paste the
   compiled block back. The HTML carries its own
   minimal JS (radios + a compile-to-text button); no MCP needed. See
   `references/html-panel-fallback.md` for the self-contained template.
3. **Is even an HTML file unwanted, or is this a simple closed fork?** Degrade to **`AskUserQuestion`**
   (R1) - one multi-select per cluster - or a **numbered prose ask** when AskUserQuestion is also
   unavailable. Never block on the visual surface.

The pick logic, as a one-liner the wizard and any caller use:

> rich decision + `show_widget` present → R3/R4 widget; rich decision + no widget → HTML panel file;
> simple fork → R1 chip; nothing fancy available → numbered prose ask.

Full pick table + the self-contained HTML panel template: `references/graceful-degradation.md` and
`references/html-panel-fallback.md`.

## 4. AskUserQuestion mechanics (R1)

- 1 to 4 questions per call. Use 1 if you can. Cap at 3 in practice.
- 2 to 4 options per question, mutually exclusive unless multi-select.
- The recommended option goes first with a `(Recommended)` suffix.
- A short header per question (chip/tag form). A one-line catch per option (benefit + tradeoff).
- Never elicit credentials or secrets through any generated surface.
- One real decision per turn - sequence multiple real decisions, do not batch them.

## 4b. After they pick

Say back what you received in one line before acting on it. A panel can hand its picks over as text for them to send, or
send them itself; either way the picks count only once they are in the chat. Never start a command from a panel button:
have it send plain words.

## 5. Recommendation honesty (mandatory on every surface)

Every decision surface states the lean, tiered:
- **Recommend X** - high confidence, clear evidence: "Recommend X because <one clause>."
- **Lean X** - moderate, another option is live: "Lean X, but Y is credible if <context>."
- **Genuine toss-up** - cannot discriminate: "Toss-up. The info that would decide it: <missing fact>."

Anti-patterns: recommending everything, burying the recommendation in a later option, omitting a
recommendation when you clearly have a view.

## How the wizard uses this bundle

`../forge-intake/references/existing-setup.md` Phase 4 calls this block to present the adopt-decisions:
- It checks `show_widget` availability (Phase 0) and routes per §3.
- The adopt-list is a rich decision (multiple interacting toggles + a free-text channel + a compile
  step) → R3 widget when `show_widget` is present, HTML panel file otherwise, AskUserQuestion
  multi-select as the floor.

## Reference files (load on demand)

| File | What it carries |
|---|---|
| `references/graceful-degradation.md` | The full medium-pick table + worked examples (widget present / absent / simple fork). |
| `references/html-panel-fallback.md` | A self-contained HTML decision-panel template (radios + compile-to-text button, no MCP) for the no-widget path. |
