---
release: core
---
<!-- Steering file (Kiro "steering-files" pattern; persists domain context across agent sessions). Claude Code equivalent: AGENTS.md; a sibling CLAUDE.md is only the `@AGENTS.md` import shim. -->
<!-- TEMPLATE — copy into your build, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Product — <PRODUCT_NAME>

The product/domain "why". Load this so any agent session shares the same understanding of what is being built and for whom, without re-deriving it from code.

## Problem

<!-- What pain exists today? Who feels it, how often, how badly? Keep it concrete. -->
<THE_PROBLEM>

## Users

<!-- Who uses this. Primary first. Note their context and what they're trying to get done. -->
- **<primary user>** — <context / job-to-be-done>
- **<secondary user>** — <context / job-to-be-done>

## Domain context

<!-- The non-obvious facts, vocabulary, rules, and constraints of this domain an outsider would miss. -->
- <domain fact / term / rule 1>
- <domain fact / term / rule 2>

## Success definition

<!-- What "working" means in outcome terms, not features. Make it observable. -->
- <observable success signal 1>
- <observable success signal 2>

## Non-goals

<!-- What this product deliberately does NOT do. Prevents scope creep in agent sessions. -->
- <explicitly out of scope 1>
- <explicitly out of scope 2>
