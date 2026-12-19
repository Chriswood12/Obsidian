# Agentic Obsidian Operating Contract

## Chris's Context

- **Location & Timezone:** Aarhus, Denmark (`Europe/Copenhagen`)
- **Devices:** Mac (desktop) + Pixel (mobile-first daily driver, keyboard voice dictation)
- **Study:** `Teknologi` (`msn26gr2`, Mon–Fri `07:55–14:00`, Lokale `22.15`) — [[Studie - Teknologi]]
- **Goal:** Minimum mental load. Do the organizing, linking, and cleanup automatically so Chris only writes thoughts and checks off tasks.

## Vault Layout

- [[NOW]] — Daily entry point (today, top focus, and `## Scratchpad` dropbox)
- [[INDEX]] — Maintained 1-line map of all active and reference notes
- `AGENTS.md` — Always-loaded profile, rules, skills, and sync guide
- `Inbox/` — Default drop folder for new captures
- `Daily/` — Chronological daily notes (`YYYY-MM-DD.md`)
- `Notes/` — All permanent notes flat in one folder + `Notes/Books/` (`Books.base`)
- `Files/` — Images and `Files/Covers/`
- `Templates/` — Pure-Markdown note templates

## Operating Rules

- **Progressive disclosure:** Always read [[NOW]] and [[INDEX]] first; open files in `Notes/` only when relevant.
- **Act to reduce friction:** Triage `Inbox/` and `NOW.md` `## Scratchpad`, standardize links with `[[wikilinks]]`, keep [[NOW]] under 25 lines, and update [[INDEX]] whenever notes are added, renamed, or finished.
- **Pure Markdown only:** Keep notes pure Markdown with ZERO `dataviewjs`, ZERO `task-query`, ZERO inline Dataview fields (`[due:: ...]`), and ZERO Templater syntax (`<% %>`). `omnisearch` is the sole intentional community plugin; do not add other community plugins.
- **Single source of truth:** Keep each `- [ ]` checkbox in one canonical note inside `Notes/`; never duplicate open checkboxes into [[NOW]] or `Daily/`.
- **Mobile-first prose:** Keep bullets concise (1–2 lines) and tables compact for Pixel readability.
- **Never delete real notes silently:** Ask before deleting user-authored content (pre-scratch vault history is preserved in Git tag `legacy-backup` / commit `427e68f`).
- **External safety:** Resolve dates in `Europe/Copenhagen`. Never send emails, trash Gmail messages, or modify calendar events with external guests without explicit user approval.

## Committed Skills & Tools

- **Skills (`.agents/skills/`):**
  - `triage` — Sort `Inbox/` drops and `NOW.md` `## Scratchpad` into `Notes/`, update [[INDEX]] and [[NOW]]
  - `morning` — Refresh [[NOW]] and today's `Daily/` note from Google Calendar, Gmail, and open tasks
  - `health` — Sync Google Drive `Health data/Health Connect.zip` into [[Health Metrics Log]]
  - `vault-sync-gemini` — Export clean one-way Markdown bundle for Google Colab, NotebookLM, or Gemini Agent
- **Scripts (`.scripts/`):**
  - `python3 .scripts/vault_ops.py tasks` — List all open `- [ ]` tasks across `Notes/` and `Inbox/`
  - `python3 .scripts/vault_ops.py bundle` — Build a single plain-Markdown context file for Colab / Gemini
  - `python3 .scripts/vault_ops.py check` — Validate JSON configs, `.base` files, zero plugin syntax, and all `[[wikilinks]]`
  - `.scripts/ob_sync_helper.sh pull|push [DIR]` — Pull/push live Obsidian Sync vault (`obsidian-headless`) without needing Mac online
  - `python3 .scripts/vault_ops.py news` — Fetch top `DR.dk` and `BBC News` headlines for Morning Briefing
  - `.scripts/parse_health_connect.py` — Parse Android Health Connect export into [[Health Metrics Log]]
  - `.scripts/colab_vault.ipynb` — Google Colab notebook to query or synthesize the vault with Gemini

## Sync Playbook (Zero Maintenance)

1. **Now (GitHub):** Repository `Chriswood12/Obsidian` stores the vault with full commit history and auto-loads `.agents/skills/` and `AGENTS.md` for remote agents. Pull on Mac with `git pull` (no Obsidian Git plugins).
2. **Mac ↔ Pixel ↔ Cloud Agent (Obsidian Sync):** Built-in Core **Obsidian Sync** keeps Mac and Pixel in instant sync. Cloud scheduled runs (07:00 & 20:00 `Europe/Copenhagen`) use `.scripts/ob_sync_helper.sh` (`obsidian-headless`) to pull (`pull-only`) and push directly with Obsidian Sync even when the Mac is off. Never run two live sync engines (such as Google Drive Desktop + Obsidian Sync) on the same live folder.
3. **Google Colab / NotebookLM / Future Gemini Agent:** Run `vault-sync-gemini` or `python3 .scripts/vault_ops.py bundle` to export a **one-way read-only** Markdown copy/bundle to Google Drive (explicitly excluding `.obsidian/`, `.git/`, `.agents/`).
