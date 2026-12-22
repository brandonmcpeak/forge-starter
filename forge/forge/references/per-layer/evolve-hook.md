---
release: core
---
# Evolve for hook components

## When this applies
Improve an existing hook based on false-positive rate, missed cases, or governance friction.

## Inputs needed
- The hook script path
- False-positive cases (from logs or user reports)
- Missed cases the hook should have caught

## Step-by-step
1. Tighten the **in-body path filter** to reduce false positives — usually not the matcher.
   Matchers are tool-name-only regexes; a path-scoped hook has no narrower matcher available
   (see [[plan-hook]] step 2). Dropping a tool from the matcher entirely is the one real
   tightening move, and it changes what the hook can see.
2. Add cases the hook missed — expand the decision logic without broadening the matcher.
   **Re-time the hook after adding logic:** `time (echo '<payload>' | node <hook>.js)`.
   Hot-path budget is ~50 ms. Because matching hooks run in parallel, a hook that grows to
   several hundred ms becomes the critical path for every call of that tool — far more
   expensive than any number of additional fast hooks (~2–4 ms each).
3. Verify the kill-switch still works after the change.
4. Re-test in synthetic + live mode before redeploying as in `publish-hook.md`.
5. Update `~/.claude/settings.json` if matcher changed.
6. Only for a setup that also runs Cursor. Dual-harness: measure Output → Hooks before adding aliases. Do not dual-name Bash. MCP needs `MCP:` only because import does not remap it.

## Pitfalls
- Broadening the matcher to catch one new case — fires on 10 more unwanted cases.
- Removing the kill-switch 'because the hook is stable' — never remove it.
- Live-editing the deployed hook without staging — an untested change is live at once, and it bypasses the governance pause where one exists.
- Forgetting timeout adjustments after adding complex logic.

## See also
- [[review-hook]]
- [[plan-hook]]
- [[publish-hook]]
