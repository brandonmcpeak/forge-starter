---
release: core
---
# Plan for mcp components

## When this applies
After triage routes to MCP WRAPPER, plan the wrapper skill: which MCP tools, verdict shape, fallback.

## Inputs needed
- The MCP server (e.g., Sanity, Stripe, Context7)
- Which MCP tools the wrapper will load (subset of the server's catalog)
- Verdict-not-data synthesis target (what's the human-readable summary)
- Fallback behavior when MCP unavailable
- Whether the MCP server needs adding to `~/.claude.json`

## Step-by-step
1. List the MCP tools needed. Less is more — `allowed-tools` is the wrapper's contract.
2. Define the verdict shape: structured summary, not raw JSON dump.
3. Design the fallback: if the server is down or slow, the wrapper should degrade with a meaningful message.
4. Write the activation description — what user intent triggers the wrapper.

## Pitfalls
- Wrapping the server but exposing all its tools — defeats the wrapper purpose.
- Dumping raw MCP output to the user — violates verdict-not-data discipline (per skill standards).
- No fallback — wrappers break ungracefully without one.
- Skipping installation of the MCP server itself in `~/.claude.json` — wrapper alone is useless.

## See also
- [[build-mcp]]
- [[publish-mcp]]
