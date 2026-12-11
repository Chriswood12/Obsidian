---
tags:
  - resource
  - obsidian
  - ui
created: 2026-12-11
status: draft
---

# Obsidian UI Improvements Research

## Source

- Researched for [[Improve Second Brain]] (`@agent reasearch ui improvements for obsidian`), audited against your active setup: `AnuPpuccin` theme, `Style Settings`, `Iconic`, `Homepage`, `Dataview`, `Tasks`, `Media DB`, and custom CSS snippets (`launchpad-komorebi.css`, `media-shelves.css`).

## Key Takeaways

- Your vault already has a cohesive dashboard ([[Home]]), 3D book gallery ([[03 Resources/Bookshelf|Bookshelf]]), and film-strip watchlist ([[03 Resources/Cinema|Cinema]]).
- The highest-ROI UI upgrades require **zero redesign**: configure your already-installed `Style Settings` and `Iconic` plugins, tune Android/Pixel bottom navigation & toolbar shortcuts, and optionally add **Commander**, **Calendar**, and **Omnisearch**.

## Notes

### 1. Immediate Wins With Plugins You Already Have
- **Configure `AnuPpuccin` via `Style Settings`** *(installed, currently unconfigured)*:
  - Set accent colors to match `--komo-mauve` / `--komo-peach` from `launchpad-komorebi.css` (Catppuccin Mocha for dark mode, Latte for light mode).
  - Enable **Rainbow Folders** (subtle/simple style) so `00 Inbox`, `01 Projects`, `02 Areas`, `03 Resources`, `04 Archive`, `Daily`, and `Reviews` are visually distinct at a glance.
  - Enable **AnuPpuccin Custom Checkboxes** (`Round` or `Minimal`) and **Sleek Callouts** so daily task lists and triage summaries feel crisp.
- **Set Folder & Tab Icons with `Iconic`** *(installed)*:
  - Assign Lucide icons + matching Catppuccin colors to each top-level PARA folder (`00 Inbox`, `01 Projects`, `02 Areas`, `03 Resources`, `04 Archive`, `Daily`, `Reviews`, `Templates`) and pinned tabs ([[Home]], [[03 Resources/Bookshelf|Bookshelf]], [[03 Resources/Cinema|Cinema]]).
- **Reduce Sidebar Noise:**
  - Keep `Templates/` and `04 Archive/` collapsed by default and tighten file-tree row spacing in `Style Settings` so active projects and daily notes stay front-and-center.

### 2. Best New UI Plugins to Consider (Curated Shortlist)
- **Commander:** Pin one-click action buttons to the desktop title bar, status bar, ribbon, or mobile toolbar (e.g., *Open Home*, *Today's Daily Note*, *New Inbox Note*, *Toggle Reading View*).
- **Calendar:** Adds a compact month grid to the right sidebar for one-click navigation across [[Daily/README|Daily]] notes (`YYYY-MM-DD`).
- **Omnisearch:** Replaces the plain sidebar search with a fast fuzzy-search popup (`Cmd+O`-style modal) showing highlighted note previews.
- **Note Toolbar:** Adds clean context-aware action bars at the top of notes by folder (e.g., *Prev/Next Day* on `Daily/`, *Open Area* on `01 Projects/`, *Open Bookshelf* on `03 Resources/Books/`).
- **Notebook Navigator** *(optional desktop upgrade)*: Replaces the classic file tree with an Apple Notes / Bear-style split folder + note card preview list (test on Pixel before adopting permanently so mobile stays snappy).

### 3. Pixel / Android Mobile UI Polish
- **Customize Mobile Navigation & Editing Toolbar:** In Obsidian Mobile (`Settings → Interface → Navigation` and `Toolbar`), put **Home**, **Today's Daily Note**, **Quick/Voice Capture**, and **Command Palette** on the bottom navigation bar so single-handed Pixel usage takes 1 tap.
- **Swipeable Tabs & Quick Capture:** On newer Obsidian Android releases, swipe along the bottom bar to switch tabs and use the primary `+` button for direct voice/quick note capture into [[00 Inbox/README|00 Inbox]].
- **Daily Note Polish:** Add a lightweight CSS snippet or callout formatting for `## Top Priorities` and `## End-of-Day Reflection` inside [[Templates/Daily Note|Daily Note]] so daily notes share the same calm Komorebi visual feel as [[Home]].

### 4. Recommended Rollout Order
1. Configure `AnuPpuccin` in **Style Settings** (5 min, zero new plugins).
2. Add PARA folder + pinned tab icons in **Iconic** (5 min, already installed).
3. Customize Obsidian Mobile's bottom bar & editing toolbar on Pixel.
4. Install **Commander**, **Calendar**, and **Omnisearch** for daily navigation speed.

## Related Notes

- [[Improve Second Brain]]
- [[Second Brain & Systems]]
- [[03 Resources/Vault Automation Ideas|Vault Automation Ideas]]
- [[Home]]
- [[03 Resources/Bookshelf|Bookshelf]]
- [[03 Resources/Cinema|Cinema]]

---
Back to [[Home]] · [[03 Resources/README|03 Resources]]
