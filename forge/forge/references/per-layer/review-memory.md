---
release: core
---
# Review for memory components

## When this applies
Audit memory entries for scope, type, and staleness.

## Inputs needed
- Target memory file (`AGENTS.md` or a sibling indexed by `MEMORY.md`)
- Specific entries to review (or all)

## Step-by-step
1. Check scope: entry is at the right level (global / subtree / per-project).
2. Check type per auto-memory taxonomy.
3. For feedback/project: confirm **Why:** and **How to apply:** lines present.
4. Check freshness: project-type entries decay fast; verify against current code/state.
5. Check duplication: does this entry overlap with a rule or another memory?

## Pitfalls
- Stale project-type memories that no longer match reality.
- User-type memories that read as negative judgments.
- Memory entries that should be rules (or vice versa).
- MEMORY.md entries with full content inline — index only; content in sibling files.

## See also
- [[plan-memory]]
- [[evolve-memory]]
