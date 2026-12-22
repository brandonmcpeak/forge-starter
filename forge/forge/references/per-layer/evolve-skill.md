---
release: core
---
# Evolve for skill components

## When this applies
Improve a skill based on triggering accuracy, body bloat, or new requirements.

## Inputs needed
- SKILL.md path
- Trigger / mistrigger data
- User feedback (under/over-triggering)

## Step-by-step
1. For under-triggering: add more specific keywords to description.
2. For over-triggering / ambient-fire: narrow the description and add 'NOT for X' clauses.
3. For body bloat: extract sections into `references/`.
4. For new requirements: consider sub-skill spin-out if the addition is large.
5. Record the change in `references/changelog.md` (newest first) and bump `version:` in frontmatter. Never add a version section to the body.
6. Hygiene raise: run `python3 forge/scripts/skill_hygiene.py <skill-dir>`. For each finding, **raise it to the operator; do not fix it silently**: "this skill carries its changelog in the body (N lines, ~T tokens per activation) / is N lines; fix now?" A body changelog move is mechanical and safe to do on a yes. An over-budget body split is a proposal and its own packet. If a decision log names the current changelog location as the home, the owner decides.
7. Run an eval pass via `forge-eval` to verify the change.

## Pitfalls
- Removing keywords blindly — verify with eval before shipping.
- Adding a sub-skill prematurely — inline first, split when bloat is real.
- Touching multiple things at once — change description OR body OR scripts, not all three.
- Skipping eval pass after change.

## See also
- [[review-skill]]
- [[plan-skill]]
- [[eval-skill]]
