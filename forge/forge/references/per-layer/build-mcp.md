---
release: core
---
# Build for mcp components

## When this applies
After plan-mcp completes, scaffold the wrapper skill.

## Inputs needed
- Plan output: MCP server, tools subset, verdict shape, fallback

## Step-by-step
1. Copy `forge/assets/templates/mcp/mcp-wrapper-skill-template.md` to `staging/mcp-wrappers/<service>.md`.
2. Fill in `allowed-tools` with the minimal MCP tool list.
3. Write the verdict synthesis section — what raw MCP output becomes user-facing.
4. Write the fallback section — what happens when the MCP server is unavailable.
5. Spawn `forge-mcp-writer` sub-agent with the per-layer reference.
6. Validator pass: `forge-review --layer mcp <path>`.

## Pitfalls
- Wrapping with `allowed-tools: ["*"]` — defeats the wrapper purpose.
- Dumping raw API output via the wrapper — violates verdict-not-data discipline.
- No fallback when the MCP server is unavailable — wrapper breaks ungracefully.
- Forgetting to register the underlying MCP server in `~/.claude.json`.

## See also
- [[plan-mcp]]
- [[review-mcp]]
- [[publish-mcp]]
