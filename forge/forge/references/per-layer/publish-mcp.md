---
release: core
---
# Publish for mcp components

## When this applies
Publish an MCP wrapper skill + register its underlying MCP server in `~/.claude.json`.

## Inputs needed
- Wrapper skill SKILL.md
- The MCP server entry for `~/.claude.json` (command, args, env)

## Step-by-step
1. Add the MCP server. In the desktop app, use Connectors in the message box's + menu: nothing to edit by hand. Otherwise
   show the person the entry and say in plain words what it runs on their computer and what it can reach. On their yes, add it to `~/.claude.json` (every project) or a project's `.mcp.json` (that project only). Verify the server starts cleanly.
2. Publish the wrapper skill as in publish-skill.
3. Test the wrapper in a fresh session: invoke the trigger, confirm verdict output (not raw data).
4. Test the fallback path: stop the MCP server, invoke wrapper, confirm graceful degradation.

## Pitfalls
- Registering the wrapper skill but not the MCP server — wrapper has no tools to call.
- Wrapper depends on an MCP server requiring credentials — secure them in `~/.claude/secrets/` and never echo.
- Skipping fallback test — outage breaks the wrapper completely.

## See also
- [[plan-mcp]]
- [[build-mcp]]
- [[review-mcp]]
