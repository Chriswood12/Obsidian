#!/usr/bin/env bash
set -euo pipefail

# Idempotent Ubuntu 24.04 x86_64 bootstrap for the Always-On Obsidian Brain VPS.
#
# Safe first-sync design:
#   1. Pulls live notes from Obsidian Sync in pull-only mode first.
#   2. Verifies Home.md and INDEX.md exist before doing anything else.
#   3. Attaches GitHub repo (.git) with --no-checkout and checks out ONLY
#      .agents, .scripts, and .gitignore so live synced notes are never clobbered.
#   4. Switches Obsidian Sync to bidirectional only after setup completes.

VAULT_DIR="${VAULT_DIR:-$HOME/vault}"
VAULT_ID="${OBSIDIAN_VAULT_ID:-9eb196ef1c18c1831bbf0bf8efe754cd}"
GIT_REPO_URL="${GIT_REPO_URL:-https://github.com/Chriswood12/Obsidian.git}"
DEVICE_NAME="${OBSIDIAN_DEVICE_NAME:-vps-brain}"
PREINSTALL_ONLY=0
if [[ "${1:-}" == "--preinstall-only" ]]; then
  PREINSTALL_ONLY=1
fi

export PATH="$HOME/.local/bin:$HOME/.local/obsidian-headless/node_modules/.bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

step() { printf "\n${BLUE}==> %s${NC}\n" "$*"; }
ok()   { printf "${GREEN}[OK]${NC} %s\n" "$*"; }
warn() { printf "${YELLOW}[WARN]${NC} %s\n" "$*"; }

SUDO=""
if [[ "${EUID}" -ne 0 ]] && command -v sudo >/dev/null 2>&1; then
  SUDO="sudo"
fi

step "1/7 Checking OS & architecture"
if [[ -f /etc/os-release ]]; then
  # shellcheck disable=SC1091
  source /etc/os-release
  echo "Detected: ${PRETTY_NAME:-Linux}"
  case "${ID:-}" in
    ubuntu|debian) ok "Supported Debian/Ubuntu host." ;;
    *) warn "Not Ubuntu/Debian (${ID:-unknown}); package install may need manual adjustment." ;;
  esac
else
  warn "/etc/os-release not found; proceeding anyway."
fi

ARCH="$(uname -m)"
if [[ "$ARCH" == "x86_64" ]]; then
  ok "Architecture: x86_64"
else
  warn "Architecture is $ARCH (recommended: x86_64 for prebuilt binaries)."
fi

step "2/7 Installing base packages, swap (if needed) & Node.js 22 LTS"
if [[ -f /proc/meminfo ]]; then
  MEM_MB="$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)"
  if [[ "${MEM_MB:-0}" -lt 2048 ]]; then
    if grep -q '^/' /proc/swaps 2>/dev/null; then
      ok "Swap already active."
    elif [[ -n "$SUDO" || "${EUID}" -eq 0 ]]; then
      echo "Low RAM detected (${MEM_MB} MB); creating 2 GB /swapfile for stability..."
      if [[ ! -f /swapfile ]]; then
        $SUDO fallocate -l 2G /swapfile 2>/dev/null || $SUDO dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none
        $SUDO chmod 600 /swapfile
        $SUDO mkswap /swapfile >/dev/null
      fi
      $SUDO swapon /swapfile || ok "Swap already active on /swapfile."
      if ! grep -q '^/swapfile ' /etc/fstab 2>/dev/null; then
        echo '/swapfile none swap sw 0 0' | $SUDO tee -a /etc/fstab >/dev/null
      fi
      echo 'vm.swappiness=20' | $SUDO tee /etc/sysctl.d/99-obsidian-swap.conf >/dev/null
      $SUDO sysctl -q -p /etc/sysctl.d/99-obsidian-swap.conf || true
      ok "Created and enabled 2 GB /swapfile (vm.swappiness=20)."
    else
      warn "Low RAM (${MEM_MB} MB) and no sudo available to create /swapfile."
    fi
  fi
fi

if command -v apt-get >/dev/null 2>&1; then
  $SUDO apt-get update -qq
  $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    git curl ca-certificates gnupg python3 inotify-tools build-essential jq util-linux
  ok "Base apt packages installed."
else
  warn "apt-get not found; ensure git, curl, python3, inotify-tools, jq, util-linux are installed."
fi

