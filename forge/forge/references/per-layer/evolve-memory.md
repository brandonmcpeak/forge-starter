---
release: core
---
# Evolve for memory components

## When this applies
Audit and update memory entries for staleness, duplication, or scope creep.

## Inputs needed
- Target memory file(s)
- Period of last review

## Step-by-step
1. Walk the target file. For each entry: is it still true? Is it still useful?
2. Update relative dates to absolute ISO 8601 dates (per the global `AGENTS.md` auto-memory rule).
3. Remove or consolidate duplicates.
4. Move entries to a more appropriate scope if the original was wrong.
5. Promote recurring 2-3-instance patterns to a memory or skill if they aren't there yet.

## Pitfalls
- Saving memories that should be rules — rules belong in the rule home (see `forge/references/per-layer/build-rule.md`).
- Letting project-type entries go stale for >90 days — they should decay.
- Editing memory without verifying current code state — memory is point-in-time.

## See also
- [[review-memory]]
- [[plan-memory]]
