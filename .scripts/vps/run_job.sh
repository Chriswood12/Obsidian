#!/usr/bin/env bash
set -euo pipefail

# Scheduled job runner for Obsidian Brain systemd timers.
# Shares the exact same flock file as vault_brain.py so live @agent commands
# and scheduled runs never collide.

JOB="${1:-}"
if [[ -z "$JOB" ]]; then
  echo "Usage: $0 {morning|evening-triage|health|watchlist|audiobooks|git-backup}" >&2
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

has_stale_threads() {
  python3 - "$VAULT_DIR" <<'PY'
import json, subprocess, sys
out = subprocess.check_output(
    [sys.executable, ".scripts/vault_ops.py", "--root", sys.argv[1], "stale-threads", "--min-age", "30", "--json"],
    text=True,
)
items = json.loads(out)
raise SystemExit(0 if items else 1)
PY
}

run_agy_with_fallback() {
  local effort="$1"
  local timeout_str="$2"
  local prompt="$3"
  local model=""
  model="$(python3 .scripts/vault_ops.py pick-model --effort "$effort" || true)"
  if [[ -n "$model" ]]; then
    log "Running agy with model=$model (timeout=$timeout_str)"
    agy -p "$prompt" \
      --model "$model" \
      --no-server \
      --dangerously-skip-permissions \
      --print-timeout "$timeout_str"
  else
    agy -p "$prompt" \
      --effort "$effort" \
      --no-server \
      --dangerously-skip-permissions \
      --print-timeout "$timeout_str"
  fi
}

case "$JOB" in
  morning)
    log "Running Morning Briefing..."
    run_agy_with_fallback low 5m "Run the morning skill in .agents/skills/morning/SKILL.md on this vault in Europe/Copenhagen timezone. Update NOW.md (under 25 lines) and today's Daily/YYYY-MM-DD.md (include a '## Morning Briefing' heading, a 1-line '- **AI Quota:** <output>' bullet from python3 .scripts/vault_ops.py usage, and a compact '## News' section from python3 .scripts/vault_ops.py news --limit 3). Never send emails, trash Gmail messages, or modify calendar events with external guests. Run python3 .scripts/vault_ops.py check before finishing."
    python3 .scripts/vault_ops.py check
    if [[ -n "${NTFY_TOPIC:-}" && -f ".scripts/send_morning_briefing_ntfy.py" ]]; then
      python3 .scripts/send_morning_briefing_ntfy.py --date "$(date '+%Y-%m-%d')" || log "WARN: ntfy push failed (non-fatal)"
    fi
    log "Morning Briefing complete."
    ;;

  evening-triage)
    pending_triage=0
    stale_threads=0
    if has_pending_triage >/dev/null 2>&1; then
      pending_triage=1
    fi
    if has_stale_threads >/dev/null 2>&1; then
      stale_threads=1
    fi
    if [[ "$pending_triage" -eq 0 && "$stale_threads" -eq 0 ]]; then
      log "Nothing to triage or fold; skipping agy run."
      exit 0
    fi
    log "Running evening triage (pending_triage=$pending_triage, stale_threads=$stale_threads)..."
    run_agy_with_fallback low 8m "Run the triage skill in .agents/skills/triage/SKILL.md on this vault (evening mode). Process all Inbox/ files and NOW.md Scratchpad bullets, update INDEX.md and NOW.md (under 25 lines), leave a blank line between the empty '-' bullet and '- [ ] Triage to Agent' unchecked at the bottom of Scratchpad. Also run 'python3 .scripts/vault_ops.py stale-threads --min-age 30' and, for each flagged note in Notes/, fold completed '@agent ... · *done HH:MM ✓*' prompts and their Agent reply callouts into clean structured sections of that note, removing the folded trigger lines and any accidental plaintext API keys/secrets already moved to env files. NEVER modify or remove unchecked '- [ ] @agent' drafts, active '· *Working…*' lines, or unresolved '· *failed*' lines. Run python3 .scripts/vault_ops.py check before finishing. Never send emails, trash messages, invite external guests, or modify/delete existing shared calendar events."
    log "Evening triage complete."
    ;;

  health)
    log "Running Health Connect sync..."
    run_agy_with_fallback low 5m "Run the health skill in .agents/skills/health/SKILL.md on this vault. Update Notes/Health/Health Metrics Log.md if a newer Health Connect.zip is available, delete /tmp/Health Connect.zip afterward, and run python3 .scripts/vault_ops.py check."
    log "Health Connect sync complete."
    ;;

  watchlist)
    log "Running Stremio Watchlist sync..."
    python3 .scripts/sync_watchlist.py
    log "Watchlist sync complete."
    ;;

  audiobooks)
    log "Running TorBox Audiobook sync..."
    python3 .scripts/torbox_audiobooks.py sync
    log "TorBox Audiobook sync complete."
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
    echo "Unknown job: $JOB (expected: morning|evening-triage|health|watchlist|audiobooks|git-backup)" >&2
    exit 2
    ;;
esac
