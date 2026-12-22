#!/usr/bin/env bash
set -euo pipefail

# Hardened helper for headless Obsidian Sync (never uses npx, never deletes on pull).
#
# Safety guarantees:
# 1. `pull` ALWAYS runs in `pull-only` mode so it can never delete remote files.
# 2. If `VAULT_DIR` has zero .md files, stale state.db is wiped before sync-setup
#    (obsidian-headless keys state.db by VAULT_ID, not by local path).
# 3. `push` refuses to run unless Home.md, INDEX.md, and >= 10 .md files exist,
#    and immediately flips sync mode back to `pull-only` after pushing.
# 4. Invokes local `ob` binary directly so passwords are never echoed by npx.

CMD="${1:-}"
VAULT_DIR="${2:-/tmp/obsidian-sync-vault}"
EMAIL="chris.axel.wood@gmail.com"
VAULT_ID="9eb196ef1c18c1831bbf0bf8efe754cd"
DEVICE_NAME="antigravity-cloud"
OB_PREFIX="${HOME}/.local/obsidian-headless"
OB="${OB_PREFIX}/node_modules/.bin/ob"
STATE_DIR="${HOME}/.config/obsidian-headless/sync/${VAULT_ID}"

ensure_ob() {
  if [[ ! -x "$OB" ]]; then
    mkdir -p "$OB_PREFIX"
    npm install --silent --no-audit --no-fund --prefix "$OB_PREFIX" --allow-scripts=better-sqlite3 obsidian-headless >/dev/null
  fi
}

ensure_login() {
  local pass="${OBSIDIAN_PASSWORDCORRECT:-${OBSIDIAN_PASSWORD:-}}"
  if [[ -z "$pass" ]]; then
    echo "Missing OBSIDIAN_PASSWORDCORRECT (or OBSIDIAN_PASSWORD) environment variable." >&2
    exit 1
  fi
  "$OB" login --email "$EMAIL" --password "$pass"
}

count_md_files() {
  find "$VAULT_DIR" -type f -name "*.md" -not -path "*/.obsidian/*" 2>/dev/null | wc -l | tr -d ' '
}

case "$CMD" in
  pull)
    ensure_ob
    ensure_login
    mkdir -p "$VAULT_DIR"
    md_count="$(count_md_files)"
    if [[ "$md_count" -eq 0 ]]; then
      rm -rf "$STATE_DIR"
    fi
    if ! "$OB" sync-status --path "$VAULT_DIR" >/dev/null 2>&1; then
      vault_pass="${OBSIDIAN_VAULT_PASSWORD:-}"
      if [[ -z "$vault_pass" ]]; then
        echo "Missing OBSIDIAN_VAULT_PASSWORD environment variable for sync-setup." >&2
        exit 1
      fi
      "$OB" sync-setup --vault "$VAULT_ID" --path "$VAULT_DIR" --password "$vault_pass" --device-name "$DEVICE_NAME" --json >/dev/null
    fi
    "$OB" sync-config --path "$VAULT_DIR" --mode pull-only --json >/dev/null
    "$OB" sync --path "$VAULT_DIR"
    ;;
  push)
    ensure_ob
    if [[ ! -d "$VAULT_DIR" ]]; then
      echo "ABORT push: vault directory does not exist: $VAULT_DIR" >&2
      exit 1
    fi
    if [[ ! -s "$VAULT_DIR/Home.md" || ! -s "$VAULT_DIR/INDEX.md" ]]; then
      echo "ABORT push: Home.md or INDEX.md missing/empty in $VAULT_DIR" >&2
      exit 1
    fi
    md_count="$(count_md_files)"
    if [[ "$md_count" -lt 10 ]]; then
      echo "ABORT push: only $md_count .md file(s) found in $VAULT_DIR (safety minimum: 10)" >&2
      exit 1
    fi
    trap '"$OB" sync-config --path "$VAULT_DIR" --mode pull-only --json >/dev/null 2>&1 || true' EXIT
    "$OB" sync-config --path "$VAULT_DIR" --mode bidirectional --json >/dev/null
    "$OB" sync --path "$VAULT_DIR"
    ;;
  *)
    echo "Usage: $0 {pull|push} [vault_dir]" >&2
    exit 2
    ;;
esac
