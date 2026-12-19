#!/usr/bin/env bash
set -euo pipefail

# Scheduled job runner for Obsidian Brain systemd timers.
# Shares the exact same flock file as vault_brain.py so live @agent commands
# and scheduled runs never collide.

JOB="${1:-}"
if [[ -z "$JOB" ]]; then
  echo "Usage: $0 {morning|evening-triage|health|git-backup}" >&2
  exit 2
fi

ENV_FILE="${HOME}/.config/obsidian-brain/env"
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

export TZ="${TZ:-Europe/Copenhagen}"
export PATH="$HOME/.local/bin:$HOME/.local/obsidian-headless/node_modules/.bin:/usr/local/bin:/usr/bin:/bin"
# Force agy to use its file-based token store on headless systemd (no desktop keyring).
export SSH_CONNECTION="${SSH_CONNECTION:-127.0.0.1 0 127.0.0.1 22}"
unset DBUS_SESSION_BUS_ADDRESS || true

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_DIR="${VAULT_DIR:-$(cd "$SCRIPT_DIR/../.." && pwd)}"
LOCK_FILE="${OBSIDIAN_BRAIN_LOCK:-$HOME/.local/state/obsidian-brain/brain.lock}"

mkdir -p "$(dirname "$LOCK_FILE")"

log() {
  printf '[%s] [job:%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$JOB" "$*"
}

if [[ ! -d "$VAULT_DIR" ]]; then
  log "ERROR: VAULT_DIR does not exist: $VAULT_DIR"
  exit 1
fi

exec 9>"$LOCK_FILE"
if ! flock -w 600 9; then
  log "ERROR: Timed out waiting for lock $LOCK_FILE"
  exit 1
fi

cd "$VAULT_DIR"

has_pending_triage() {
  python3 - "$VAULT_DIR" <<'PY'
import pathlib, re, sys
root = pathlib.Path(sys.argv[1])
inbox = root / "Inbox"
if inbox.exists():
    for p in inbox.iterdir():
        if p.name.startswith("."):
            continue
        if p.is_file() or p.is_dir():
            print("inbox")
            raise SystemExit(0)

now_file = root / "NOW.md"
if now_file.exists():
    text = now_file.read_text(encoding="utf-8")
    m = re.search(r"^##\s+Scratchpad\s*$([\s\S]*?)(?=^##\s+|\Z)", text, re.MULTILINE)
    if m:
        for raw in m.group(1).splitlines():
            line = raw.strip()
            if not line or line == "-" or line == "---":
                continue
            if re.match(r"^-\s*\[[ xX]\]\s*Triage to Agent\b", line):
                continue
            print("scratchpad")
            raise SystemExit(0)

raise SystemExit(1)
PY
}

case "$JOB" in
  morning)
    log "Running Morning Briefing..."
    agy -p "Run the morning skill in .agents/skills/morning/SKILL.md on this vault in Europe/Copenhagen timezone. Update NOW.md (under 25 lines) and today's Daily/YYYY-MM-DD.md (include a '## Morning Briefing' heading and compact '## News' section from python3 .scripts/vault_ops.py news --limit 3). Never send emails, trash Gmail messages, or modify calendar events with external guests. Run python3 .scripts/vault_ops.py check before finishing." \
      --effort low \
      --no-server \
      --dangerously-skip-permissions \
      --print-timeout 5m
    python3 .scripts/vault_ops.py check
    if [[ -n "${NTFY_TOPIC:-}" && -f ".scripts/send_morning_briefing_ntfy.py" ]]; then
      python3 .scripts/send_morning_briefing_ntfy.py --date "$(date '+%Y-%m-%d')" || log "WARN: ntfy push failed (non-fatal)"
    fi
    log "Morning Briefing complete."
    ;;

  evening-triage)
    if ! has_pending_triage >/dev/null 2>&1; then
      log "Nothing to triage; skipping agy run."
      exit 0
    fi
    log "Pending Inbox/Scratchpad items found; running evening triage..."
    agy -p "Run the triage skill in .agents/skills/triage/SKILL.md on this vault. Process all Inbox/ files and NOW.md Scratchpad bullets, update INDEX.md and NOW.md (under 25 lines), leave a blank line between the empty '-' bullet and '- [ ] Triage to Agent' unchecked at the bottom of Scratchpad, and run python3 .scripts/vault_ops.py check. Never send emails, trash messages, invite external guests, or modify/delete existing shared calendar events." \
      --effort low \
      --no-server \
      --dangerously-skip-permissions \
      --print-timeout 5m
    log "Evening triage complete."
    ;;

  health)
    log "Running Health Connect sync..."
    agy -p "Run the health skill in .agents/skills/health/SKILL.md on this vault. Update Notes/Health/Health Metrics Log.md if a newer Health Connect.zip is available, delete /tmp/Health Connect.zip afterward, and run python3 .scripts/vault_ops.py check." \
      --effort low \
      --no-server \
      --dangerously-skip-permissions \
      --print-timeout 5m
    log "Health Connect sync complete."
    ;;

  git-backup)
    log "Running nightly GitHub backup..."
    python3 .scripts/vault_ops.py check || log "WARN: vault_ops check reported issues; proceeding with backup."
    if [[ -n "$(git status --porcelain -- ':!.obsidian' ':!.github')" ]]; then
      git add -A -- ':!.obsidian' ':!.github'
      if ! git diff --cached --quiet; then
        git commit -m "VPS auto-backup $(date '+%Y-%m-%d %H:%M')"
      fi
    else
      log "Working tree clean; no new commit needed."
    fi
    git pull --rebase --autostash origin main
    git push origin main
    log "Nightly GitHub backup complete."
    ;;

  *)
    echo "Unknown job: $JOB (expected: morning|evening-triage|health|git-backup)" >&2
    exit 2
    ;;
esac
