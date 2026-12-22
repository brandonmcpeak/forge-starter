---
release: core
---
# Publish for memory components

## When this applies
Apply a memory edit to `AGENTS.md` or to a sibling file indexed by `MEMORY.md`.

## Inputs needed
- Memory entry to publish
- Target file

## Step-by-step
1. For global `~/.claude/AGENTS.md`: edit (through the governance pause where `~/.claude/hooks/governance-protector.js` exists; otherwise show the person the change and write it on their yes). Verify its sibling `CLAUDE.md` remains exactly `@AGENTS.md`. If this setup has no `~/.claude/AGENTS.md`, the global file is `~/.claude/CLAUDE.md`: edit that one, and do not create an `AGENTS.md` that nothing loads.
2. For per-subtree AGENTS.md: edit at the right tree root.
3. For per-project MEMORY.md + sibling: write the sibling file in `memory/`, then add the index entry to `MEMORY.md`.
4. Verify by re-opening a fresh session and confirming the memory loads in the system-reminder block.

## Pitfalls
- Writing memory content directly into MEMORY.md instead of a sibling file.
- Forgetting to update MEMORY.md index after adding a sibling.
- Subtle YAML errors in AGENTS.md frontmatter — Obsidian + parsing both break.

## See also
- [[plan-memory]]
- [[build-memory]]
- [[review-memory]]
