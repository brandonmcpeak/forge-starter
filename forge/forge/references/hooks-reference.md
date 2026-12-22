---
release: core
---
# Hooks System Reference

Hooks execute shell commands, LLM prompts, or agents in response to Claude Code events.
Use hooks to enforce quality gates, validate outputs, and automate workflows.

## All 15 Hook Events

| Event | Trigger | Matcher | Key Capability |
|-------|---------|---------|---------------|
| `PreToolUse` | Before tool executes | Tool name | approve/deny/modify input |
| `PostToolUse` | After tool succeeds | Tool name | inject feedback, suppress output |
| `PostToolUseFailure` | After tool fails | Tool name | handle failures |
| `Stop` | Before Claude stops | Stop reason | block until quality met |
| `SubagentStop` | Before subagent stops | Stop reason | validate subagent work |
| `SubagentStart` | Subagent launches | Agent type | inject context |
| `SessionStart` | Session begins | `*` | set up environment |
| `SessionEnd` | Session ends | `*` | cleanup |
| `UserPromptSubmit` | User submits prompt | `*` | modify/validate input |
| `PreCompact` | Before compaction | `*` | inject extra context |
| `Notification` | Notification sent | `*` | log/forward |
| `PermissionRequest` | Permission asked | Tool name | intercept prompts |
| `Setup` | Via `--init`/`--maintenance` | `*` | first-run setup |
| `TeammateIdle` | Agent team member idle | Agent type | assign work |
| `TaskCompleted` | Delegated task done | Agent type | react to results |

## Hook Types

### Command Hook (type: "command")
```json
{
  "type": "command",
  "command": "bash scripts/validate.sh",
  "timeout": 30
}
```
- Receives JSON via stdin with event data
- Exit 0 = success, Exit 2 = blocking error, other = warning
- stdout parsed as JSON, stderr shown on exit code 2

### Prompt Hook (type: "prompt")
```json
{
  "type": "prompt",
  "prompt": "This action is about to run: $ARGUMENTS. Block it if it deletes files. Otherwise allow it.",
  "timeout": 15
}
```
- LLM evaluates the prompt with event context, and Claude Code turns its answer into allow or block
- `$ARGUMENTS` is replaced by the event's JSON (checked in Claude Code 2.1.354; `$TOOL_INPUT` is not a placeholder)
- Needs no script and no Node: the default hook for a person without Node

### Agent Hook (type: "agent")
```json
{
  "type": "agent",
  "prompt": "Review the code changes and verify quality.",
  "timeout": 60
}
```
- Spawns a subagent with tool access
- Most powerful but most expensive

## Configuration Locations

1. `~/.claude/settings.json` -- user-level
2. `.claude/settings.json` -- project-level (team-shared)
3. `.claude/settings.local.json` -- project-level (personal)
4. Plugin `hooks/hooks.json`
5. Skill/agent YAML frontmatter `hooks` field

## Matcher Patterns

| Pattern | Example | Matches |
|---------|---------|---------|
| Exact | `Write` | Only Write tool |
| Pipe-separated | `Write\|Edit` | Write or Edit |
| Wildcard | `*` | Everything |
| Regex | `mcp__.*__delete.*` | MCP delete operations |

## Hook Output Formats

### Standard Output
```json
{
  "continue": true,
  "suppressOutput": false,
  "systemMessage": "Warning shown to the USER only. The model never sees it."
}
```

### Who sees what (pick the channel BEFORE you plan the hook)

| Channel | Who sees it | Renders as a clickable link? | Use it for |
|---|---|---|---|
| `systemMessage` | The user only | **No.** In the Mac app it is a collapsed "Claude Code notice", plain text when expanded (verified 2026-09-29) | A warning the user may ignore |
| `hookSpecificOutput.additionalContext` (events that support it, including Stop) | The model only | Not by itself. The model's own reply is what renders | Guidance the model should act on (`link-hint` works this way). On Stop it continues the turn as non-error feedback |
| Stop `decision: "block"` + `reason`, or exit 2 + stderr | The model (it must continue) | Same: only through the model's reply | A hard gate. The UI shows it as a hook error |

🔴 **Only the model's own message renders as clickable, formatted text.** A hook cannot put a link, a list, or a corrected sentence into the chat by itself. To get one on screen, route through the model with `additionalContext` (or a block) and keep the injection short.

🔴 **At Stop, read `last_assistant_message` from the payload, never the transcript.** The transcript lags one message at Stop (measured 2026-09-29 in the CLI and the Mac app), and the official hooks doc says the same. A hook that reads it judges the previous turn.

### PreToolUse Decision
```json
{
  "hookSpecificOutput": {
    "permissionDecision": "allow",
    "updatedInput": {"command": "modified command"},
    "additionalContext": "Extra context"
  }
}
```
Decisions: `allow`, `deny`, `ask`

### Stop/SubagentStop Decision
```json
{"decision": "approve"}
```
or
```json
{"decision": "block", "reason": "Tests not run"}
```

## Environment Variables in Hooks

| Variable | Available In |
|----------|-------------|
| `$CLAUDE_PROJECT_DIR` | All hooks |
| `$CLAUDE_PLUGIN_ROOT` | Plugin hooks |
| `$CLAUDE_ENV_FILE` | SessionStart only |
| `$ARGUMENTS` | Prompt hooks (the event's JSON) |

## Hooks in Skill/Agent Frontmatter

```yaml
hooks:
  PreToolUse:
    - matcher: "Write"
      hooks:
        - type: prompt
          prompt: "Validate write"
          once: true
  Stop:
    - matcher: "*"
      hooks:
        - type: command
          command: "bash scripts/check-quality.sh"
```

Special flags:
- `once: true` -- execute only once per activation
- `async: true` -- run in background
- Hooks for same event run in parallel
- Skill hooks scoped to skill lifecycle only

## Common Patterns for Skill Creators

### Quality Gate (block Stop until tests pass)
```yaml
hooks:
  Stop:
    - matcher: "*"
      hooks:
        - type: command
          command: "bash scripts/run-tests.sh"
```

### Validate Tool Input (pre-approve with modification)
```yaml
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: prompt
          prompt: "Is this command safe? $ARGUMENTS"
```

### Post-Write Linting
```yaml
hooks:
  PostToolUse:
    - matcher: "Write|Edit"
      hooks:
        - type: command
          command: "bash scripts/lint.sh"
```
