---
release: core
---
# Upstream-Eval for agent components

## When this applies
Run gap analysis against pinned upstream sub-agent collections.

**Someone sent you one agent?** That is the plain path: `forge-upstream-eval` "Compare what I was sent". The steps here are for the maintainer's pinned repos.

## Inputs needed
- Pinned upstream agent repos
- Local agent catalog

## Step-by-step
1. Fetch upstream agent definitions.
2. Diff against local equivalents.
3. Surface adoption candidates: new tool restrictions, system prompt patterns, model+effort changes.
4. Emit report; queue adoption review.

## Pitfalls
- Adopting upstream tool-list changes blindly — may broaden access unsafely.
- Following upstream model+effort defaults without re-eval on your eval set.
- Failing to track which upstream agents you've already adopted patterns from.

## See also
- [[review-agent]]
- [[evolve-agent]]
