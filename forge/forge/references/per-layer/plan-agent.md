---
release: core
---
# Plan for agent components

## When this applies
After triage routes to AGENT, plan the agent definition: scope, tools, system prompt, embedded discipline.

## Inputs needed
- Agent name
- Single responsibility (one sentence)
- Tool restriction list (minimum needed)
- Model + effort recommendation
- Auto-vs-explicit invocation pattern
- Output discipline reminders to embed inline (file-references, frontmatter; also wikilink and release-tag where the setup uses them)

## Step-by-step
1. Write the single-responsibility statement. Sub-agents are specialists, not generalists.
2. Pick the minimum tool set. Default: Read + Grep + Glob + (maybe) Bash. Add Edit/Write only if writing is the role.
3. Decide auto-vs-explicit — does the agent fire on description match, or only via explicit prompt?
4. Draft the system prompt body. Embed output-discipline reminders inline because subagents bypass parent hooks.
5. Pick the model + effort per the `handoff` skill's `handoff-convention.md` table (ships in `cold-start/skills/handoff/`). Default without it: a mid-tier model at high effort for execution work, the strongest available model for design and judgment work.

## Pitfalls
- Granting `*` tools — defeats focused-context advantage; pick the minimum.
- Forgetting embedded output-discipline reminders — subagent output drifts without them.
- Designing a 'do-everything' agent — that's a SKILL, not an agent.
- Picking the wrong model — Opus for trivial sub-agents is a waste; Haiku is often right.

## See also
- [[build-agent]]
- [[pro-agent]]
