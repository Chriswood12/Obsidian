#!/usr/bin/env bash
set -euo pipefail

# Safely unload and disable the legacy macOS launchd watcher once the VPS is live.

PLIST="$HOME/Library/LaunchAgents/com.chriswood.obsidian-triage.plist"
BAK="${PLIST}.bak"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This helper is for macOS only." >&2
  exit 1
fi

if [[ ! -f "$PLIST" ]]; then
  echo "No active plist found at $PLIST (already retired)."
  exit 0
fi

echo "Unloading launchd job: com.chriswood.obsidian-triage"
launchctl bootout "gui/$(id -u)" "$PLIST" 2>/dev/null || launchctl unload "$PLIST" 2>/dev/null || true

mv "$PLIST" "$BAK"
echo "Disabled and moved to backup: $BAK"
echo "Mac watcher retired. Your VPS now handles all Triage & @agent triggers 24/7."
