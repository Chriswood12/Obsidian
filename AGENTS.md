# Agentic Obsidian Operating Contract

## Chris's Context

- **Location & Timezone:** Aarhus, Denmark (`Europe/Copenhagen`)
- **Devices:** Mac (desktop) + Pixel (mobile-first daily driver, keyboard voice dictation)
- **Study:** Snedkeruddannelse (`msn26gr2`, Mon–Fri `07:55–14:00`, Lokale `22.15`; current subject: `Teknologi`) — [[Studie - Snedker]]
- **Goal:** Minimum mental load. Do the organizing, linking, and cleanup automatically so Chris only writes thoughts and checks off tasks.

## Vault Layout

- [[NOW]] — Daily entry point (today, top focus, and `## Scratchpad` dropbox)
- [[INDEX]] — Maintained 1-line map of all active and reference notes
- `AGENTS.md` — Always-loaded profile, rules, skills, and sync guide
- `Inbox/` — Default drop folder for new captures
- `Daily/` — Chronological daily notes (`YYYY-MM-DD.md`)
- `Notes/` — Permanent notes sorted into `Study/`, `Health/`, `Projects/`, `Personal/`, `Reference/`, and `Books/` (`Books.base`)
- `Files/` — Images and `Files/Covers/`
- `Templates/` — Pure-Markdown note templates

## Operating Rules

- **Progressive disclosure:** Always read [[NOW]] and [[INDEX]] first; open files in `Notes/` only when relevant.
- **Act to reduce friction:** Triage `Inbox/` and `NOW.md` `## Scratchpad`, standardize links with `[[wikilinks]]`, keep [[NOW]] under 25 lines, and update [[INDEX]] whenever notes are added, renamed, or finished.
- **Pure Markdown only:** Keep notes pure Markdown with ZERO `dataviewjs`, ZERO `task-query`, ZERO inline Dataview fields (`[due:: ...]`), and ZERO Templater syntax (`<% %>`). `omnisearch` is the sole intentional community plugin; do not add other community plugins.
- **Single source of truth:** Keep each `- [ ]` checkbox in one canonical note inside `Notes/`; never duplicate open checkboxes into [[NOW]] or `Daily/` (the `- [ ] Triage to Agent` checkbox in [[NOW]] and inline `- [ ] @agent ...` checkboxes are intentional action triggers, not tasks, and are ignored by `vault_ops.py tasks`). Any task added to [[Personlige Opgaver]] must also be mirrored to Google Tasks (`@default`) via `python3 .scripts/gtasks.py add` (with `--due YYYY-MM-DD` when a deadline exists; duplicate check enabled).
- **Mobile-first prose:** Keep bullets concise (1–2 lines) and tables compact for Pixel readability.
- **Never delete real notes silently:** Ask before deleting user-authored content (pre-scratch vault history is preserved in Git tag `legacy-backup` / commit `427e68f`).
- **External safety:** Resolve dates in `Europe/Copenhagen`. Creating solo Google Calendar events (no external guests, after duplicate check) and saving Gmail drafts during triage are allowed; never send emails, trash Gmail messages, invite external guests, or modify/delete calendar events with external guests without explicit user approval.

## Committed Skills & Tools

- **Skills (`.agents/skills/`):**
  - `triage` — Sort `Inbox/` drops and `NOW.md` `## Scratchpad` into `Notes/`, create solo Google Calendar events and Gmail drafts when asked, and update [[INDEX]] and [[NOW]]
  - `agent-command` — Execute inline `@agent` triggers (plain line or checkbox) from any note (in-place replies, deep research notes, Gmail drafts, solo Calendar events, Google Tasks)
  - `gtasks` — Read, add, update, and complete Google Tasks via `.scripts/gtasks.py`
  - `morning` — Refresh [[NOW]] and today's `Daily/` note from Google Calendar, Gmail, and open tasks
  - `health` — Sync Google Drive `Health data/Health Connect.zip` into [[Health Metrics Log]]
  - `vault-sync-gemini` — Export clean one-way Markdown bundle for Google Colab, NotebookLM, or Gemini Agent
- **Scripts (`.scripts/`):**
  - `python3 .scripts/vault_ops.py tasks` — List all open `- [ ]` tasks across `Notes/` and `Inbox/` (ignores trigger checkboxes)
  - `python3 .scripts/vault_ops.py triggers [--json]` — List active, unprocessed `Triage to Agent` and `@agent` triggers
  - `python3 .scripts/vault_ops.py bundle` — Build a single plain-Markdown context file for Colab / Gemini
  - `python3 .scripts/vault_ops.py check` — Validate JSON configs, `.base` files, zero plugin syntax, and all `[[wikilinks]]`
  - `python3 .scripts/gtasks.py` — Zero-dependency Google Tasks CLI (OAuth 2.0 PKCE, auto-refresh, duplicate check)
  - `.scripts/vps/` — Always-on VPS kit (`setup.sh`, `vault_brain.py`, `run_job.sh`, `retire_mac_watcher.sh`, `systemd/` units) — see [[VPS Obsidian Brain]]
  - `.scripts/ob_sync_helper.sh pull|push [DIR]` — Hardened one-shot headless Obsidian Sync helper
  - `.scripts/triage_watcher.sh` — Legacy macOS `launchd` watcher (retire via `.scripts/vps/retire_mac_watcher.sh` once VPS is live)
  - `python3 .scripts/vault_ops.py news` — Fetch top `DR.dk` and `BBC News` headlines for Morning Briefing
  - `python3 .scripts/vault_ops.py usage` — Print a 1-line Antigravity model quota summary for Morning Briefing
  - `python3 .scripts/vault_ops.py pick-model [--effort <e>] [--threshold <t>]` — Pick `claude-sonnet-5-5-*` fallback when Gemini quota drops below threshold (default `25%`)
  - `python3 .scripts/vault_ops.py stale-threads [--min-age <min>] [--json]` — List `Notes/` files with completed `@agent ... · *done HH:MM ✓*` threads ready to fold
  - `.scripts/parse_health_connect.py` — Parse Android Health Connect export into [[Health Metrics Log]]
  - `.scripts/colab_vault.ipynb` — Google Colab notebook to query or synthesize the vault with Gemini

## Sync Playbook (Zero Maintenance)

1. **Now (GitHub):** Repository `Chriswood12/Obsidian` stores the vault with full commit history and auto-loads `.agents/skills/` and `AGENTS.md` for remote agents. Pull on Mac with `git pull` (no Obsidian Git plugins).
2. **Mac ↔ Pixel ↔ VPS Brain (Obsidian Sync):** Built-in Core **Obsidian Sync** keeps Mac and Pixel in instant sync. On the always-on Ubuntu VPS, `obsidian-sync.service` (`ob sync --continuous`) syncs 24/7 while `obsidian-brain.service` (`vault_brain.py`) executes `Triage to Agent` and inline `@agent` commands, and `systemd` timers run Morning Briefing (`07:00`), Health sync (`07:15`), Evening Triage (`20:30`), and nightly GitHub backup (`23:30`) in `Europe/Copenhagen` — see [[VPS Obsidian Brain]]. Never run two live sync engines (such as Google Drive Desktop + Obsidian Sync) on the same live folder.
3. **Google Colab / NotebookLM / Future Gemini Agent:** Run `vault-sync-gemini` or `python3 .scripts/vault_ops.py bundle` to export a **one-way read-only** Markdown copy/bundle to Google Drive (explicitly excluding `.obsidian/`, `.git/`, `.agents/`).
