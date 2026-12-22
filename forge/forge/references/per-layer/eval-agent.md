---
release: core
---
# Eval for agent components

## When this applies
Run dispatch-replay against a sub-agent to verify tool-call restriction, output shape, and scoped behavior.

## Inputs needed
- The agent .md path
- The eval set: `{dispatch_prompt: <str>, expected_tool_calls: [<str>], expected_output_shape: <str>}`

## Step-by-step
1. Build the eval set covering: typical dispatches, tool-restriction-violating prompts, edge cases.
2. Dispatch each eval to the agent.
3. Assert tool calls stay within `allowed-tools`.
4. Assert output shape matches expected.
5. Aggregate pass/fail.

## Pitfalls
- No coverage of tool-restriction-violating prompts — that's the agent's main guarantee.
- Eval prompts that depend on conversation state — agents are stateless per dispatch.
- Skipping the output-discipline check (file-references, wikilink) — those drift first.

## See also
- [[plan-agent]]
- [[review-agent]]
- [[benchmark-agent]]
