#!/usr/bin/env node
// release: core
// PreCompact hook template
// Fire before context compaction. Flush working-memory artifacts to disk so they survive compaction (new in Forge v1).
// Kill-switch: set CLAUDE_HOOK_<NAME>_DISABLED=1 to short-circuit to no-op.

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
    // <PRECOMPACT_LOGIC>
    // input shape varies by event; consult docs at:
    //   https://docs.claude.com/en/docs/claude-code/hooks
    // Common fields:
    //   input.tool_name      // (PreToolUse, PostToolUse, PostToolUseFailure)
    //   input.tool_input     // (PreToolUse, PostToolUse)
    //   input.tool_response  // (PostToolUse)
    //   input.prompt         // (UserPromptSubmit)
    //   input.cwd            // (most events)
    //   input.transcript_path// (Stop, PreCompact)
    emit({});
  } catch (err) {
    process.stderr.write(`[${HOOK_NAME}] error: ${err.message}\n`);
    emit({});
  }
});

function emit(obj) { process.stdout.write(JSON.stringify(obj)); }
