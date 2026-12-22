---
release: core
---
# Plan for skill components

## When this applies
After triage routes to SKILL, plan the architecture: tier, sub-skills, references, scripts.

## Inputs needed
- Skill name (kebab-case)
- Tier (1-4) — start at 1 unless requirements force higher
- Trigger keywords (5-10 natural phrases)
- Sub-skill list (if Tier 3+)
- External tools (MCPs, scripts, CLI)
- Reference files (focused, <200 lines each)

## Step-by-step
1. Define the use cases (top 2-3). Each needs a trigger + steps + expected output.
2. Pick the tier — 1=single file, 2=workflow with refs, 3=multi-skill with sub-skills, 4=ecosystem.
3. Decompose into sub-skills if Tier 3+. Each sub-skill is a separate SKILL.md.
4. Draft the description field — this is the activation trigger; specificity matters.
5. List the references needed; each is <200 lines.
6. List the scripts needed; each has CLI + JSON output.

## Pitfalls
- Building Tier 4 on day 1 — start Tier 1, evolve to higher tiers when usage proves the need.
- Vague description that fires alongside 5+ other skills — the ambient-fire failure mode.
- Cramming reference content into SKILL.md body — keep SKILL.md under 500 lines / 5000 tokens.
- Skipping scripts — most non-trivial skills need deterministic execution helpers.

## See also
- [[build-skill]]
- [[anatomy]]
- [[description-guide]]
