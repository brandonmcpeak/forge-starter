---
release: core
---
# Triage for memory components

## When this applies
User wants information to persist across sessions — facts, preferences, project state, voice rules. Memory configs live in `AGENTS.md` or in sibling files indexed by per-project `MEMORY.md`. Claude's sibling `CLAUDE.md` contains only `@AGENTS.md` and carries no instruction content.

## Inputs needed
- The fact, preference, or state to persist
- Scope: global (`~/.claude/AGENTS.md`), subtree (`AGENTS.md` at the appropriate root), or per-project (`MEMORY.md` index + sibling file)
- Type: user / feedback / project / reference (per auto-memory schema)

## Step-by-step
1. Confirm the information needs cross-session persistence — if it's just for this conversation, skip.
2. Pick the scope: global preferences → `~/.claude/AGENTS.md` (or `~/.claude/CLAUDE.md` where there is no `AGENTS.md`); per-subtree convention → the local `AGENTS.md`; per-project session memory → a sibling file indexed by `MEMORY.md`.
3. Pick the type per the auto-memory taxonomy in `~/.claude/AGENTS.md`.
4. Emit verdict: `Bucket: MEMORY CONFIG / Action: CREATE / Target: <AGENTS.md|MEMORY.md sibling> / Section: <H2 heading or entry slug>`.

## Pitfalls
- Saving an ephemeral task detail as memory — it pollutes future sessions.
- Writing memory content directly into `MEMORY.md` — that file is an index; entries go in sibling files.
- Duplicating a memory across global + per-project — pick one scope.

## See also
- [[triage-rule]] — when the 'memory' is really a constraint
- [[bucket-decision-tree]]
