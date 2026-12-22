---
release: core
---
# Defense-in-Depth — Layered Enforcement Across the Harness

In-plugin reference for Forge.

## BLUF

One outcome can be defended at multiple harness layers simultaneously. Layered defense beats single-layer enforcement because each layer covers what the others miss:

- **Hooks** are deterministic but limited (they can only run when their event fires).
- **Skills** are procedural but probabilistic (they may not activate when needed).
- **Rules** are documentary but unenforced (the agent can skip them under pressure).

The strongest discipline pattern combines all three.

## The discipline stack

| Layer | Enforces | Misses |
|---|---|---|
| Hook | Behavior that fires deterministically on a specific event | Behaviors outside the matched event; subagent context (subagents bypass parent hooks) |
| Skill | Multi-step workflows when their description matches the user's intent | Behaviors when the skill doesn't activate; one-off prompts without trigger keywords |
| Rule | Behavior the agent reads and self-applies | Adherence under context pressure, attention degradation |

## The canonical example: file-references discipline

(From one live setup. The file names are examples, not things you need to have.)

The "no broken file links in chat" outcome is defended across all three layers:

| Layer | Component | What it catches |
|---|---|---|
| Hook | `~/.claude/hooks/link-hint.js` (PostToolUse on Write|Edit|MultiEdit|Read) | Wrong path-shape in tool results — annotates agent context with the correct cwd-relative form |
| Rule | `file-references.md` in the rule home | Declarative discipline: when to link, when to use prose, pre-emit checklist |
| Skill | (none yet — Stop-hook validator is on roadmap) | Final check before turn ends |

Each layer covers what the others miss:
- The hook annotates context with correct paths BEFORE the agent emits a link.
- The rule documents the discipline for the agent to apply.
- A future Stop-hook validator would catch any link that still slipped through.

## When to layer (defense-in-depth) vs. when not to (single-layer is sufficient)

### Layer when

- The behavior matters enough that one failure is expensive (security, data loss, customer-facing copy)
- A single-layer defense has known gaps (e.g., subagent isolation breaks parent hooks)
- The friction log, or the person's own examples, show recurring violations despite a single-layer defense

### Don't layer when

- The behavior is low-stakes and a single layer suffices (e.g., stylistic preferences)
- Layering would add maintenance cost without clear benefit
- The behavior is event-bounded — a hook alone covers it

## Subagent isolation is the canonical reason to layer

Per [anthropics/claude-code#43772](https://github.com/anthropics/claude-code/issues/43772), sub-agents bypass parent hooks. This means:

- Any output discipline relying on hooks (for example link-hint or governance-protector, where installed) is NOT enforced when a sub-agent generates content.
- Forge's 6 writer sub-agents (`forge-skill-writer`, `forge-hook-writer`, `forge-rule-writer`, `forge-agent-writer`, `forge-mcp-writer`, `forge-memory-writer`) must self-enforce output discipline inline because the parent hooks aren't active.
- The `forge-validator` sub-agent runs AFTER writers with parent-hook context active and catches what the writers missed.

This three-layer dance (writer's inline discipline → validator's post-write check → parent agent's hook context) is itself defense-in-depth, applied at the sub-agent architecture level.

## Anti-patterns

### Single-layer over-trust

"I have a rule for this, so we're good." → Rules are adherence-based; under context pressure the agent skips them. Single-rule defense is rarely sufficient for high-stakes behavior.

### Layer mismatch

"Let me write a rule to enforce X." → If enforcement matters, write a HOOK. Rules document; hooks enforce. Don't confuse them.

### Over-layering on low-stakes behavior

"Let me write a hook AND a rule AND a skill for naming files." → Three layers for taste preferences is over-engineering. Use ONE layer that matches the stakes.

## How the Harness-Advisor surfaces this

When `forge-triage` classifies a new piece of logic, it considers:

1. Does this need deterministic enforcement? → HOOK
2. Does this also benefit from procedural reinforcement? → Optionally add a SKILL trigger
3. Does this also benefit from documented contract? → Optionally add a RULE

For high-stakes behaviors, expect a multi-bucket verdict:

```
Bucket: HOOK (PreToolUse) — primary enforcement
+ also recommended: RULE for documentation
Reason: Block-X-via-instruction has failed before; needs deterministic.
+ optional: SKILL trigger phrases so user can request the audit anytime.
```

## Cross-References

- [[6-layer-taxonomy]] — the 6 layers in detail
- [[bucket-decision-tree]] — Harness-Advisor classification logic
- `forge/references/per-layer/build-rule.md` — where a rule lives so that it loads
