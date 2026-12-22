---
release: core
---
# Review for mcp components

## When this applies
Audit an MCP wrapper skill for verdict-not-data discipline, minimality, and fallback.

## Inputs needed
- Wrapper skill SKILL.md path
- MCP server status in `~/.claude.json`

## Step-by-step
1. Check `allowed-tools` is minimal — only the MCP tools used.
2. Check verdict synthesis section — wrapper returns structured summary, not raw JSON.
3. Check fallback when MCP server is unavailable.
4. Check description scope — wrapper triggers on the right intent, not on every API mention.
5. Check the underlying MCP server is registered in `~/.claude.json`.

## Pitfalls
- Raw JSON output to user — violates verdict-not-data discipline.
- Listing all server tools in `allowed-tools` — wrapper purpose lost.
- No fallback — MCP server outages break the wrapper completely.
- Description so broad it fires on every API/data mention.

## See also
- [[plan-mcp]]
- [[evolve-mcp]]
