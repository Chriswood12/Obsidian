#!/usr/bin/env bash
set -euo pipefail

# Scheduled job runner for Obsidian Brain systemd timers.
# Shares the exact same flock file as vault_brain.py so live @agent commands
# and scheduled runs never collide.

JOB="${1:-}"
if [[ -z "$JOB" ]]; then
  echo "Usage: $0 {morning|evening-triage|health|watchlist|hevy|audiobooks|gtasks-inbox|weekly-review|hevy-overload|git-backup}" >&2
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
        if p.name.startswith(".") or p.name == "README.md":
            continue
        if p.is_file() or p.is_dir():
            print("inbox")
            raise SystemExit(0)

home_file = root / "Home.md"
if home_file.exists():
    text = home_file.read_text(encoding="utf-8")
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
    run_agy_with_fallback low 5m "Run the morning skill in .agents/skills/morning/SKILL.md on this vault in Europe/Copenhagen timezone. Update Home.md (under 25 lines) and today's Daily/YYYY-MM-DD.md (include a '## Morning Briefing' heading, a 1-line '- **AI Quota:** <output>' bullet from python3 .scripts/vault_ops.py usage, and a compact '## News' section from python3 .scripts/vault_ops.py news --limit 3). Never send emails, trash Gmail messages, or modify calendar events with external guests. Run python3 .scripts/vault_ops.py check before finishing."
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
    run_agy_with_fallback low 8m "Run the triage skill in .agents/skills/triage/SKILL.md on this vault (evening mode). Process all Inbox/ files and Home.md Scratchpad bullets, update INDEX.md and Home.md (under 25 lines), leave a blank line between the empty '-' bullet and '- [ ] Triage to Agent' unchecked at the bottom of Scratchpad. Also run 'python3 .scripts/vault_ops.py stale-threads --min-age 30' and, for each flagged note, fold completed '@agent ... · *done HH:MM ✓*' prompts and their Agent reply callouts into clean structured sections of that note, removing the folded trigger lines and any accidental plaintext API keys/secrets already moved to env files. NEVER modify or remove unchecked '- [ ] @agent' drafts, active '· *Working…*' lines, or unresolved '· *failed*' lines. Run python3 .scripts/vault_ops.py check before finishing. Never send emails, trash messages, invite external guests, or modify/delete existing shared calendar events."
    log "Evening triage complete."
    ;;

  health)
    log "Running Health Connect sync..."
    run_agy_with_fallback low 5m "Run the health skill in .agents/skills/health/SKILL.md on this vault. Update Health Metrics Log.md if a newer Health Connect.zip is available, delete /tmp/Health Connect.zip afterward, and run python3 .scripts/vault_ops.py check."
    log "Health Connect sync complete."
    ;;

  watchlist)
    log "Running Stremio Watchlist sync..."
    python3 .scripts/sync_watchlist.py
    log "Watchlist sync complete."
    ;;

  hevy)
    log "Running Hevy API sync..."
    sync_out="$(python3 .scripts/sync_hevy.py)"
    log "$sync_out"
    if [[ "$sync_out" != *"Hevy sync: 0 new, 0 updated"* ]]; then
      log "New/updated workout detected; refreshing progressive overload targets..."
      python3 .scripts/hevy_overload.py apply --write-note || log "WARN: hevy_overload apply failed (non-fatal)"
    fi
    log "Hevy sync complete."
    ;;

  audiobooks)
    log "Running TorBox Audiobook sync..."
    python3 .scripts/torbox_audiobooks.py sync
    log "TorBox Audiobook sync complete."
    ;;

  gtasks-inbox)
    log "Running Google Tasks -> Inbox sync..."
    python3 .scripts/gtasks_inbox_sync.py
    log "Google Tasks -> Inbox sync complete."
    ;;

  weekly-review)
    log "Generating weekly review..."
    python3 .scripts/vault_ops.py weekly-review --write
    log "Weekly review complete."
    ;;

  hevy-overload)
    log "Computing progressive overload targets..."
    if [[ -n "${HEVY_API_KEY:-}" ]]; then
      python3 .scripts/hevy_overload.py apply --write-note
    else
      log "HEVY_API_KEY not set; updating Obsidian plan only."
      python3 .scripts/hevy_overload.py plan --write-note
    fi
    log "Progressive overload job complete."
    ;;

  git-backup)
    log "Running nightly GitHub backup..."
    python3 .scripts/vault_ops.py check || log "WARN: vault_ops check reported issues; proceeding with backup."
    MAX_GIT_FILE_BYTES=10485760
    # Version safe .obsidian/ config & snippets while excluding local workspace/cache/plugin binaries.
    GIT_ADD_EXCLUDES=(':!.github' ':!.obsidian/workspace.json' ':!.obsidian/workspace-mobile.json' ':!.obsidian/cache' ':!.obsidian/plugins')
    if [[ -n "$(git status --porcelain -- "${GIT_ADD_EXCLUDES[@]}")" ]]; then
      git add -A -- "${GIT_ADD_EXCLUDES[@]}"
      while IFS= read -r -d '' staged_file; do
        [[ -f "$staged_file" ]] || continue
        file_bytes="$(stat -c%s "$staged_file" 2>/dev/null || stat -f%z "$staged_file" 2>/dev/null || echo 0)"
        if [[ "$file_bytes" -gt "$MAX_GIT_FILE_BYTES" ]]; then
          git reset -q HEAD -- "$staged_file"
          log "WARN: Skipping >10 MB file from git backup ($((file_bytes / 1048576)) MB): $staged_file"
        fi
      done < <(git diff --cached --name-only -z --diff-filter=AM)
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
    echo "Unknown job: $JOB (expected: morning|evening-triage|health|watchlist|hevy|audiobooks|gtasks-inbox|weekly-review|hevy-overload|git-backup)" >&2
    exit 2
    ;;
esac
