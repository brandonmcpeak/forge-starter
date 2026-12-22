---
release: core
---
# Review for skill components

## When this applies
Audit an existing skill for description accuracy, structure, progressive disclosure, and best-practice compliance.

## Inputs needed
- SKILL.md path
- Recent trigger logs (if instrumented)
- Comparable skills in the catalog

## Step-by-step
1. Check description specificity: 5-10 trigger keywords, clear scope, no ambient-fire overlap with other skills.
2. Check frontmatter completeness: name, description, optional metadata.
   - Run the description claim check (`forge-review` Step 3.5): `claim-auditor` reads the description as the claim and the body plus `references/` and `scripts/` as the source. Zero claims listed is a failed check, not a pass.
3. Check body length: <500 lines / <5000 tokens.
4. Check progressive disclosure: references in `references/`, scripts in `scripts/`, templates in `assets/templates/`.
5. Check tier appropriateness: don't over-engineer.
5a. Run `python3 forge/scripts/skill_hygiene.py <skill-dir>`. Report every finding (body changelog section, `### vX.Y.Z` headings, changelog-shaped frontmatter key, version entries in `graduation_notes`, body over 500 lines) as a raised item with the fix-now question. Never auto-fix.
6. Score on 0-100 rubric (see `forge/references/testing-guide.md`).

## Pitfalls
- Vague descriptions that fire alongside 5+ other skills (ambient-fire failure mode).
- SKILL.md body >500 lines — refactor.
- Version history in the body. It costs its full size on every activation; it belongs in `references/changelog.md` (`anatomy.md`).
- Reference files >200 lines — split.
- Missing scripts/ for skills that should have deterministic execution.

## See also
- [[plan-skill]]
- [[evolve-skill]]
- [[anatomy]]
- [[description-guide]]
