---
type: reference
status: active
created: 2026-12-22
updated: 2026-12-22
tags:
  - vps
  - notifications
---

# ntfy Push Notifications

Setup guide for Pixel push notifications from [[VPS Obsidian Brain]] (triage status, `@agent` completion/errors, and the `07:00` Morning Briefing push via `.scripts/send_morning_briefing_ntfy.py`).

- **Status:** Live (`2026-12-22`) — `NTFY_TOPIC` saved in VPS `~/.config/obsidian-brain/env` (`chmod 600`, kept out of vault/Git).

## Setup Steps

1. **Pixel:** Install *ntfy* (Play Store / F-Droid) → **+** → subscribe to a long random topic (e.g. `chris-vault-<12+ random chars>`). Topics on public `ntfy.sh` are unauthenticated, so the topic name acts as the password.
2. **VPS:** Edit `~/.config/obsidian-brain/env`:
   - `NTFY_TOPIC="chris-vault-..."`
   - `NTFY_SERVER="https://ntfy.sh"` *(or self-hosted URL)*
   - Optional: `NTFY_TOKEN` (for auth) and `NTFY_PRIORITY="default"`
3. **Restart service:** `systemctl --user restart obsidian-brain.service`
4. **Test:** `curl -d "Hello from VPS" ntfy.sh/$NTFY_TOPIC`
5. **Dry-run Morning Briefing:** `python3 .scripts/send_morning_briefing_ntfy.py --date $(date +%F)`

## Tips

- Disable Android battery optimization for *ntfy* on Pixel so pushes arrive reliably.
- Enable *Instant delivery* if self-hosting.

---
[[VPS Obsidian Brain]] · [[INDEX]] · [[Home]]
