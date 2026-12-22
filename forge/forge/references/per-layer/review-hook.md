---
release: core
---
# Review for hook components

## When this applies
Audit an existing hook script for correctness, safety, and performance.

## Inputs needed
- The hook script path
- The matcher pattern in `~/.claude/settings.json`
- Recent invocation logs if available

## Step-by-step
1. Check JSON I/O contract: reads stdin via JSON.parse, writes stdout via JSON.stringify.
2. Check kill-switch: `CLAUDE_HOOK_<NAME>_DISABLED=1` short-circuit at top.
3. Check matcher narrowness: does it fire only when needed?
4. Check timeout: hook should complete in well under the budget (5-10s).
5. Check error handling: errors emit `{}` and log to stderr, not throw.
6. Where `~/.claude/hooks/governance-protector.js` exists, check governance-pause awareness if the hook writes to `~/.claude/`.
7. A prompt hook (`"type": "prompt"` in `settings.json`) has no script: skip steps 1, 2 and 5. Check its wording is specific, its matcher is narrow, and it was tried on cases that must pass and cases that must be blocked.

## Pitfalls
- Hooks that throw on bad input — kills downstream hooks.
- Hooks with broad matchers like `*` that fire on every tool call.
- Hooks without a kill-switch — a bug blocks the entire session.
- Hooks doing network I/O without timeout — degrades session UX.

## See also
- [[plan-hook]]
- [[evolve-hook]]
- [[hooks-reference]]
