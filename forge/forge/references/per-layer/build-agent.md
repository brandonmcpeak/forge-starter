---
release: core
---
# Build for agent components

## When this applies
After plan-agent completes, scaffold the sub-agent definition.

## Inputs needed
- Plan output: name, responsibility, tool list, model+effort, embedded discipline reminders

## Step-by-step
1. Copy `forge/assets/templates/agent/subagent-definition-template.md` to `staging/agents/<name>.md`.
2. Fill in frontmatter (name, description, allowed-tools, optional model).
3. Write the system prompt body. Embed output-discipline reminders inline.
4. Add examples block showing typical invocations + expected outputs.
5. Spawn `forge-agent-writer` sub-agent with the per-layer reference.
6. Validator pass: `forge-review --layer agent <path>`.

## Pitfalls
- No tool restriction — `*` defeats the point.
- No embedded discipline reminders — subagent output drifts without them.
- Long system prompts that re-explain the codebase — agents should be focused; reference, don't repeat.
- Model + effort missing — leave as defaults if uncertain, but document the choice.

## See also
- [[plan-agent]]
- [[review-agent]]
- [[pro-agent]]
