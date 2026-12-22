---
type: reference
status: active
updated: 2026-12-20
---

# VPS Obsidian Brain

Always-on Ubuntu 24.04 (`x86_64`) VPS setup that keeps [[Home]], `Inbox/`, and every note wired to Antigravity 24/7 — so Pixel and Mac stay pure Obsidian clients with zero local watchers or sync races.

## EU / Cloud VPS Provider Comparison (2026)

| Provider | Specs | Est. Cost | Billing & Catch | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **GCP `e2-micro`** (`us-central1`) | 2 shared vCPU, 1 GB RAM (+ 2 GB swap), 30 GB Standard disk | **\$0/mo net** *(~25 kr./mo IPv4 covered by your `68,06 kr./mo` Google AI Pro credit)* | Must use `us-central1` + Standard disk; tick auto-apply on billing account `01BBFD-...` | **Best \$0 Pick** |
| **GCP `e2-small`** (`us-central1`) | 2 shared vCPU, **2 GB RAM**, 30 GB Standard disk | ~40 kr./mo net *(after `68,06 kr./mo` credit)* | Easy 30-sec resize from `e2-micro` if needed | Great upgrade |
| **Hetzner Cloud CX23 / CAX11** | 2 vCPU, 4 GB RAM, 40 GB NVMe, DE/FI | ~€6.50–€8.11/mo excl. VAT | Hourly billing, 20 TB traffic; frequent EU stock shortages | Best paid EU |
| **OVHcloud VPS-1** | 2 vCPU `x86_64`, 4 GB RAM, 40 GB NVMe, DE/FR | ~€4.20–€4.60/mo excl. VAT | Flat rate, unmetered traffic | Best fallback |
| **Netcup VPS 500 G12** | 2 vCPU AMD, 4 GB DDR5, 128 GB NVMe | ~€5.91/mo incl. VAT | 1–24 mo contract; no hourly billing | Best storage/€ |
| **Oracle Free Tier** | Up to 2 OCPU / 12 GB ARM | €0 | ARM64, frequent out-of-capacity & idle reclaim | Unreliable |

> [!tip] Recommended pick (with your Google AI Pro credit)
> **GCP `e2-micro`** in **`us-central1`** with **Ubuntu 24.04 LTS (`x86_64`)** and **30 GB Standard Persistent Disk** — `setup.sh` auto-adds a 2 GB `/swapfile` so it runs cleanly at **\$0/mo net** under your `68,06 kr./mo` credit (billing account `01BBFD-...`). If it ever feels tight, resizing to `e2-small` (~40 kr./mo net) takes 30 seconds.

## Power Commands Cheat Sheet

No checkboxes needed — just type or dictate **`@agent ...`** on its own line in **any note** and stop typing for ~8 seconds.

- **Ask / edit / draft in ANY note (auto-fires after ~8s pause):**
  - `@agent summarize these notes into 3 bullet points`
  - `- @agent draft a Danish reply in Gmail asking about workshop hours`
  - `@agent add a solo calendar event Friday 14:00 check oak boards`
- **Deep research & web / URL / PDF summaries (`high` effort, `15m` timeout):**
  - `@agent research: best joinery for an oak coffee table apron`
  - `@agent deep: summarize https://... into a linked note`
- **Drafting without firing / optional checkboxes:**
  - `- [ ] @agent ...` stays paused as a draft until you check it off (ignored by `vault_ops.py tasks`).
  - `- [x] @agent ...` fires immediately (~2.5s debounce).
- **Triage Inbox & Scratchpad (in [[Home]]):**
  - `- [x] Triage to Agent` → daemon runs `triage`, stamps `· *last: HH:MM ✓*` (or `· *failed HH:MM*`).
- **Status lifecycle on `@agent` lines:**
  - Claimed: `· *Working…*`
  - Success: `· *done HH:MM ✓*` (keeps `[x]` if you used a checkbox)
  - Failure: `· *failed HH:MM*` (unchecks `[ ]` if you used a checkbox so you can tap to retry)
- **Automatic model routing & fallback:** Routine VPS runs use **Gemini Helium** (`low` → `gemini-helium-medium`, `medium` → `gemini-helium-high`) while `high` (`@agent deep:` / `research:`) uses **Gemini Neon** (`gemini-4-neon-high`), automatically failing over to **Claude Sonnet 5.5** (`low` / `medium` / `high`) whenever Gemini 5h/weekly quota drops below `25%` (tunable via `OBSIDIAN_BRAIN_FALLBACK_THRESHOLD` / `OBSIDIAN_BRAIN_MODEL` in `~/.config/obsidian-brain/env`).

## Quick Deploy Checklist

### GCP Console Create Settings (`e2-micro` — \$0/mo net)