NEED_NODE=1
if command -v node >/dev/null 2>&1; then
  NODE_MAJOR="$(node -v | sed -E 's/^v([0-9]+).*/\1/')"
  if [[ "$NODE_MAJOR" -ge 22 ]]; then
    NEED_NODE=0
    ok "Node.js $(node -v) already installed."
  else
    warn "Node.js $(node -v) is older than v22; upgrading to Node 22 LTS."
  fi
fi

if [[ "$NEED_NODE" -eq 1 ]] && command -v apt-get >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | $SUDO -E bash -
  $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nodejs
  ok "Installed Node.js $(node -v)."
fi

if command -v timedatectl >/dev/null 2>&1; then
  $SUDO timedatectl set-timezone Europe/Copenhagen || warn "Could not set system timezone automatically."
  ok "Timezone set to Europe/Copenhagen."
fi

step "3/7 Installing obsidian-headless (ob) & Antigravity CLI (agy)"
if ! command -v ob >/dev/null 2>&1; then
  if [[ -n "$SUDO" ]]; then
    $SUDO npm install -g --no-audit --no-fund obsidian-headless
  else
    npm install -g --no-audit --no-fund obsidian-headless
  fi
fi
ok "ob ready: $(command -v ob)"

if ! command -v agy >/dev/null 2>&1; then
  curl -fsSL https://antigravity.google/cli/install.sh | bash
  export PATH="$HOME/.local/bin:$PATH"
fi
ok "agy ready: $(command -v agy)"

if [[ "$PREINSTALL_ONLY" -eq 1 ]]; then
  echo ""
  ok "Pre-install complete! Run 'bash /tmp/obsidian-kit/.scripts/vps/setup.sh' interactively to finish Obsidian Sync, agy login, and systemd setup."
  exit 0
fi

step "4/7 Safe first-sync with Obsidian Sync (pull-only first)"
if ! ob sync-list-remote >/dev/null 2>&1; then
  echo "Please sign in to Obsidian (prompts for email, password, and 2FA if enabled):"
  ob login
fi
ok "Logged into Obsidian account."

mkdir -p "$VAULT_DIR"
if ! ob sync-status --path "$VAULT_DIR" >/dev/null 2>&1; then
  echo "Setting up vault $VAULT_ID at $VAULT_DIR (device: $DEVICE_NAME)."
  echo "If E2EE is enabled, enter your Obsidian Sync encryption password when prompted:"
  ob sync-setup --vault "$VAULT_ID" --path "$VAULT_DIR" --device-name "$DEVICE_NAME"
fi

ob sync-config --path "$VAULT_DIR" --mode pull-only --json >/dev/null
ob sync --path "$VAULT_DIR"

if [[ ! -s "$VAULT_DIR/Home.md" || ! -s "$VAULT_DIR/INDEX.md" ]]; then
  echo "ERROR: Expected Home.md and INDEX.md in $VAULT_DIR after initial pull." >&2
  echo "Aborting before attaching git or switching to bidirectional sync." >&2
  exit 1
fi
ok "Initial pull-only sync verified (Home.md & INDEX.md present)."

step "5/7 Attaching GitHub repository safely (never overwriting live notes)"
if [[ ! -d "$VAULT_DIR/.git" ]]; then
  TMP_CLONE="$(mktemp -d)"
  trap 'rm -rf "$TMP_CLONE"' EXIT
  git clone --no-checkout "$GIT_REPO_URL" "$TMP_CLONE/repo"
  mv "$TMP_CLONE/repo/.git" "$VAULT_DIR/.git"
  rm -rf "$TMP_CLONE"
  trap - EXIT
  ok "Attached .git from $GIT_REPO_URL."
else
  ok "Git repository already attached in $VAULT_DIR."
fi

(
  cd "$VAULT_DIR"
  git reset --mixed HEAD >/dev/null
  git checkout HEAD -- .agents .scripts .gitignore .github .obsidian
  chmod +x .scripts/vps/vault_brain.py .scripts/vps/run_job.sh .scripts/vps/setup.sh .scripts/vps/retire_mac_watcher.sh 2>/dev/null || true
)
ok "Checked out .agents, .scripts, .gitignore, .github, and .obsidian without touching synced notes."

ob sync-config --path "$VAULT_DIR" --mode bidirectional --json >/dev/null
ok "Switched Obsidian Sync to bidirectional mode."

