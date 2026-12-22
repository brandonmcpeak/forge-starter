#!/usr/bin/env bash
# release: core
# install-shim.sh — set up the Obsidian link shim to run at login (self-serve).
#
# Derives every path itself (node, HOME, ~/.claude) so there is no machine-specific
# config to hand-edit. macOS: installs a launchd agent that runs at login + restarts
# on crash. Non-macOS: prints the manual / systemd path instead of guessing.
#
# Usage:
#   bash install-shim.sh                 # install + start (macOS) or print guidance
#   bash install-shim.sh --uninstall     # stop + remove the launchd agent (macOS)
#   OBSIDIAN_SHIM_PORT=12345 bash install-shim.sh   # use a non-default port
#
# After install, set the SAME port in the link-hint hook's OBSIDIAN_SHIM URL if you
# changed it from the 47842 default.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${OBSIDIAN_SHIM_PORT:-47842}"
LABEL="com.user.obsidian-link-shim"
SHIM_SRC="$SCRIPT_DIR/obsidian-link-shim.js"
SHIM_DEST="$HOME/.claude/services/obsidian-link-shim.js"
PLIST_DEST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/.claude/logs"

NODE_BIN="$(command -v node || true)"
if [ -z "$NODE_BIN" ]; then
  echo "ERROR: node not found on PATH. Install Node.js first." >&2
  exit 1
fi

uninstall() {
  if [ "$(uname)" = "Darwin" ] && [ -f "$PLIST_DEST" ]; then
    launchctl unload "$PLIST_DEST" 2>/dev/null || true
    rm -f "$PLIST_DEST"
    echo "Uninstalled: $LABEL (the shim source at $SHIM_DEST is left in place)."
  else
    echo "Nothing to uninstall (no launchd agent at $PLIST_DEST)."
  fi
}

if [ "${1:-}" = "--uninstall" ]; then uninstall; exit 0; fi

# 1. Place the shim source under ~/.claude/services/ (idempotent copy).
mkdir -p "$(dirname "$SHIM_DEST")" "$LOG_DIR"
if [ "$SHIM_SRC" != "$SHIM_DEST" ]; then
  cp "$SHIM_SRC" "$SHIM_DEST"
fi
echo "Shim source: $SHIM_DEST"

# 2. macOS → launchd agent. Other OSes → guidance, no guessing.
if [ "$(uname)" != "Darwin" ]; then
  cat <<EOF

Not macOS — no launchd. Run the shim however your OS keeps a loopback service alive:
  - Quick test:   OBSIDIAN_SHIM_PORT=$PORT node "$SHIM_DEST"
  - systemd user unit (Linux): create ~/.config/systemd/user/obsidian-link-shim.service
      [Service]
      Environment=OBSIDIAN_SHIM_PORT=$PORT
      ExecStart=$NODE_BIN $SHIM_DEST
      Restart=always
      [Install]
      WantedBy=default.target
    then: systemctl --user enable --now obsidian-link-shim
Health check once running: curl -s http://127.0.0.1:$PORT/health
EOF
  exit 0
fi

# 3. Render the plist from the template (or inline) with derived values.
mkdir -p "$(dirname "$PLIST_DEST")"
cat > "$PLIST_DEST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$NODE_BIN</string>
        <string>$SHIM_DEST</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>OBSIDIAN_SHIM_PORT</key>
        <string>$PORT</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$LOG_DIR/obsidian-link-shim.out.log</string>
    <key>StandardErrorPath</key>
    <string>$LOG_DIR/obsidian-link-shim.err.log</string>
    <key>WorkingDirectory</key>
    <string>$HOME</string>
    <key>ProcessType</key>
    <string>Background</string>
</dict>
</plist>
EOF

launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"
sleep 1
if curl -s --max-time 3 "http://127.0.0.1:$PORT/health" | grep -q ok; then
  echo "✅ Shim running at http://127.0.0.1:$PORT/obs (loads at login, restarts on crash)."
  echo "   If you changed the port from 47842, set OBSIDIAN_SHIM to match in the link-hint hook."
else
  echo "⚠️ Installed the launchd agent but the health check did not pass yet."
  echo "   Check: launchctl list | grep obsidian; tail $LOG_DIR/obsidian-link-shim.err.log"
fi
