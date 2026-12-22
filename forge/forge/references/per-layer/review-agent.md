---
release: core
---
# Review for agent components

## When this applies
Audit an existing sub-agent for scope, tool restriction, and embedded discipline.

## Inputs needed
- Agent .md path
- Recent dispatch logs (if available)

## Step-by-step
1. Check single responsibility: one sentence, focused scope.
2. Check `allowed-tools` minimality: only what's actually needed.
3. Check embedded output-discipline reminders (file-references, frontmatter; also wikilink and release-tag where the setup uses them) — required, because sub-agents bypass parent hooks.
4. Check model + effort recommendation matches the work tier.
5. Check auto-vs-explicit invocation pattern is clear in description.
6. Run the description claim check (`forge-review` Step 3.5): `claim-auditor` reads the description as the claim and the system prompt as the source. Zero claims listed is a failed check, not a pass.

## Pitfalls
- `allowed-tools` set to all available tools — defeats focused-context advantage.
- No embedded discipline reminders — subagent output drifts.
- System prompt that re-explains the entire codebase — reference, don't repeat.
- Wrong model: Opus for trivial; Haiku for hard problems.

## See also
- [[plan-agent]]
- [[evolve-agent]]
- [[pro-agent]]
