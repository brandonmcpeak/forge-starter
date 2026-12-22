---
release: core
---
<!-- Steering file (Kiro "steering-files" pattern; persists domain context across agent sessions). Claude Code equivalent: AGENTS.md; a sibling CLAUDE.md is only the `@AGENTS.md` import shim. -->
<!-- TEMPLATE — copy into your build, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Tech — <PRODUCT_NAME>

Tech stack, dependencies, tooling, and constraints. Load this so agents use the chosen tools and respect the boundaries instead of reaching for defaults.

## Stack

<!-- Language(s), runtime, framework(s), data store. Pin major versions where it matters. -->
- **Language / runtime:** <e.g. TypeScript on Node 20>
- **Framework:** <e.g. Next.js 15>
- **Data store:** <e.g. Postgres 16>
- **<other layer>:** <choice>

## Key dependencies

<!-- The libraries that shape how code is written. Note WHY each was chosen so agents don't swap it. -->
- `<dependency>` — <what it's for / why this one>
- `<dependency>` — <what it's for / why this one>

## Tooling

<!-- Build, test, lint, format, deploy. Give the actual commands. -->
- **Build:** `<command>`
- **Test:** `<command>`
- **Lint / format:** `<command>`
- **Deploy:** `<command / pipeline>`

## Constraints

<!-- The hard boundaries: versions, perf budgets, platform limits, security rules, "do not add X". -->
- <constraint 1: e.g. "must run on Node 20; no Node 22-only APIs">
- <constraint 2: e.g. "no new runtime dependencies without approval">
- <constraint 3: e.g. "p95 request latency < 200ms">
