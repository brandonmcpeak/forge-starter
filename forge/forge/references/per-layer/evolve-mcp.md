---
release: core
---
# Evolve for mcp components

## When this applies
Improve an MCP wrapper based on raw-dump drift or fallback failures.

## Inputs needed
- Wrapper SKILL.md path
- Recent wrapper outputs

## Step-by-step
1. Audit verdict-not-data discipline — has raw JSON crept into outputs?
2. Tighten `allowed-tools` if the wrapper picked up unused tools.
3. Test the fallback path — when was the last time the MCP server failed?
4. Refine the verdict synthesis section if outputs are getting noisy.

## Pitfalls
- Adding more MCP tools 'in case' — defeats the wrapper purpose.
- Skipping fallback testing — wrappers without tested fallbacks break on real outages.
- Letting raw-data drift accumulate — fix at first occurrence.

## See also
- [[review-mcp]]
- [[plan-mcp]]
