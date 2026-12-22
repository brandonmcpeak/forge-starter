---
release: core
type: AGENTS_MD
status: Active
version: 1.0
scope: <global | subtree>
---

# AGENTS.md — <subtree name>

## Override scope

This file overrides global instructions for the subtree rooted at this path.

## Local conventions

- <convention 1>
- <convention 2>

## Conditional rule loading

Rules to load when in this subtree (`@`-reference, NOT inline):

- ~/.claude/rules-conditional/<rule-name>.md (only where a rule router exists; without one, leave this section out: rules in ~/.claude/rules/ load by themselves)

## See also

- Global preferences and instructions: ~/.claude/AGENTS.md
- Claude load shim: sibling CLAUDE.md containing only `@AGENTS.md`
- Parent AGENTS.md (if applicable): ../AGENTS.md
