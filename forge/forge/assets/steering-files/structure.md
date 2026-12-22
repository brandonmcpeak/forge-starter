---
release: core
---
<!-- Steering file (Kiro "steering-files" pattern; persists domain context across agent sessions). Claude Code equivalent: AGENTS.md; a sibling CLAUDE.md is only the `@AGENTS.md` import shim. -->
<!-- TEMPLATE — copy into your build, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Structure — <PRODUCT_NAME>

Project/codebase layout + naming and organization conventions. Load this so agents put new files in the right place and name them consistently across sessions.

## Directory layout

<!-- The tree as it should be. Annotate what each top-level dir holds. Keep it current. -->

```
<repo-root>/
  <dir-1>/        # <what lives here>
  <dir-2>/        # <what lives here>
    <subdir>/     # <what lives here>
  <dir-3>/        # <what lives here>
```

## Naming conventions

<!-- Files, modules, components, tests. State the case style and any required affixes. -->
- **Files:** <e.g. kebab-case; one component per file>
- **Modules / classes:** <e.g. PascalCase>
- **Tests:** <e.g. `<name>.test.<ext>` co-located beside source>
- **<other category>:** <convention>

## Organization principles

<!-- The "why it's laid out this way" rules. Where new code goes; what NOT to mix. -->
- <principle 1: e.g. "feature-first folders, not layer-first">
- <principle 2: e.g. "shared utilities only in `lib/`, never cross-imported between features">

## Where new things go

<!-- Quick lookup table so an agent never has to guess placement. -->

| New artifact | Goes in |
|---|---|
| <e.g. a new feature> | `<path>` |
| <e.g. a shared helper> | `<path>` |
| <e.g. a test fixture> | `<path>` |