- **Billing:** Tick **Always use this billing account** (`01BBFD-...`) so your `68,06 kr./mo` credit auto-applies every month, and set a **Billing Budget Alert at `65 kr.`**
- **Name & Region:** `obsidian-brain` in **`us-central1`** (Iowa, e.g. `us-central1-a`) — Always Free eligible.
- **Machine type:** **`e2-micro`** (2 shared vCPU, 1 GB RAM; `setup.sh` auto-adds 2 GB swap) — or **`e2-small`** (2 GB RAM, ~40 kr./mo net).
- **Boot disk:** **Ubuntu 24.04 LTS (`x86_64`)**, **30 GB Standard Persistent Disk** *(do NOT choose Balanced or SSD!)*.
- **Firewall:** Leave **Allow HTTP/HTTPS traffic** unchecked (no public web ports needed — SSH / tunnel only).

### Bootstrap & Connect

1. **Connect to the VM:** Click **SSH** in GCP Console (or run `gcloud compute ssh obsidian-brain --zone us-central1-a` on Mac).
2. **Download & run bootstrap** *(push your latest local repo commits first so `.scripts/vps/` is on GitHub)*:
   ```bash
   git clone --depth 1 https://github.com/Chriswood12/Obsidian.git /tmp/obsidian-kit
   bash /tmp/obsidian-kit/.scripts/vps/setup.sh
   rm -rf /tmp/obsidian-kit
   ```
3. **What `setup.sh` does safely:**
   - Auto-creates a 2 GB `/swapfile` (`vm.swappiness=20`) when total RAM is `< 2 GB`.
   - Installs Node 22 LTS, `python3`, `inotify-tools`, `obsidian-headless`, and `agy`.
   - Pulls your live vault from Obsidian Sync in **`pull-only` mode first** and checks `NOW.md` & `INDEX.md`.
   - Attaches `.git` (`--no-checkout`) and checks out **only** `.agents`, `.scripts`, and `.gitignore` — never overwriting live synced notes.
   - Switches `ob sync` to `bidirectional` and enables all `systemd --user` services & timers.
4. **One-time Google Workspace OAuth (Gmail, Calendar, Drive, Docs):**
   - From Mac: `gcloud compute ssh obsidian-brain --zone us-central1-a -- -L 4400:localhost:4400` *(or `ssh -L 4400:localhost:4400 <user>@<vps-ip>`)*
   - On VPS: `agy --hub`
   - Open `http://localhost:4400` on Mac and connect Google in Plugins Manager (`gcalendar`, `gmail`, `gdrive`, `gdocs`), then `Ctrl+C`.
5. **Optional Pixel push notifications:** Edit `~/.config/obsidian-brain/env` to add `NTFY_TOPIC` and restart `obsidian-brain.service`.
6. **Test from Pixel:** Type `@agent say hi` in any note (waits ~8s, no checkbox needed) and confirm `· *done HH:MM ✓*` appears.
7. **Retire old Mac watcher:** On your Mac, run `.scripts/vps/retire_mac_watcher.sh` (backs up the plist to `.bak`).

## Scheduled Timers (`Europe/Copenhagen`)

| Time | Service | Action |
| :--- | :--- | :--- |
| `*/2 min` | `obsidian-gtasks-inbox.timer` | Poll Google Tasks `Obsidian Inbox` → `Inbox/` & check off (zero AI tokens) |
| `*/15 min` | `obsidian-audiobooks.timer` | Scrape & cache `status: to-read` books in `Notes/Books/` → TorBox (zero AI tokens) |
| `06:50, 20:25` | `obsidian-watchlist.timer` | Sync Stremio library → [[Watchlist]] (zero AI tokens) |
| `07:00` | `obsidian-morning.timer` | Morning Briefing → [[Home]], today's `Daily/` note, optional `ntfy` push |
| `07:15` | `obsidian-health.timer` | Sync Google Drive `Health Connect.zip` → [[Health Metrics Log]] |
| `07:20` | `obsidian-hevy-overload.timer` | Compute double-progression targets → [[Progressive Overload Plan]] & update Hevy routine (if `HEVY_API_KEY` set) |
| `Sun 19:00` | `obsidian-weekly-review.timer` | Weekly review digest → `Daily/Weekly/YYYY-Www.md` (zero AI tokens) |
| `20:30` | `obsidian-evening-triage.timer` | Runs `triage` if `Inbox/` or Scratchpad has items **or** folds completed `@agent` threads (`>= 30 min` old) in `Notes/` |
| `23:30` | `obsidian-git-backup.timer` | Validates vault & pushes clean backup commit to GitHub |

## Ops & Troubleshooting

```bash
# Live status of daemons and timers
systemctl --user status obsidian-sync obsidian-brain
systemctl --user list-timers 'obsidian-*'

# Tail logs
journalctl --user -u obsidian-brain -f
journalctl --user -u obsidian-sync -f

# Restart a service
systemctl --user restart obsidian-brain

# Dry-run trigger detection
python3 ~/vault/.scripts/vault_ops.py triggers --json
```

Related: [[AGENTS]] · [[INDEX]] · [[Home]]
