---
release: core
name: <service>-<purpose>
description: >
  <Wrapper purpose>. Wraps the <MCP server name> MCP server with verdict-not-data
  discipline. <Activation triggers>. <Verdict shape summary>.
allowed-tools:
  # MINIMAL list — only the MCP tools this wrapper actually uses.
  # If you find yourself needing >5, question the wrapper design.
  - mcp__<server>__<tool_1>
  - mcp__<server>__<tool_2>
---

# <Wrapper title>

## When to invoke

- "<trigger phrase 1>"
- "<trigger phrase 2>"

## Inputs needed

- <what the user must provide>

## Process

1. Validate inputs.
2. Call the MCP tools per the allowed-tools list.
3. **Synthesize the raw MCP output into a structured verdict**. NEVER expose raw JSON to the user.
4. Emit the verdict in the format below.

## Verdict format

The wrapper MUST emit a structured verdict, NOT raw API output. Required shape:

```markdown
## <Verdict header>

**Summary**: <one-sentence finding>

**Findings** (ranked by priority):
1. <finding 1 with reason>
2. <finding 2 with reason>

**Recommended actions**:
- <action 1>
- <action 2>
```

## Fallback behavior

When the MCP server is unavailable (timeout, auth failure, server down):

1. Detect the failure mode from the error.
2. Emit a degraded verdict explaining what could NOT be fetched.
3. Suggest the manual alternative (e.g., "check the dashboard directly at <URL>").
4. Do NOT throw — return a structured "wrapper degraded" verdict instead.

## MCP server installation

This wrapper depends on the `<server>` MCP server being registered in `~/.claude.json`. The wrapper does NOT install the server; the user is responsible. Required entry:

```json
{
  "mcpServers": {
    "<server>": {
      "command": "<command>",
      "args": ["<args>"],
      "env": {}
    }
  }
}
```

## Examples

### Example 1: <typical invocation>

User: "<prompt>"
Wrapper output:
```markdown
<verdict per the format above>
```

## See also

- <related wrappers, references>
