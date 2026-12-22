---
release: core
---
# Build for memory components

## When this applies
After plan-memory completes, write the memory entry to the right file.

## Inputs needed
- Plan output: target file, scope, type, content (rule + Why + How to apply for feedback/project types)

## Step-by-step
1. For global instructions: edit `~/.claude/AGENTS.md` to add the H2 section. Leave `~/.claude/CLAUDE.md` as exactly `@AGENTS.md`. If this setup has no `~/.claude/AGENTS.md`, the global file is `~/.claude/CLAUDE.md`: edit that one, and do not create an `AGENTS.md` that nothing loads.
2. For per-subtree AGENTS.md: edit the AGENTS.md at the right tree root.
3. For per-project MEMORY.md: write a sibling file in the project's `memory/` dir + add an index line to `MEMORY.md`.
4. Spawn `forge-memory-writer` sub-agent if drafting feedback/project memories with **Why:** / **How to apply:** scaffolding.
5. Validator pass: confirm scope and type match the auto-memory taxonomy.

## Pitfalls
- Writing memory body directly into `MEMORY.md` — `MEMORY.md` is the index; bodies go in sibling files.
- Saving conversation-only state — pollutes future sessions.
- Duplicating across scopes — pick the right scope and stick to it.
- Missing the **Why:** line on feedback/project memories — required by the global `AGENTS.md` auto-memory spec.

## See also
- [[plan-memory]]
- [[review-memory]]
- [[publish-memory]]
