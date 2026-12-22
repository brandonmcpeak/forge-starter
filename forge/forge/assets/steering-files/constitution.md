---
release: core
---
<!-- Steering file. "Constitution" is GitHub Spec-Kit's term for the immutable principles a build must never violate. Claude Code equivalent: AGENTS.md; a sibling CLAUDE.md is only the `@AGENTS.md` import shim. -->
<!-- TEMPLATE — copy into your build, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Constitution — <PRODUCT_NAME>

The non-negotiable rules this build must never violate. Unlike `product.md` / `tech.md` (which evolve), these are **immutable** for the life of the project. Every plan, design, and task is checked against them; a violation blocks the work, it does not get traded off.

<!-- State each as a SHALL/SHALL NOT principle + a one-line rationale. 3–5 to start. Keep them few and absolute — a constitution everyone edits is just a backlog. -->

## Principles

### P1 — <short title>
THE BUILD SHALL <non-negotiable behavior>.
<!-- Rationale: <why this is immutable, not just a preference> -->

### P2 — <short title>
THE BUILD SHALL NOT <forbidden behavior>.
<!-- Rationale: <why> -->

### P3 — <short title>
THE BUILD SHALL <non-negotiable behavior>.
<!-- Rationale: <why> -->

<!-- Illustrative examples (replace with yours):
### P1 — No secrets in source
THE BUILD SHALL NOT commit credentials, tokens, or keys to version control.

### P2 — Tests gate merges
THE BUILD SHALL keep the test suite green; no merge to main with failing or skipped acceptance evals.

### P3 — Backward compatibility
THE BUILD SHALL NOT break a published API contract without a versioned migration path.
-->

<!-- Add more below if needed. Resist growth — immutable means immutable. -->

### P<N> — <short title>
THE BUILD SHALL <non-negotiable behavior>.
<!-- Rationale: <why> -->
