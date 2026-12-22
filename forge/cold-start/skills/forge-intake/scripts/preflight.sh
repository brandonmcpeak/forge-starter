#!/usr/bin/env bash
# release: core
# preflight.sh - Forge Intake Phase 0 tool-detection probe.
#
# Detects the tools the wizard's later phases depend on, BEFORE those phases gate on them.
# Prints one line per check. The wizard reads this output and writes it to .forge-intake/state.md.
#
# Note: the visual decision surface (show_widget / AskUserQuestion) availability is a property of the host
# (Claude Code vs another MCP host), not something a shell can probe directly - those lines are
# emitted as UNKNOWN here and the wizard resolves them by attempting the tool. This script covers
# the deterministic, shell-checkable preconditions.
#
# Usage: bash preflight.sh

set -uo pipefail

CLAUDE_DIR="${CLAUDE_HOME:-$HOME/.claude}"

# git - optional. On a Mac without developer tools /usr/bin/git is a stand-in that opens an install
# window, so it counts only when the tools behind it are there. It is never run just to look.
HAS_GIT=no
GIT_PATH="$(command -v git 2>/dev/null || true)"
if [ -n "$GIT_PATH" ]; then
  if [ "$(uname)" != "Darwin" ] || [ "$GIT_PATH" != "/usr/bin/git" ] || xcode-select -p >/dev/null 2>&1; then HAS_GIT=yes; fi
fi
echo "git: $HAS_GIT (optional)"

# ~/.claude presence
if [ -d "$CLAUDE_DIR" ]; then
  echo "claude-home: present ($CLAUDE_DIR)"
else
  echo "claude-home: absent (a new person: use Day one in SKILL.md, not this path)"
fi

# is ~/.claude already a git repo?
if [ "$HAS_GIT" = yes ] && [ -d "$CLAUDE_DIR" ] && git -C "$CLAUDE_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  DIRTY="$(git -C "$CLAUDE_DIR" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
  if [ "$DIRTY" = "0" ]; then
    echo "safety: git (clean tree)"
  else
    echo "safety: git ($DIRTY uncommitted change(s) - Phase 1 recommends committing first)"
  fi
else
  echo "safety: copy (Phase 1 copies each file before it is changed)"
fi

# Host-resolved capabilities (the wizard confirms these by attempting the tool)
echo "visual-mcp: UNKNOWN (wizard resolves by attempting show_widget; degrade to HTML panel if absent)"
echo "askuserquestion: UNKNOWN (wizard resolves by attempting the tool; degrade to prose ask if absent)"
