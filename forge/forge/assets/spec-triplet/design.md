---
release: core
---
<!-- TEMPLATE — copy into your build dir, fill the <PLACEHOLDERS>, delete guidance comments. -->
# Design — <FEATURE_NAME>

How the system in `requirements.md` will be built. This is the second leg of the spec triplet: `requirements.md` says *what*, this file says *how*, and `tasks.md` turns it into ordered, traceable work. Reference requirements by their `R<N>` IDs throughout so design decisions stay anchored to the contract.

## Architecture overview

<!-- 2–4 sentences + an optional ASCII sketch. State the shape, the boundary, and the data flow. -->
<HIGH_LEVEL_SHAPE: e.g. "A <service-type> exposing <interface>; <data-store> for persistence; <external-dependency> for <reason>.">

```
<OPTIONAL_ASCII_DIAGRAM: client → <component-A> → <component-B> → <store>>
```

## Components

<!-- One row per unit of code. Name it, state its single responsibility, list the R<N>s it serves. -->

| Component | Responsibility | Serves |
|---|---|---|
| `<component-1>` | <single responsibility> | R1, R2 |
| `<component-2>` | <single responsibility> | R<N> |

## Data models

<!-- The entities and their fields. Note keys, constraints, and which requirement drives each field. -->

### `<EntityName>`
| Field | Type | Notes |
|---|---|---|
| `<field>` | `<type>` | <constraint / default / which R<N> requires it> |
| `<field>` | `<type>` | <constraint> |

## Error handling

<!-- Map the IF/THEN (unwanted-condition) requirements to concrete handling. One row per failure mode. -->

| Failure mode | Trigger | Handling | Requirement |
|---|---|---|---|
| <e.g. duplicate email> | <when it happens> | <what the system does + user-facing result> | R1 |
| <failure-mode-2> | <trigger> | <handling> | R<N> |

## Testing strategy

State how each requirement gets proven. The **acceptance layer is the eval set** — author it per the skill eval-set methodology in `forge/references/eval-strategy.md` (§"Skill eval — prompt-replay → multi-agent grading"): a co-located eval set at `<component>/evals/<set-name>.json` carrying trigger cases, should-NOT-trigger negatives, and edge cases. Negative tests are non-negotiable (see eval-strategy §"Cross-cutting principles").

- **Unit:** <what you unit-test, and which R<N>s that covers>
- **Integration:** <cross-component / end-to-end paths under test>
- **Acceptance (eval set):** every `R<N>` maps to ≥1 eval-set entry; run via `forge-eval`. Include should-NOT-fire negatives for any behavior gated by a `WHILE`/`WHERE` condition.
- **Trace check:** run `spec_trace.py <spec-dir>` so no requirement ships without a task in `tasks.md`.
