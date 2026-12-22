---
release: core
---
# Build for skill components

## When this applies
After plan-skill completes, scaffold the SKILL.md + references + scripts.

## Inputs needed
- Plan output: name, tier, trigger keywords, sub-skill list, reference list, script list

## Step-by-step

> All commands below run from the **Forge folder**; give `--path` the full path of the user's own `staging/skills` folder.
> No Python: follow `forge/references/without-python.md`.

1. Run `python3 forge/scripts/init_component.py <name> --tier <1-4> --path staging/skills` to scaffold the tree.
   The skill name is a **positional** argument — there is no `--layer` or `--name` flag. Optional:
   `--sub <a,b,c>` for Tier 3+ sub-skills. Full signature: `<name> --tier <1-4> [--path <dir>] [--sub <a,b,c>]`.
2. Spawn `forge-skill-writer` sub-agent with the per-layer reference and the chosen template (`minimal.md` / `workflow.md` / `multi-skill.md` / `ecosystem.md`).
3. Fill in description, body, references, scripts.
4. If Tier 3+, recursively scaffold sub-skills under `skills/<sub-skill>/`.
5. Validator pass: run `python3 forge/scripts/validate_component.py staging/skills/<name>`.

## Pitfalls
- Starting at Tier 4 — start Tier 1 and evolve up as needed.
- Vague description — see `description-guide.md` for specificity rules.
- SKILL.md >500 lines — refactor content into references.
- A `## Changelog` / `## Version` / `## Evolution log` section in the body. Version history goes in `references/changelog.md` (scaffolded by `init_component.py`); the body gets at most one pointer line. See `anatomy.md` § "Version history lives in `references/changelog.md`".
- Missing scripts/ for skills that need deterministic execution.

## See also
- [[plan-skill]]
- [[review-skill]]
- [[publish-skill]]
- [[anatomy]]
