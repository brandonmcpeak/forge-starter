---
release: core
---
# Triage for agent components

## When this applies
User wants a specialist with restricted tools that can be spawned in parallel or for context isolation — e.g., 'reviewer that only reads', 'panel of 3 critics'.

## Inputs needed
- The agent's single responsibility
- The minimum tool set needed (Read, Grep, Glob, Bash, Edit, Write — never include more than needed)
- Whether the agent runs in background (long-running) or foreground (synchronous)
- Model + effort recommendation (see the `handoff` skill's `handoff-convention.md`, shipped in `cold-start/skills/handoff/`; default is a mid-tier model at high effort for execution, the strongest available for design work)

## Step-by-step
1. Confirm context isolation is desired — if the main thread can do it, a skill is enough.
2. Confirm the tool restriction is meaningful — broad-tool agents defeat the point.
3. Check existing agents at `~/.claude/agents/` and `<plugin>/agents/`.
4. Emit verdict: `Bucket: AGENT (sub-agent) / Action: CREATE / Scaffold: staging/agents/<name>.md`.

## Pitfalls
- Granting all tools 'just in case' — defeats the focused-context advantage.
- Forgetting to embed output-discipline reminders inline — subagents bypass parent hooks.
- Routing parallelizable independent tasks as a single chain — use parallel agent dispatch instead.

## See also
- [[triage-skill]] — when no isolation is needed
- [[bucket-decision-tree]]
- [[pro-agent]] — sub-agent design reference
