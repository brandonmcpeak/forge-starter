---
release: core
---
# Phase-0 Triage Gate

Before any `/forge plan` or `/forge build`, the triage gate determines whether
a new skill should actually be created, or whether an existing skill should be improved,
composed, or clarified instead.

This is the first step in every interactive `/forge` invocation. It prevents the
single most common waste pattern: building a skill that already exists.

## Decision Tree

The gate produces one of five outcomes:

| Decision | Meaning | Next Step |
|---|---|---|
| **USE_EXISTING** | High-confidence match to an existing skill | Point user to the skill; no build |
| **IMPROVE** | Partial match — user's need is covered but the skill has gaps | Route to `/forge evolve` |
| **CREATE** | Low confidence — no adequate existing coverage | Proceed to `/forge plan` |
| **COMPOSE** | Intent spans multiple existing skills | Design a composition or orchestrator |
| **CLARIFY** | Intent is ambiguous — cannot determine fit | Ask 1-2 clarifying questions first |

## Confidence Thresholds

The ecosystem index (`~/.cache/forge/ecosystem.json`) is queried with the user's
stated intent. Confidence is scored based on:
- Description keyword overlap with existing skill descriptions
- Trigger phrase matching
- Tier/scope alignment
- Domain/tag similarity

| Confidence | Decision |
|---|---|
| ≥80% match to one skill | USE_EXISTING |
| 50–79% match to one skill | IMPROVE (or COMPOSE if multiple partial matches) |
| <50% match to any skill | CREATE |
| High match to 2+ skills, no single dominant | COMPOSE |
| Intent ambiguous (no clear domain match) | CLARIFY |

## Ecosystem Index Scope

The index covers:
- Custom skills in this repo's `skills/`
- Skills in a sibling skills library, if one is present alongside this repo
- Installed skills from upstream libraries (as listed in `SKILLS_REGISTRY.md`, where the setup has one)

Plugin skills (anthropic-skills, vercel, superpowers) are **not** included in the
triage scan. They have their own routing and may activate automatically.

The index is cached at `~/.cache/forge/ecosystem.json`. Refresh with:
`/forge upstream-eval list` or `python3 forge/scripts/ecosystem_index.py --refresh`

## Triage Process in Practice

When the user says something like "I want to build a skill for X":

1. Load the ecosystem index (from cache or rebuild if >24h stale)
2. Score intent against all indexed skills
3. Present the triage result:
   - **USE_EXISTING**: "A skill for this already exists: `skill-name`. Want to see it?"
   - **IMPROVE**: "The closest match is `skill-name` (score: 67%) but it doesn't cover [gap]. Want to improve it instead?"
   - **CREATE**: "No existing skill covers this intent with sufficient confidence. Proceeding to plan..."
   - **COMPOSE**: "Your intent spans two existing skills: `skill-a` + `skill-b`. Should we build an orchestrator?"
   - **CLARIFY**: "I need a bit more context — are you trying to [option A] or [option B]?"
4. Await user confirmation before proceeding

## Bypass

If the user explicitly says "build a new skill" or "create a new skill" (not just "I want a skill for X"),
and the intent is unambiguous, the triage gate can be soft-bypassed — but a USE_EXISTING
warning is still surfaced if confidence is ≥80%.

Hard bypass: `/forge build --no-triage <name>` skips triage entirely.
