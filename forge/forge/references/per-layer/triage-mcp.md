---
release: core
---
# Triage for mcp components

## When this applies
User wants to integrate an external service or API through Claude Code's MCP protocol — e.g., 'use Notion / Stripe / Figma as a tool'. Always wrap the raw MCP server in a verdict-not-data skill.

## Inputs needed
- The external service / MCP server name
- Which MCP tools the wrapper will load (minimal allowed-tools list)
- The verdict shape — what's the user-facing summary, not raw API output
- Whether the MCP server is already in `~/.claude.json`

## Step-by-step
1. Confirm the MCP server exists for the target service.
2. Design the verdict-not-data layer: never expose raw JSON; always synthesize.
3. Pick a minimal `allowed-tools` list — only the MCP tools actually used.
4. Emit verdict: `Bucket: MCP WRAPPER (skill) / Action: CREATE / Scaffold: staging/mcp-wrappers/<service>.md / Template: forge/assets/templates/mcp/mcp-wrapper-skill-template.md`.

## Pitfalls
- Dumping raw MCP output to the user — violates verdict-not-data discipline.
- Listing all of the server's tools in `allowed-tools` — defeats the wrapper purpose.
- Skipping the fallback when the MCP server is unavailable — wrappers must degrade gracefully.

## See also
- [[triage-skill]] — wrappers are skills
- [[bucket-decision-tree]]
