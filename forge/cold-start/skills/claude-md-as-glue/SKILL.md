---
release: core
name: claude-md-as-glue
description: "House rule. Load before creating or editing a CLAUDE.md or AGENTS.md file: where instructions belong."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/claude-md-as-glue.md. Change that file, not this one. -->

# CLAUDE.md as Glue (Vendor-Neutral Convention)

## BLUF

Every `CLAUDE.md`, including `~/.claude/CLAUDE.md`, is a one-line `@AGENTS.md` import shim. All
instruction content lives in the sibling `AGENTS.md`. Agent-neutral tooling reads `AGENTS.md`
directly, and Claude Code loads the same source through the shim while walking up the tree.

## When this rule applies

Load this rule when ANY of the following is true:

- About to create or edit any `CLAUDE.md`, including the global file.
- Adding non-pointer content to a `CLAUDE.md`.
- Onboarding a new project / repo / subtree.
- Auditing governance-file drift between `CLAUDE.md` and a sibling `AGENTS.md`.

## Hard rule

The complete file body must be the sibling import, so Claude Code loads `AGENTS.md`:

```markdown
@AGENTS.md
```

The `@AGENTS.md` line is the load mechanism: Claude Code pulls the imported file into context. This is
stronger than a prose "see AGENTS.md," which loads only if the agent chooses to read it. See
`wiring-local-governance.md` for the full load model.

Forbidden in any `CLAUDE.md`:
- Frontmatter, comments, provenance notes, or extra import lines.
- Cold-start order, role definitions, route gates, any operational content.
- Anything that duplicates or extends `AGENTS.md`.

## Why

1. **Vendor neutrality.** Cursor, Windsurf, Codex, and Claude Code can share `AGENTS.md`. Claude Code
   uses `CLAUDE.md` only to import that source. One source of truth means tool-switching costs less.
2. **Drift elimination.** Two files with overlapping content drift. The pointer pattern makes drift
   impossible.
3. **Token cost.** Duplicate instruction bodies waste context. The one-line shim adds only the import.

## Migration pattern (when collapsing an existing dual-file setup)

1. Read both files. Identify content unique to `CLAUDE.md` vs. already in `AGENTS.md`.
2. Merge unique content into `AGENTS.md` at sensible insertion points (cold-start order near the top;
   role-scope details near roles). Do not just append.
3. Archive the original `CLAUDE.md` to the nearest `archive/`
   (e.g., `archive/CLAUDE_pre-glue-conversion_<YYYY-MM-DD>.md`).
4. Replace the complete `CLAUDE.md` body with the one-line pointer.
5. Bump the `AGENTS.md` version and add a changelog entry naming the merge.

## Default posture (opinionated) and adopter preference

This convention is the system default: `AGENTS.md` is the instruction home and the sibling
`CLAUDE.md` is exactly `@AGENTS.md`. The single source prevents hierarchy drift.

## When this rule does NOT apply

- A directory that has no instruction file and does not need one. Do not create either file there.

## Enforcement

Declarative rule only (per `defense-in-depth.md`). No hook backs this rule by default - recurrence is
low (new-subtree onboarding). Add a hook only if violators accumulate.

## See also

- `defense-in-depth.md` - the layering frame this rule sits in.
