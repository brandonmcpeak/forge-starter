---
release: core
---
# Build for hook components

## When this applies
After plan-hook completes, scaffold the hook script in staging.

## Inputs needed
- The plan output (event, matcher, decision shape, kill-switch name)
- Template at `forge/assets/templates/hook/<event>-template.js`

## No Node on this computer?

If `node --version` fails, do not write a script and do not ask the person to install Node. Claude Code can run a hook with
no script at all: a prompt hook. Add an entry like this to the `hooks` part of `~/.claude/settings.json` (keep everything that
is already there), after showing it to the person and getting their yes:

```json
"PreToolUse": [
  {
    "matcher": "Bash|PowerShell",
    "hooks": [
      {
        "type": "prompt",
        "prompt": "This command is about to run: $ARGUMENTS. Block it if it deletes files. Otherwise allow it.",
        "timeout": 15
      }
    ]
  }
]
```

A prompt hook is a small model's judgment, so test it with two cases that must be blocked and two that must pass. Format:
`forge/references/hooks-reference.md` "Prompt Hook". The steps below are for a script hook, where Node exists.

## Step-by-step
1. Copy the template to `staging/hooks/<name>.js`.
2. Fill in HOOK_NAME, matcher logic, decision body, kill-switch env var.
3. Where `~/.claude/hooks/governance-protector.js` exists, embed the governance-pause-marker check if the hook writes to ~/.claude/.
4. Spawn `forge-hook-writer` sub-agent with the layer reference and template.
5. Validator pass: run `forge-review --layer hook <path>` after writer output.

## Pitfalls
- Skipping the kill-switch boilerplate — every hook needs one.
- Writing JSON to stdout that the host can't parse — always JSON-serialize via `JSON.stringify`.
- Throwing instead of emitting `{}` on error — kills the hook chain.
- Using `systemMessage` to show a link or an instruction. It is user-only, collapsed, and plain text in the Mac app. Route through the model instead (`additionalContext`). See "Who sees what" in `hooks-reference.md`.
- Reading the last assistant message from the transcript at Stop. It lags one message. Use `input.last_assistant_message`.
- Hardcoding paths — use `path.join` with `os.homedir()` and `process.env`.
- **PostToolUse on `Read` is HIGH-CAUTION.** Read fires many times per session
  (file exploration is dense in any non-trivial work). Every PostToolUse
  invocation that emits `additionalContext` injects into the running context,
  compounding per-turn and accelerating autocompact pressure. Only include
  `Read` in a hook matcher when the per-read injection is genuinely necessary
  AND the injection is tightly scoped (a few lines max). When in doubt, scope
  to `Write|Edit|MultiEdit` only — those are write-class events, much rarer.
  Why: a research-heavy session reads hundreds of files. Five added lines per
  read are enough to fill the context.
  ℹ️ **This bullet is the CONTEXT-budget axis only.** It says nothing about speed.
- 🔴 **Keep the hook body under ~50 ms — that is the latency axis.** The spawn
  (~36 ms bare `node`) is already ~100% of a typical hook's cost, and matching
  hooks run in **parallel**, so the fleet costs `max()` not `sum()`. Adding one
  more hook to a 30-hook matcher costs ~2–4 ms; letting one hook do network I/O,
  an unbounded tree walk, or a `git` shell-out makes it the critical path for
  every call of that tool. Time it before deploying:
  `time (echo '<payload>' | node ~/.claude/hooks/<name>.js)`.

## See also
- [[plan-hook]]
- [[review-hook]]
- [[publish-hook]]
