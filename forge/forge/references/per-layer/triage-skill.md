---
release: core
---
# Triage for skill components

## When this applies
User wants a multi-step procedural workflow activated by intent or `/<command>` — e.g., 'review my SEO', 'plan a campaign'. Skills have progressive disclosure and structured artifacts.

## Inputs needed
- The intent phrases that should activate the skill
- The expected number of steps + tier (1=single file, 2=workflow, 3=multi-skill, 4=ecosystem)
- External tools needed (MCPs, CLI tools)
- Whether existing skills overlap (Skill catalog check)

## Step-by-step
1. Resolve the workflow shape — multi-step with structured output = skill; declarative = rule; specialist with restricted tools = agent.
2. Check the ecosystem catalog (`forge/scripts/ecosystem_index.py`) for existing coverage.
3. If existing skill is close, recommend EXTEND_EXISTING or IMPROVE; if substantively new, CREATE.
4. Emit verdict with tier recommendation: `Bucket: SKILL / Action: CREATE / Tier: <1-4> / Scaffold: staging/skills/<name>/`.

## Pitfalls
- Building a Tier 4 ecosystem on day 1 — start Tier 1, evolve up only when needed.
- Vague description fields — vague triggers create ambient-fire across 5+ skills.
- Bundling unrelated workflows under one skill — split early; sub-skills are cheap to spin out.

## See also
- [[triage-agent]] — when restricted-tool isolation matters
- [[bucket-decision-tree]]
- [[anatomy]] — skill anatomy reference
