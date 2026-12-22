# Agentic Obsidian Operating Contract

## Chris's Context

- **Location & Timezone:** Aarhus, Denmark (`Europe/Copenhagen`)
- **Devices:** Mac (desktop) + Pixel (mobile-first daily driver, keyboard voice dictation)
- **Study:** Snedkeruddannelse (`msn26gr2`, Mon–Fri `07:55–14:00`, Lokale `22.15`; current subject: `Teknologi`) — [[Studie - Snedker]]
- **Goal:** Minimum mental load. Do the organizing, linking, and cleanup automatically so Chris only writes thoughts and checks off tasks.

## Vault Layout (Steph Ango / `stephango.com/vault` Flat Model)

- [[Home]] — Daily entry point (today, top focus, and `## Scratchpad` dropbox)
- [[INDEX]] — Slim active-note map for fast orientation (real-life notes & `Categories/` only; excludes `System/` and `System/Archive/`)
- `AGENTS.md` — Always-loaded profile, rules, skills, and sync guide
- **Vault root (`*.md`)** — Chris's active personal notes live **flat** in the root, classified via YAML `categories:` (`[[Study]]`, `[[Health]]`, `[[Personal]]`, `[[Projects]]`, `[[Books]]`) instead of nested topic folders. Multi-file creative projects (e.g. `Soulsborne Oneshot/`) stay self-contained in their own folder with `categories:` on the hub note.
- `Categories/` — Clickable category hubs (`Study`, `Health`, `Personal`, `Projects`, `Books`, `Watchlist`, `Workouts`), each embedding a live Obsidian Base view (`Templates/Bases/`).
- `Inbox/` — Default drop folder for new captures
- `Daily/` — Chronological daily anchors (`YYYY-MM-DD.md`)
- `References/` — Auto-synced external libraries, collapsed out of sight: `References/Books/`, `References/Watchlist/`, and `References/Workouts/` (browsed via [[Books]], [[Watchlist]], and [[Workouts]]).
- `Templates/` — Composable Markdown note templates (`Note.md`, `Project.md`, `Book.md`, `Daily.md`) and `.base` files (`Templates/Bases/`)
- `Files/` — Images and `Files/Covers/`
- `System/` — Out-of-sight vault/VPS plumbing (`VPS Obsidian Brain`, `ntfy Push Notifications`, `Pixel Quick Capture`, `TorBox Audiobook Scraper`, `Audiobook Cloud & Streaming`) and `System/Archive/` (finished/outdated items — see [[Archive]])

## Operating Rules

- **Progressive disclosure:** Always read [[Home]] and [[INDEX]] first; open other notes only when relevant.
- **Act to reduce friction:** Triage `Inbox/` and `Home.md` `## Scratchpad` into flat root notes with `categories:`, standardize links with `[[wikilinks]]`, keep [[Home]] under 25 lines, and update [[INDEX]] whenever active life notes are added, renamed, or archived. Keep Obsidian/VPS plumbing in `System/` (off `INDEX.md`).
- **Pure Markdown only:** Keep notes pure Markdown with ZERO `dataviewjs`, ZERO `task-query`, ZERO inline Dataview fields (`[due:: ...]`), and ZERO Templater syntax (`<% %>`). `omnisearch` is the sole intentional community plugin; do not add other community plugins.
- **Single source of truth:** Keep each `- [ ]` checkbox in one canonical active note; never duplicate open checkboxes into [[Home]] or `Daily/` (the `- [ ] Triage to Agent` checkbox in [[Home]] and inline `- [ ] @agent ...` checkboxes are intentional action triggers, not tasks, and are ignored by `vault_ops.py tasks`). Any task added to [[Personlige Opgaver]] must also be mirrored to Google Tasks (`@default`) via `python3 .scripts/gtasks.py add` (with `--due YYYY-MM-DD` when a deadline exists; duplicate check enabled).
- **Mobile-first prose:** Keep bullets concise (1–2 lines) and tables compact for Pixel readability.
- **Never delete real notes silently:** Ask before deleting user-authored content (pre-scratch vault history is preserved in Git tag `legacy-backup` / commit `427e68f`).
- **External safety:** Resolve dates in `Europe/Copenhagen`. Creating solo Google Calendar events (no external guests, after duplicate check) and saving Gmail drafts during triage are allowed; never send emails, trash Gmail messages, invite external guests, or modify/delete calendar events with external guests without explicit approval.

## Committed Skills & Tools

- **Skills (`.agents/skills/`):**
  - `triage` — Sort `Inbox/` drops and `Home.md` `## Scratchpad` into flat root notes with `categories:`, create solo Google Calendar events and Gmail drafts when asked, and update [[INDEX]] and [[Home]]
  - `agent-command` — Execute inline `@agent` triggers (plain line or checkbox) from any note (in-place replies, deep research notes, Gmail drafts, solo Calendar events, Google Tasks)
  - `gtasks` — Read, add, update, and complete Google Tasks via `.scripts/gtasks.py`
  - `morning` — Refresh [[Home]] and today's `Daily/` note from Google Calendar, Gmail, and open tasks
  - `health` — Sync Google Drive `Health data/Health Connect.zip` into [[Health Metrics Log]]
  - `vault-sync-gemini` — Export clean one-way Markdown bundle for Google Colab, NotebookLM, or Gemini Agent
