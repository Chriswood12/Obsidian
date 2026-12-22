#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

VAULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NOW_FILE="$VAULT_DIR/Home.md"
LOCK_DIR="/tmp/obsidian-triage.lock"
LOG_FILE="$HOME/Library/Logs/obsidian-triage.log"

mkdir -p "$(dirname "$LOG_FILE")"

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG_FILE"
}

notify() {
  local msg="$1"
  osascript -e "display notification \"${msg//\"/\\\"}\" with title \"Obsidian Triage\"" >/dev/null 2>&1 || true
}

set_status() {
  local mode="$1"
  python3 - "$NOW_FILE" "$mode" <<'PY'
import datetime, pathlib, re, sys
p = pathlib.Path(sys.argv[1])
mode = sys.argv[2]
text = p.read_text(encoding="utf-8")
now = datetime.datetime.now().strftime("%H:%M")

if mode == "running":
    new_text = re.sub(
        r"^- \[[xX]\] Triage to Agent(?:\s*·\s*\*[^*\n]+\*)?",
        "- [x] Triage to Agent · *Triaging…*",
        text,
        flags=re.MULTILINE,
    )
elif mode == "done":
    new_text = re.sub(
        r"^- \[[ xX]\] Triage to Agent\b.*$",
        f"- [ ] Triage to Agent · *last: {now} ✓*",
        text,
        flags=re.MULTILINE,
    )
elif mode == "failed":
    new_text = re.sub(
        r"^- \[[xX]\] Triage to Agent(?:\s*·\s*\*[^*\n]+\*)?",
        f"- [ ] Triage to Agent · *failed {now}*",
        text,
        flags=re.MULTILINE,
    )
else:
    raise SystemExit(f"Unknown status mode: {mode}")

if new_text != text:
    p.write_text(new_text, encoding="utf-8")
PY
}

# Fast exit before locking if trigger is not checked
if [[ ! -f "$NOW_FILE" ]] || ! grep -Eq '^- \[[xX]\] Triage to Agent' "$NOW_FILE"; then
  exit 0
fi

# Atomic lock with 900s stale-lock cleanup
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  lock_mtime=$(stat -f %m "$LOCK_DIR" 2>/dev/null || echo 0)
  now_epoch=$(date +%s)
  if (( now_epoch - lock_mtime > 900 )); then
    rm -rf "$LOCK_DIR"
    mkdir "$LOCK_DIR" 2>/dev/null || exit 0
  else
    exit 0
  fi
fi
trap 'rm -rf "$LOCK_DIR"' EXIT

# Debounce 2s so Obsidian Sync finishes flushing Home.md and Inbox/ drops
sleep 2

if ! grep -Eq '^- \[[xX]\] Triage to Agent' "$NOW_FILE"; then
  exit 0
fi

if ! command -v agy >/dev/null 2>&1 || ! agy login --status >/dev/null 2>&1; then
  log "ERROR: agy is missing or not authenticated. Run 'agy login' in Terminal."
  notify "Run 'agy login' in Terminal to enable Triage to Agent"
  set_status failed
  exit 1
fi

log "Starting triage run..."
notify "Triaging Inbox & Scratchpad..."
set_status running

cd "$VAULT_DIR"
status=0
agy -p "Run the triage skill in .agents/skills/triage/SKILL.md on this vault. Process all Inbox/ files and Home.md Scratchpad bullets (if text was accidentally dictated onto the same line after 'Triage to Agent' or its status tag, triage that text too), update INDEX.md and Home.md, keep Home.md under 25 lines, leave a blank line between the empty '-' bullet and '- [ ] Triage to Agent' unchecked at the bottom of Scratchpad (the watcher stamps the completion timestamp afterward), and run python3 .scripts/vault_ops.py check. You may create solo Google Calendar events (no external guests, checking for duplicates first) and save Gmail drafts when requested by captures, per SKILL.md. Never send emails, trash messages, invite external guests, or modify/delete existing shared calendar events." \
  --effort low \
  --dangerously-skip-permissions \
  --print-timeout 5m >> "$LOG_FILE" 2>&1 || status=$?

if [[ $status -eq 0 ]]; then
  set_status done
  log "Triage run completed successfully."
  notify "Triage complete"
else
  set_status failed
  log "Triage run failed with exit code $status."
  notify "Triage failed — check obsidian-triage.log"
fi

exit "$status"
