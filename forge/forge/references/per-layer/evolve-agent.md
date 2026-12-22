---
release: core
---
# Evolve for agent components

## When this applies
Improve a sub-agent based on dispatch logs, tool-list creep, or model-effort mismatch.

## Inputs needed
- Agent .md path
- Dispatch logs / outputs

## Step-by-step
1. Audit tool-list creep — has the agent grown a tool it doesn't actually use?
2. Audit system-prompt drift — repeated user clarifications signal prompt gaps.
3. Re-evaluate model + effort: was the choice right? Too heavy / too light?
4. Tighten embedded output-discipline reminders if drift appears.
5. Re-test with the dispatch patterns the agent is expected to handle.

## Pitfalls
- Granting one more tool 'just for this case' — every tool weakens focus.
- Removing embedded discipline reminders — subagent output starts drifting silently.
- Switching to Opus when Sonnet was working — usually unnecessary; try effort first.

## See also
- [[review-agent]]
- [[plan-agent]]
