---
release: core
name: defense-in-depth
description: "House rule. Load when two instructions disagree, or a rule keeps being ignored: which one wins, and what holds better than a rule."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/defense-in-depth.md. Change that file, not this one. -->

# Defense-in-Depth: The Operating Frame

## BLUF

Claude Code agent discipline rests on three reinforcing layers, ordered by enforcement strength:

**Hooks (deterministic, hard-block) > Skills (procedural, model-applied) > Rules (declarative,
model-read).**

When sources conflict, resolve by the **Ladder of Authority** (user > project config > Hooks > global
config > Skills > Rules > defaults). Subagents bypass parent hooks
(`anthropics/claude-code#43772`); plan around this constraint.

Keep a short summary of this frame in your global `AGENTS.md` so it survives context-window
compaction. Claude loads that source through the sibling one-line `CLAUDE.md` shim.

## Why three layers

No single layer is sufficient:

- **Rules alone**: probabilistic adherence. The model can read a page of rules at session start and
  still drift under context pressure.
- **Skills alone**: gated by intent matching. If the description does not fire, the workflow does not
  run. A skill that should have activated but did not is invisible.
- **Hooks alone**: brittle and bypassable. False-positives stall sessions; subagents skip them; complex
  business logic is wrong to encode in shell-fired scripts.

Combining all three gives redundancy: a Rule states the intent, a Skill encodes the correct procedure,
a Hook enforces the safety-critical edge. Each layer compensates for the others' failure modes.

## The three layers

### 1. Rules (declarative)

- **Where**: `~/.claude/rules-conditional/*.md` (global, load-on-demand) and the applicable
  `AGENTS.md` (global or local). A sibling `CLAUDE.md` contains only `@AGENTS.md` for Claude loading.
- **How they work**: markdown files read by the agent at session start or surfaced via `@path`
  references. Adherence is probabilistic - the model reads them as context, applies them as judgment.
- **Failure mode**: instructions ignored under context pressure; drift after many tool calls push the
  rule text out of the attention window.
- **Use when**: persistent constraint with no immediate enforcement need, agent compliance is
  sufficient, or the rule is too nuanced to encode in a hook.

### 2. Skills (procedural)

- **Where**: `~/.claude/skills/<name>/SKILL.md` (global), `<plugin>/skills/<name>/SKILL.md` (plugin),
  plus referenced `references/`, `scripts/`, `assets/`.
- **How they work**: workflow definitions surfaced via the `Skill` tool when the model's intent matches
  the skill's description. The skill body provides the canonical procedure; the model executes it.
- **Failure mode**: skill not triggered (description-specificity problem), skill triggered but ignored
  (model overrides), skill drifts as the underlying procedure evolves.
- **Use when**: a multi-step procedure benefits from a canonical workflow, the procedure is worth
  running consistently, and the description can be made specific enough to fire reliably.

### 3. Hooks (deterministic)

- **Where**: `~/.claude/hooks/*.js` (global), wired in `~/.claude/settings.json`.
- **How they work**: scripts fired on tool events (PreToolUse, PostToolUse, SessionStart,
  UserPromptSubmit, Stop, PreCompact, etc.). Can read tool input/output, inject context, block tool
  execution, or block session stop.
- **Failure mode**: false-positive blocks (stall the session), parsing fragility (event payload format
  drift), subagent bypass, kill-switch debt (every hook needs an env-var or marker-file escape hatch).
- **Use when**: safety-critical (destructive-action gate), context-injection-must-happen (CWD anchor at
  session start), evidence-gate enforcement, output annotation.

## The Ladder of Authority

When two sources conflict, resolve by this order (highest to lowest):

1. **Explicit user instruction** - chat message, `/command`, mid-session redirect. Overrides everything.
2. **Project-local `AGENTS.md`** - subtree-specific rules ratified for the local codebase.
3. **Hooks** - deterministic enforcement at the harness level. Cannot be talked out of firing.
4. **Global `~/.claude/AGENTS.md`** - cross-session preferences, durable defaults, identity context.
5. **Skills** - procedural workflows triggered by intent.
6. **Rules** (`~/.claude/rules-conditional/*.md`) - declarative constraints.
7. **System-prompt defaults** - model-baseline behavior.

**Conflict resolution principle**: higher layers override lower layers. A user saying "skip the
screenshot gate this time" overrides the rule that requires screenshots. A hook blocking a
`--no-verify` flag overrides a skill that suggests using it.

**Exception**: hooks that enforce safety invariants (data loss, secret exposure, destructive action
without confirmation) should resist user override by default and require an explicit escape hatch (env
var, marker file) rather than yielding to inline instruction.

## Subagent isolation

Subagents dispatched via the `Agent` tool run in a separate process and do **not** inherit
parent-session hooks (`anthropics/claude-code#43772`).

**Implication**: any work performed inside a subagent context bypasses every hook - governance gates,
output-discipline annotations, completion-evidence gates, route-handler baselines.

**Workaround patterns** (in order of preference):

1. **Embed rule reminders inline** in the subagent's system prompt or task description. The subagent
   reads them in-context the way the main agent would read `AGENTS.md`.
2. **Run a validator pass in the main thread** after the subagent returns. The main session's hooks fire
   on the validator's tool calls.
3. **Limit subagent scope to read-only or low-risk work.** Research, pattern-finding, parallel queries,
   exploratory grep. Reserve write operations and destructive actions for the main thread where hooks
   run.
4. **Use a research-only subagent** for read-heavy tasks - one whose tool set excludes Write/Edit, so
   the no-hooks risk is bounded.

## When to use which layer

Routing logic for new behavior:

- **Reversible? Probabilistic adherence acceptable?** → Rule.
- **Multi-step procedure? Worth canonicalizing?** → Skill.
- **Safety-critical? Destructive? Must-not-bypass?** → Hook.
- **Multiple of the above?** → Combine layers (Rule states intent, Skill encodes procedure, Hook
  enforces edge).

## When this rule applies

Load this rule when:

- Designing new agent behavior - deciding which layer to encode it in.
- Auditing existing components for layering coherence.
- Onboarding a new subagent or skill and deciding what discipline it inherits vs. what it bypasses.
- Debugging "the rule said X but the agent did Y" - likely a layering failure (no hook backing the
  rule, or a subagent ran without the hook).

## See also

- `asking-questions-and-decisions.md` - decision-surfacing, layer = Rule + Skill.
- `checkpoint-discipline.md` - evidence-first verification, layer = Rule.
- `provable-done.md` - completion gate, layer = Rule + Hook.
