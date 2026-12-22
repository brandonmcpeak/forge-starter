#!/usr/bin/env bash
# release: core
# deploy_hook.sh — promote a staging hook to ~/.claude/hooks/ via governance-pause workflow
#
# Steps:
#   1. Verify the governance-pause marker at ~/.claude/.governance-paused is fresh (<30 min).
#   2. If absent or stale: surface an Operator action and exit.
#   3. Copy staging/hooks/<name>.js → ~/.claude/hooks/<name>.js.
#   4. Update ~/.claude/settings.json to register the hook with the given event + matcher.
#   5. Run a smoke test: synthetic stdin → script → JSON stdout, OR empty stdout (the
#      established no-op pass-through convention — see git-clean-guard.js, commit-test-gate.js).
#   6. Report result. Remind user to restart Claude Code session.
#
# Only for a setup with ~/.claude/hooks/governance-protector.js. Without it, follow "No governance-protector"
# in forge/references/per-layer/publish-hook.md: show the person the change and write it on their yes.
#
# Usage:
#   bash forge/scripts/deploy_hook.sh <name> --event <event> --matcher <regex> \
#     [--timeout <seconds>] [--replaces <substring>] [--pretend]
#
# --pretend:   walk all steps but do not copy/edit; only report what would happen.
# --timeout:   hook timeout in seconds registered in settings.json (default: 10).
# --replaces:  registration is APPEND-ONLY by default — deploying a hook meant to replace an
#              existing one (e.g. an inline `node -e "..."` one-liner doing equivalent work
#              under a different identity) otherwise leaves both active side by side. Pass a
#              substring matching the existing entry's "command" to remove it before appending
#              the new one. This script cannot infer supersession from content alone, so silent
#              replacement is never the default — only the deployer knows.
#
# Examples:
#   bash deploy_hook.sh link-validator --event Stop --matcher "*"
#   bash deploy_hook.sh route-handler-gate --event PreToolUse --matcher "Edit|Write" --pretend
#   bash deploy_hook.sh commit-test-gate --event PreToolUse --matcher "Bash" --timeout 130 \
#     --replaces "commit-test-gate"

set -euo pipefail

usage() {
  cat >&2 <<EOF
Usage: $0 <name> --event <event> --matcher <regex> [--timeout <seconds>] [--replaces <substring>] [--pretend]

Required:
  <name>            hook name (matches staging/hooks/<name>.js)
  --event           hook event (PreToolUse | PostToolUse | SessionStart | UserPromptSubmit | Stop | PreCompact | PostToolUseFailure)
  --matcher         tool/event matcher (e.g., "Edit|Write" for tool matchers; "*" for all)

Optional:
  --timeout         hook timeout in seconds, registered in settings.json (default: 10)
  --replaces        substring matched against an existing hook's "command" in the same matcher
                     block; that entry is removed before the new one is appended. Use this when
                     the new hook SUPERSEDES an existing one. Without it, registration is
                     append-only and both old and new stay active.
  --pretend         no-op mode: walk all steps but don't write to ~/.claude/
EOF
  exit 1
}

NAME=""
EVENT=""
MATCHER=""
TIMEOUT=10
REPLACES=""
PRETEND=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --event) EVENT="$2"; shift 2 ;;
    --matcher) MATCHER="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --replaces) REPLACES="$2"; shift 2 ;;
    --pretend) PRETEND=1; shift ;;
    -h|--help) usage ;;
    *)
      if [ -z "$NAME" ]; then
        NAME="$1"
      else
        echo "Unknown arg: $1" >&2
        usage
      fi
      shift
      ;;
  esac
done

[ -z "$NAME" ] && usage
[ -z "$EVENT" ] && usage
[ -z "$MATCHER" ] && usage

_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STAGING="$_REPO/staging/hooks/${NAME}.js"
TARGET="${HOME}/.claude/hooks/${NAME}.js"
SETTINGS="${HOME}/.claude/settings.json"
MARKER="${HOME}/.claude/.governance-paused"
MARKER_TTL_SEC=1800   # 30 minutes

echo "deploy_hook.sh — $NAME ($EVENT, matcher=$MATCHER)"
echo "  pretend mode: $([ "$PRETEND" -eq 1 ] && echo "YES" || echo "no")"
echo ""

# ─── Step 1: verify staging hook exists ───
if [ ! -f "$STAGING" ]; then
  echo "FAILED: staging hook not found at $STAGING" >&2
  exit 1
fi
echo "✓ staging hook found: $STAGING"

# ─── Step 2: verify governance-pause marker (skip in pretend mode) ───
if [ "$PRETEND" -eq 0 ]; then
  if [ ! -f "$MARKER" ]; then
    cat >&2 <<EOF
FAILED: governance-pause marker not found at $MARKER

Operator action required (run from a terminal OUTSIDE Claude Code):
  touch ~/.claude/.governance-paused

Then re-run this script. The marker auto-expires after 30 minutes.
EOF
    exit 2
  fi
  # Check freshness
  if command -v stat >/dev/null 2>&1; then
    MARKER_AGE=$(($(date +%s) - $(stat -f %m "$MARKER" 2>/dev/null || stat -c %Y "$MARKER" 2>/dev/null)))
    if [ "$MARKER_AGE" -gt "$MARKER_TTL_SEC" ]; then
      cat >&2 <<EOF
FAILED: governance-pause marker is STALE ($MARKER_AGE sec old; TTL is $MARKER_TTL_SEC sec)

Operator action required (run from a terminal OUTSIDE Claude Code):
  touch ~/.claude/.governance-paused

Then re-run this script.
EOF
      exit 2
    fi
    echo "✓ governance-pause marker fresh ($MARKER_AGE sec old)"
  else
    echo "⚠ stat command unavailable; cannot verify marker freshness — proceeding"
  fi
