---
release: core
---
# Triage for hook components

## When this applies
User wants to add behavior that fires deterministically on a tool call, prompt submit, session start, or stop. Safety-critical or destructive-action-blocking logic always belongs here, not in a rule.

## Inputs needed
- The trigger event (PreToolUse, PostToolUse, SessionStart, UserPromptSubmit, Stop, PreCompact, PostToolUseFailure)
- The intended decision shape (block / allow / annotate context / inject)
- Whether existing hooks already cover the case (grep `~/.claude/hooks/`)

## Step-by-step
1. Match the user's intent to one of 7 hook events. Use the event-keyword table in `forge/references/hooks-reference.md`.
2. Confirm the case is not better served by a rule (rules don't enforce; hooks do).
3. Check for existing coverage in `~/.claude/hooks/` and `~/.claude/settings.json`. If covered, recommend USE_EXISTING or IMPROVE.
4. If new, emit verdict: `Bucket: HOOK (<event>) / Action: CREATE / Scaffold: staging/hooks/<name>.js / Template: forge/assets/templates/hook/<event>-template.js`. With no Node on this computer (`node --version` fails), say `Scaffold: a "type": "prompt"` hook entry, no script` instead (see `build-hook.md`).

## Pitfalls
- Routing 'inject context every prompt' as a rule — rules are probabilistic; UserPromptSubmit hook is deterministic.
- Treating PostToolUse and PreToolUse as interchangeable — they fire at different points; pick the one that matches the failure mode.
- Skipping the kill-switch env var design — every hook must ship with `CLAUDE_HOOK_<NAME>_DISABLED=1` short-circuit.
- **Including `Read` in a PostToolUse / UserPromptSubmit matcher without explicit justification.** Read fires dozens-to-hundreds of times per session in any non-trivial work; each `additionalContext` injection compounds per-turn. Always default-exclude `Read` from matchers; see `plan-hook.md` step 2 for the AskUserQuestion gate that must fire before Read can be included. **This is the CONTEXT-budget axis (tokens), not the latency axis** — do not read it as covering speed.
- **Assuming a "narrow matcher" is available.** Matchers are regexes over the **tool name only**; no path predicate exists. A path-scoped hook always matches its tool broadly and filters in-body. Route it anyway — just make the plan declare its cost rather than promise a narrowness it cannot deliver. See `plan-hook.md` step 2.
- 🔴 **Proposing a hot-path hook that does network I/O, a tree walk, or a `git` shell-out.** Matching hooks run in **parallel**, so cost is `max()` not `sum()`: one slow hook becomes the critical path for every call of that tool, while one *more* fast hook costs ~2–4 ms. If the check needs slow work, triage it to **`Stop`** (once per turn) rather than a per-tool-call event. Measured 2026-09-24.

## See also
- [[triage-rule]] — when not a hook, often a rule
- [[hooks-reference]] — event catalog
- [[bucket-decision-tree]] — the full 6-bucket logic