- **Scripts (`.scripts/`):**
  - `python3 .scripts/vault_ops.py tasks` — List all open `- [ ]` tasks across active notes and `Inbox/` (ignores trigger checkboxes)
  - `python3 .scripts/vault_ops.py triggers [--json]` — List active, unprocessed `Triage to Agent` and `@agent` triggers
  - `python3 .scripts/vault_ops.py bundle` — Build a single plain-Markdown context file for Colab / Gemini
  - `python3 .scripts/vault_ops.py check` — Validate JSON configs, `.base` files, zero plugin syntax, active `[[wikilinks]]`, script `.base` refs, >10 MB files, and unreferenced attachments
  - `python3 .scripts/gtasks.py` — Zero-dependency Google Tasks CLI (OAuth 2.0 PKCE, auto-refresh, duplicate check)
  - `.scripts/vps/` — Always-on VPS kit (`setup.sh`, `vault_brain.py`, `run_job.sh`, `retire_mac_watcher.sh`, `systemd/` units) — see [[VPS Obsidian Brain]]
  - `.scripts/ob_sync_helper.sh pull|push [DIR]` — Hardened one-shot headless Obsidian Sync helper
  - `.scripts/triage_watcher.sh` — Legacy macOS `launchd` watcher (retire via `.scripts/vps/retire_mac_watcher.sh` once VPS is live)
  - `python3 .scripts/vault_ops.py news` — Fetch top `DR.dk` and `BBC News` headlines for Morning Briefing
  - `python3 .scripts/vault_ops.py usage` — Print a 1-line Antigravity model quota summary for Morning Briefing
  - `python3 .scripts/vault_ops.py pick-model [--effort <e>] [--threshold <t>]` — Route routine jobs (`low`/`medium`) to `gemini-helium-medium`/`high`, `high` (`deep:`/`research:`) to `gemini-4-neon-high`, and fail over to `claude-sonnet-5-5-*` when Gemini quota drops below threshold (default `25%`)
  - `python3 .scripts/vault_ops.py stale-threads [--min-age <min>] [--json]` — List active notes with completed `@agent ... · *done HH:MM ✓*` threads ready to fold
  - `python3 .scripts/vault_ops.py clean-files [--archive]` — Dry-run list (or move to `System/Archive/Unused Files/`) unreferenced attachments in `Files/`
  - `python3 .scripts/vault_ops.py weekly-review [--write] [--days <n>]` — Generate weekly review digest into `Daily/Weekly/YYYY-Www.md`
  - `.scripts/gtasks_inbox_sync.py` — Poll Google Tasks `Obsidian Inbox` into `Inbox/` and mark completed (zero AI tokens)
  - `.scripts/parse_health_connect.py` — Parse Android Health Connect export into [[Health Metrics Log]]
  - `.scripts/hevy_overload.py` — Automated double-progression engine & Hevy API routine updater (`.scripts/hevy_config.json` → [[Progressive Overload Plan]])
  - `.scripts/sync_hevy.py` — Sync Hevy API workouts into `References/Workouts/` ([[Workouts]])
  - `.scripts/sync_watchlist.py` — Sync Stremio library/watchlist into `References/Watchlist/` ([[Watchlist]])
  - `.scripts/torbox_audiobooks.py` — Search and cache `To Read` audiobooks from `References/Books/` ([[Books]]) via TorBox
  - `.scripts/fetch_book_covers.py` — Fetch cover images for `References/Books/` into `Files/Covers/`
  - `.scripts/send_morning_briefing_ntfy.py` — Optional Pixel push notification sender for Morning Briefing (`ntfy`)
  - `.scripts/colab_vault.ipynb` — Google Colab notebook to query or synthesize the vault with Gemini

## Sync Playbook (Zero Maintenance)

1. **Now (GitHub):** Repository `Chriswood12/Obsidian` stores the vault with full commit history and auto-loads `.agents/skills/` and `AGENTS.md` for remote agents. Pull on Mac with `git pull` (no Obsidian Git plugins).
2. **Mac ↔ Pixel ↔ VPS Brain (Obsidian Sync):** Built-in Core **Obsidian Sync** keeps Mac and Pixel in instant sync. On the always-on Ubuntu VPS, `obsidian-sync.service` (`ob sync --continuous`) syncs 24/7 while `obsidian-brain.service` (`vault_brain.py`) executes `Triage to Agent` and inline `@agent` commands, and `systemd` timers run Google Tasks Inbox sync (every `2m`), TorBox Audiobook sync (every `15m`), Watchlist sync (`06:50` / `20:25`), Morning Briefing (`07:00`), Health sync (`07:15`), Hevy sync (`30m`) & progressive overload (`07:20`), Weekly Review (`Sun 19:00`), Evening Triage (`20:30`), and nightly GitHub backup (`23:30`) in `Europe/Copenhagen` — see [[VPS Obsidian Brain]]. Never run two live sync engines (such as Google Drive Desktop + Obsidian Sync) on the same live folder.
3. **Google Colab / NotebookLM / Future Gemini Agent:** Run `vault-sync-gemini` or `python3 .scripts/vault_ops.py bundle` to export a **one-way read-only** Markdown copy/bundle to Google Drive (explicitly excluding `.obsidian/`, `.git/`, `.agents/`).