else
  echo "✓ governance-pause check skipped (pretend mode)"
fi

# ─── Step 3: smoke test (synthetic stdin → script → verify JSON stdout) ───
SMOKE_STDIN='{"tool_name":"SmokeTest","tool_input":{},"cwd":"/tmp"}'
echo ""
echo "Smoke test: synthetic stdin → node $STAGING"
SMOKE_STDOUT=$(echo "$SMOKE_STDIN" | node "$STAGING" 2>&1) || {
  echo "FAILED: smoke test errored" >&2
  echo "stdout/stderr: $SMOKE_STDOUT" >&2
  exit 3
}
# Verify stdout is valid JSON, OR empty (the established no-op pass-through convention for a
# hook receiving input outside its scope — see git-clean-guard.js, commit-test-gate.js).
if [ -z "$(echo "$SMOKE_STDOUT" | tr -d '[:space:]')" ]; then
  echo "✓ smoke test passed (empty stdout — no-op pass-through convention)"
elif ! echo "$SMOKE_STDOUT" | python3 -c "import sys, json; json.loads(sys.stdin.read())" 2>/dev/null; then
  echo "FAILED: smoke test stdout is not valid JSON" >&2
  echo "stdout: $SMOKE_STDOUT" >&2
  exit 4
else
  echo "✓ smoke test passed"
fi

# ─── Step 4: copy hook (skip in pretend mode) ───
echo ""
if [ "$PRETEND" -eq 1 ]; then
  echo "[pretend] would copy: $STAGING → $TARGET"
else
  cp "$STAGING" "$TARGET"
  chmod +x "$TARGET" 2>/dev/null || true
  echo "✓ copied: $STAGING → $TARGET"
fi

# ─── Step 5: register in settings.json ───
echo ""
if [ "$PRETEND" -eq 1 ]; then
  echo "[pretend] would register $NAME ($EVENT, matcher=$MATCHER) in $SETTINGS"
else
  if [ ! -f "$SETTINGS" ]; then
    echo "FAILED: $SETTINGS does not exist" >&2
    exit 5
  fi
  # Use Python for JSON manipulation; preserve existing structure.
  python3 - "$SETTINGS" "$EVENT" "$MATCHER" "$NAME" "$TARGET" "$TIMEOUT" "$REPLACES" <<'PYEOF'
import json
import sys

settings_path, event, matcher, name, target, timeout, replaces = sys.argv[1:8]

with open(settings_path) as fh:
    s = json.load(fh)

hooks = s.setdefault("hooks", {})
event_hooks = hooks.setdefault(event, [])

# 🔴 An event can hold SEVERAL blocks with the same matcher (settings.json can carry many separate
# "*" blocks under Stop). --replaces and the already-registered check must search ALL of them.
# v1 searched only the first, so a hook living in a later block was registered a second time
# and fired twice per event.
same_matcher = [b for b in event_hooks if b.get("matcher") == matcher]
if not same_matcher:
    same_matcher = [{"matcher": matcher, "hooks": []}]
    event_hooks.append(same_matcher[0])

# --replaces: remove any existing entry in a same-matcher block whose "command" contains the
# given substring — the hook being SUPERSEDED (e.g. an inline `node -e "..."` one-liner doing
# equivalent work under a different identity). Content-based supersession can't be inferred by
# this script, so this is opt-in only; with no --replaces, registration stays append-only.
# The new entry goes back where the first removed one was, so a replace keeps its position.
home_block, home_index = None, None
if replaces:
    for block in same_matcher:
        hl = block.setdefault("hooks", [])
        kept = []
        for i, h in enumerate(hl):
            if replaces in h.get("command", ""):
                print(f"✓ removed superseded hook (matched --replaces {replaces!r}): {h.get('command', '<unknown>')}")
                if home_block is None:
                    home_block, home_index = block, len(kept)
            else:
                kept.append(h)
        hl[:] = kept
    # A block emptied by the removal stays only if it becomes the new entry's home.
    event_hooks[:] = [b for b in event_hooks if b.get("hooks") or b is home_block]

matcher_block = home_block if home_block is not None else same_matcher[0]
if matcher_block not in event_hooks:
    event_hooks.append(matcher_block)
hook_list = matcher_block.setdefault("hooks", [])

# Avoid duplicate registration of this same hook by its own identity, in ANY same-matcher block.
already = any(h.get("command", "").endswith(f"/{name}.js")
              for b in event_hooks if b.get("matcher") == matcher for h in b.get("hooks", []))
if already:
    print(f"⚠ hook already registered in {settings_path} (not duplicating)")
else:
    import os
    home = os.path.expanduser("~")
    display_path = f"~{target[len(home):]}" if target.startswith(home) else target
    entry = {
        "type": "command",
        "command": f"node {display_path}",
        "timeout": int(timeout),
    }
    if home_index is not None:
        hook_list.insert(home_index, entry)
    else:
        hook_list.append(entry)
    print(f"✓ registered {name} ({event}, matcher={matcher}) in {settings_path}")

with open(settings_path, "w") as fh:
    json.dump(s, fh, indent=2)
PYEOF
fi

# ─── Step 6: report ───
echo ""
echo "─────────────────────────────────────────────"
echo "deploy_hook.sh complete: $NAME"
echo "─────────────────────────────────────────────"
if [ "$PRETEND" -eq 1 ]; then
  echo "Mode: pretend (no changes made)"
else
  echo "Target: $TARGET"
  echo "Event: $EVENT"
  echo "Matcher: $MATCHER"
  echo ""
  echo "Operator action required: restart Claude Code session to load the new hook."
fi

exit 0