step "6/7 Authenticating Antigravity CLI & installing plugins"
if ! agy login --status >/dev/null 2>&1; then
  echo "Follow the URL below to sign into Antigravity CLI:"
  agy login --no-browser
fi
ok "Antigravity CLI authenticated."

PLUGINS=(
  "gcalendar@antigravity-plugins-official"
  "gmail@antigravity-plugins-official"
  "gdrive@antigravity-plugins-official"
  "gdocs@antigravity-plugins-official"
  "obsidian@antigravity-plugins-partners"
)
for plugin in "${PLUGINS[@]}"; do
  name="${plugin%@*}"
  agy plugin install "$plugin" || warn "Plugin install returned non-zero for $plugin (may already be installed)."
  agy plugin enable "$name" || true
done
ok "Plugins installed & enabled."

VPS_IP="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
VPS_IP="${VPS_IP:-<vps-ip>}"
echo ""
echo ">>> One-time Google Workspace OAuth login (Gmail, Calendar, Drive, Docs):"
echo "    On your Mac, open an SSH tunnel:"
echo "      ssh -L 4400:localhost:4400 ${USER}@${VPS_IP}"
echo "    Inside that SSH session, start the Antigravity Web Hub:"
echo "      agy --hub"
echo "    Then open http://localhost:4400 in your browser and connect Google"
echo "    under Plugins Manager (gcalendar, gmail, gdrive, gdocs). Press Ctrl+C when done."
echo ""

step "7/7 Installing & enabling systemd --user services and timers"
ENV_DIR="$HOME/.config/obsidian-brain"
ENV_FILE="$ENV_DIR/env"
STATE_DIR="$HOME/.local/state/obsidian-brain"
SYSTEMD_DIR="$HOME/.config/systemd/user"

mkdir -p "$ENV_DIR" "$STATE_DIR" "$SYSTEMD_DIR"

if [[ ! -f "$ENV_FILE" ]]; then
  sed \
    -e "s|^VAULT_DIR=.*|VAULT_DIR=\"${VAULT_DIR}\"|" \
    -e "s|^OBSIDIAN_VAULT_ID=.*|OBSIDIAN_VAULT_ID=\"${VAULT_ID}\"|" \
    -e "s|^OBSIDIAN_BRAIN_LOCK=.*|OBSIDIAN_BRAIN_LOCK=\"${STATE_DIR}/brain.lock\"|" \
    "$VAULT_DIR/.scripts/vps/env.example" > "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  ok "Created $ENV_FILE (edit to add optional NTFY_TOPIC)."
else
  ok "Keeping existing $ENV_FILE."
fi

for unit in "$VAULT_DIR/.scripts/vps/systemd/"*; do
  base="$(basename "$unit")"
  if [[ "$VAULT_DIR" != "$HOME/vault" ]]; then
    sed "s|%h/vault|${VAULT_DIR}|g" "$unit" > "$SYSTEMD_DIR/$base"
  else
    cp "$unit" "$SYSTEMD_DIR/$base"
  fi
done
ok "Copied systemd units to $SYSTEMD_DIR."

if command -v loginctl >/dev/null 2>&1; then
  $SUDO loginctl enable-linger "$USER" || warn "Could not enable linger for $USER; run: sudo loginctl enable-linger $USER"
  ok "Enabled systemd lingering for $USER."
fi

systemctl --user daemon-reload
systemctl --user enable --now \
  obsidian-sync.service \
  obsidian-brain.service \
  obsidian-gtasks-inbox.timer \
  obsidian-audiobooks.timer \
  obsidian-watchlist.timer \
  obsidian-morning.timer \
  obsidian-health.timer \
  obsidian-hevy.timer \
  obsidian-hevy-overload.timer \
  obsidian-weekly-review.timer \
  obsidian-evening-triage.timer \
  obsidian-git-backup.timer

ok "All Obsidian Brain services & timers enabled and started!"

cat <<EOF

Verification commands:
  systemctl --user status obsidian-sync obsidian-brain
  systemctl --user list-timers 'obsidian-*'
  journalctl --user -u obsidian-brain -f
  journalctl --user -u obsidian-sync -f

Next step:
  1. Complete Google Workspace OAuth via 'ssh -L 4400:localhost:4400 ${USER}@${VPS_IP}' + 'agy --hub'
  2. Test checking '- [x] @agent say hi' in any note from your Pixel!
  3. Once verified live, retire the Mac watcher on your Mac:
     .scripts/vps/retire_mac_watcher.sh
EOF
