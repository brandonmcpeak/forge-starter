---
release: core
---
# Publish for agent components

## When this applies
Deploy a sub-agent definition to ~/.claude/agents/ or <plugin>/agents/.

## Inputs needed
- Staged agent at `staging/agents/<name>.md`
- Decision: user-level (~/.claude/agents/) or plugin-bundled (<plugin>/agents/)

## Step-by-step
1. User-level: where `~/.claude/hooks/governance-protector.js` exists, verify the governance-pause marker; otherwise show the person the agent file and write it on their yes. Plugin: PR review.
2. Copy `staging/agents/<name>.md` → target location.
3. Restart Claude Code session if user-level.
4. Test with the expected dispatch prompt; verify tool restriction + output discipline.

## Pitfalls
- User-level agents that should have been plugin-bundled — friction for portability.
- No dispatch test — agent might never fire without the right description match.
- Forgetting the embedded discipline reminders in the published version.

## See also
- [[plan-agent]]
- [[build-agent]]
- [[review-agent]]
