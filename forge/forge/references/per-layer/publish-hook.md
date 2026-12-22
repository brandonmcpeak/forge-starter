---
release: core
---
# Publish for hook components

## When this applies
Deploy a hook from staging to ~/.claude/hooks/, via the governance-pause workflow where one exists.

## Inputs needed
- Staged hook at `staging/hooks/<name>.js`
- Only where `~/.claude/hooks/governance-protector.js` exists: an active governance-pause marker at `~/.claude/.governance-paused` (touched <30 min ago)
- Settings.json entry for the hook

## Step-by-step

**No `~/.claude/hooks/governance-protector.js` (most setups):**
1. Show the person the change: the hook script (or the prompt hook, when there is no Node) and the exact lines that go into `~/.claude/settings.json`. Ask for a yes.
2. On the yes, copy `~/.claude/settings.json` to `settings.json.bak` beside it, then add the hook entry and keep everything else in the file. Copy a script hook to `~/.claude/hooks/<name>.js`.
3. Check that `settings.json` is still valid JSON. Try the hook once with a harmless case.
4. Tell the person to start a new chat, and how to turn the hook off (remove that entry, or put the copy back).

**Where `governance-protector.js` exists:**
1. Verify the governance-pause marker exists and is fresh. If not, surface an Operator action: `touch ~/.claude/.governance-paused` from a terminal outside Claude Code.
2. Run `bash forge/scripts/deploy_hook.sh <name>`.
3. Script copies staging hook → ~/.claude/hooks/<name>.js.
4. Script registers the hook in ~/.claude/settings.json with the right matcher.
5. Script runs a smoke test: synthetic stdin → script → verify stdout JSON.
6. Restart Claude Code session to load the new hook.

## Pitfalls
- Skipping the governance-pause marker where it is required — governance-protector blocks edits to ~/.claude/.
- Forgetting to restart the session — running session won't pick up the new hook.
- Registering the matcher too broadly — slows every tool call.
- Editing settings.json without backup — diff is hard to recover from.

## See also
- [[plan-hook]]
- [[build-hook]]
- [[review-hook]]
