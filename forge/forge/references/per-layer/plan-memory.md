---
release: core
---
# Plan for memory components

## When this applies
After triage routes to MEMORY, plan the entry: which file, which section, which type.

## Inputs needed
- The fact / preference / state to persist
- Scope: global / subtree / per-project
- Type per auto-memory taxonomy: user / feedback / project / reference
- The H2 heading (if an `AGENTS.md` section) or the entry slug (if indexed by `MEMORY.md`)

## Step-by-step
1. Pick the file by scope: global → `~/.claude/AGENTS.md` (or `~/.claude/CLAUDE.md` where there is no `AGENTS.md`); per-subtree → `AGENTS.md` at the right root; per-project session memory → a sibling file indexed by `MEMORY.md`.
2. Pick the type per the auto-memory section in `~/.claude/AGENTS.md`. Mistyping makes future recall harder.
3. Draft the entry. Lead with the rule/fact; add **Why:** and **How to apply:** lines for feedback/project types.
4. If scope = global preferences, plan an H2 section. If scope = per-project memory, plan a sibling file in `memory/` + index entry.

## Pitfalls
- Saving in-conversation state as memory — pollutes future sessions.
- Duplicating across scopes — pick one canonical location.
- Forgetting the **Why:** line on feedback memories — without rationale, future-you can't judge edge cases.

## See also
- [[build-memory]]
- [[publish-memory]]
