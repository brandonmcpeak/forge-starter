#!/usr/bin/env node
// release: core
// Stop hook template
// Block or allow turn completion. Used for evidence gates and post-hoc validation.
//
// Kill-switch: set CLAUDE_HOOK_<NAME>_DISABLED=1 to short-circuit to no-op.
//
// 🔴 THIS ENV VAR IS A DURABLE SWITCH ONLY — IT CANNOT BE SET IN-TURN, AND A BLOCKING STOP HOOK
// MUST NEVER TELL THE AGENT OTHERWISE. A Stop hook is spawned as its own process by the harness,
// not as a child of the Bash tool's shell, and Bash shell state does not survive between calls.
// So an in-session `export CLAUDE_HOOK_<NAME>_DISABLED=1` reaches nothing. Valid ways to set it:
// a shell profile before `claude` launches, or the `env` block of settings.json — both pre-launch.
//
// If your gate BLOCKS and needs a per-session, in-turn override, the env var is the wrong
// mechanism. Use a session-keyed file latch the agent can write with the Write tool, and print
// the exact path (session id interpolated) in the block message — the agent has no other way to
// learn its own session id.

const fs = require('fs');
const path = require('path');
const os = require('os');

const HOOK_NAME = '<NAME>';

if (process.env[`CLAUDE_HOOK_${HOOK_NAME.toUpperCase().replace(/-/g, '_')}_DISABLED`] === '1') {
  emit({});
  process.exit(0);
}

let buf = '';
process.stdin.on('data', c => (buf += c));
process.stdin.on('end', () => {
  try {
    const input = JSON.parse(buf);
    // <STOP_LOGIC>
    // input shape varies by event; consult docs at:
    //   https://docs.claude.com/en/docs/claude-code/hooks
    // Common fields:
    //   input.tool_name      // (PreToolUse, PostToolUse, PostToolUseFailure)
    //   input.tool_input     // (PreToolUse, PostToolUse)
    //   input.tool_response  // (PostToolUse)
    //   input.prompt         // (UserPromptSubmit)
    //   input.cwd            // (most events)
    //   input.transcript_path// (Stop, PreCompact) — LAGS one message at Stop; do not read the last message from it
    //   input.last_assistant_message // (Stop) — the exact finished message; use this instead
    //   input.stop_hook_active // (Stop) — true when a Stop hook already continued this turn; check it before blocking or continuing again
    emit({});
  } catch (err) {
    process.stderr.write(`[${HOOK_NAME}] error: ${err.message}\n`);
    emit({});
  }
});

function emit(obj) { process.stdout.write(JSON.stringify(obj)); }
