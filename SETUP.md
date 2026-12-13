# Vault Setup Guide

Your Obsidian Second Brain is configured for calm daily reading, interactive task tracking, and automated briefings across Mac and Pixel.

---

## Vault Structure

| Folder / File | Purpose |
| --- | --- |
| [[Home]] | Minimal calm dashboard: Today's schedule & priorities, upcoming deadlines, active projects, and live spaces |
| [[00 Inbox/README\|00 Inbox/]] | Quick capture landing zone with a one-tap capture button and live queue |
| [[01 Projects/README\|01 Projects/]] | Live project hub showing active goals and next actions (`status: active`) |
| [[02 Areas/README\|02 Areas/]] | Live topic hubs (`Studie - Teknologi`, `Health & Physio`, `Second Brain & Systems`) |
| [[03 Resources/README\|03 Resources/]] | Live resource index plus [[03 Resources/Bookshelf\|Bookshelf]], [[03 Resources/Cinema\|Cinema]], [[03 Resources/Stoic Quotes\|Stoic Quotes]], and [[03 Resources/Health Metrics Log\|Health Metrics Log]] |
| [[04 Archive/README\|04 Archive/]] | Compact index of completed projects and archived captures |
| [[Daily/README\|Daily/]] | Chronological daily log (`YYYY-MM-DD.md`) with Today shortcut |
| [[Reviews/README\|Reviews/]] | Pending approval queue, weekly reviews, and inbox triage reports |
| [[Templates/README\|Templates/]] | Reusable note templates (`Daily Note`, `Project`, `Resource`, `Book`, `Show or Movie`, `Weekly Review`) |
| [[AGENTS]] | Operating rules, Dataview task syntax, and calm formatting guidelines |

---

## Installed & Pre-Configured

- **Theme & CSS Snippets**
  - **AnuPpuccin** (`v1.5.1`) in `.obsidian/themes/AnuPpuccin/`
  - `.obsidian/snippets/calm-reading.css` (mirrored from `Templates/Styles/calm-reading.css`) — 720px reading measure, softer spacing, subtle metadata pills, clean tables, and live hub cards
  - `.obsidian/snippets/launchpad-komorebi.css` (mirrored from `Templates/Styles/launchpad-komorebi.css`) — Minimal calm 2-column layout for [[Home]] (mobile-first on Pixel)
  - `.obsidian/snippets/media-shelves.css` (mirrored from `Templates/Styles/media-shelves.css`) — 3D hardcover book spines and 35mm cinema strips on [[03 Resources/Bookshelf|Bookshelf]] and [[03 Resources/Cinema|Cinema]]
- **Core Settings**
  - `.obsidian/daily-notes.json` → Folder: `Daily`, Template: `Templates/Daily Note`, Format: `YYYY-MM-DD`
  - `.obsidian/templates.json` → Folder: `Templates`, Date: `YYYY-MM-DD`, Time: `HH:mm`
  - Core **Bases** enabled for [[03 Resources/Books.base|Books.base]] and [[03 Resources/Shows & Movies.base|Shows & Movies.base]]
- **Community Plugins** (`.obsidian/plugins/` & `.obsidian/community-plugins.json`)
  - **Dataview** (`dataview`) — Powers interactive widgets on [[Home]], [[01 Projects/README|Projects]], [[02 Areas/README|Areas]], [[Reviews/README|Reviews]], and [[Daily/README|Daily]]
  - **Tasks** (`obsidian-tasks-plugin`) — Pre-configured to `taskFormat: "dataview"` (`.obsidian/plugins/obsidian-tasks-plugin/data.json`) so `[due:: YYYY-MM-DD]` and `[completion:: YYYY-MM-DD]` sync cleanly
  - **Templater**, **Smart Connections**, **Style Settings**, **Homepage**, **Iconic**, **Media DB**, **Fit**, and **Obsidian Git**
- **Git & Sync Hygiene**
  - `.gitignore` excludes `.obsidian/workspace.json`, `.obsidian/workspace-mobile.json`, `.obsidian/cache`, `.obsidian/plugins/fit/data.json`, `.smart-env/`, `.trash/`, `.DS_Store`, and `Thumbs.db`.

---

## Quick Tips on Mac & Pixel

1. **Pixel Fit Sync Note:** Because Fit skips `.obsidian/`, [[Home]] and every hub note auto-load the synced CSS stylesheets directly from `Templates/Styles/`. On Pixel, if you use Obsidian's **Tasks** modal directly, make sure **Settings → Tasks → Task format** is set to **Dataview** so due dates stay consistent with your Mac and automated briefings.
2. **Checking Off Tasks Anywhere:** You can check off tasks directly inside [[Home]], [[01 Projects/README|Projects]], [[Reviews/README|Reviews]], or any [[02 Areas/README|Area]] dashboard — it updates the source markdown file and stamps `[completion:: YYYY-MM-DD]` automatically.
3. **Adding Books, Shows & Movies:** Press `Cmd/Ctrl + P` → **Media DB: Open search modal**, or create a note using [[Templates/Book|Book]] / [[Templates/Show or Movie|Show or Movie]].
