---
release: core
---
# Upstream-Eval for skill components

## When this applies
Run gap analysis against pinned donor skill repositories — fetch new commits, surface adoption candidates.

**Someone sent you one skill?** That is the plain path: `forge-upstream-eval` "Compare what I was sent". The steps here are for the maintainer's pinned repos.

## Inputs needed
- The list of pinned upstream repos (the maintainer pin registry, source-tree only)
- The local skill catalog

## Step-by-step
1. Pull fresh checkouts of each pinned upstream (maintainer pipeline, source-tree only).
2. For each pin: diff HEAD vs. pinned commit; collect new patterns, file changes, deletions.
3. Run an LLM-grade comparison: which upstream changes are adoption candidates?
4. Emit a dated gap-analysis report for interactive review.
5. Update pinned commit references if no significant changes; otherwise queue an adoption review.

## Pitfalls
- Cherry-picking without LLM-grade review — upstream patterns can be wrong for your context.
- Failing to pin commits — drift makes gap analysis impossible.
- Ignoring deletions — sometimes upstream removed a pattern for a reason; following them is wise.

## See also
- [[review-skill]]
- [[evolve-skill]]
