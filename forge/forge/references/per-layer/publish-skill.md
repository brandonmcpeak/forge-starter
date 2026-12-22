---
release: core
---
# Publish for skill components

## When this applies
Put a skill where Claude Code finds it, and verify activation. To send a skill to someone, use `forge-publish` "Start here".

## Inputs needed
- Skill in `staging/skills/<name>/`, `skills/<name>/` or external repo
- For a skill inside a plugin only: the plugin manifest at `.claude-plugin/plugin.json`

## Step-by-step

**For the person's own use (the usual case):**
1. Copy the folder to `~/.claude/skills/<name>/`, so that `~/.claude/skills/<name>/SKILL.md` exists. If a skill with that name is already there, show the difference and ask first.
2. Tell them to start a new chat and type `/<name>`, or say one of its trigger phrases. Confirm it fires.

**For a skill that ships inside a plugin:**
1. Add the skill entry to `plugin.json` (name, path, version).
2. Run `bash install.sh` to refresh plugin registration.
3. Restart Claude Code session.
4. Verify activation: run a trigger prompt in a fresh session; confirm the skill fires.
5. Optional: produce a Claude.ai variant via `forge-convert --target claude-ai`.

## Pitfalls
- Forgetting to restart the session — registration cached.
- Trigger prompts that fire 5+ skills — re-tune description for specificity before publishing.
- Publishing without a `review` pass — skills <80/100 cause friction.

## See also
- [[plan-skill]]
- [[build-skill]]
- [[review-skill]]
