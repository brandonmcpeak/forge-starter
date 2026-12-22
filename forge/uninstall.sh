#!/usr/bin/env bash
# release: core
# Forge uninstaller — delegates to install.sh --uninstall.
# Only removes symlinks whose target resolves into this repo; foreign or real-file
# targets at the same name are left untouched (see install.sh _ours/_unlink guard).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/install.sh" --uninstall "$@"
