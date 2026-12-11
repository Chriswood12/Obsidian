# Vault Setup Guide

Your Obsidian Second Brain foundation and **Komorebi Stoic Launchpad** are ready. This note summarizes what is installed, how the new visual shelves and widgets work, and the quick tips to get the most out of them on your Mac and Pixel.

---

## Vault Structure

| Folder / File                          | Purpose                                                                                             |
| -------------------------------------- | --------------------------------------------------------------------------------------------------- |
| [[Home]]                               | Komorebi Stoic Launchpad: clock, Randers weather, Stoic quote, Pomodoro, hubs, covers, and heatmap |
| [[00 Inbox/README\|00 Inbox/]]         | Quick capture landing zone (especially on mobile)                                                   |
| [[01 Projects/README\|01 Projects/]]   | Active efforts with a clear finish line (`status: active`)                                          |
| [[02 Areas/README\|02 Areas/]]         | Ongoing responsibilities, habits, and routines                                                      |
| [[03 Resources/README\|03 Resources/]] | Reference notes, [[03 Resources/Bookshelf\|Bookshelf]], [[03 Resources/Cinema\|Cinema]], and [[03 Resources/Stoic Quotes\|Stoic Quotes]] |
| [[04 Archive/README\|04 Archive/]]     | Completed projects and inactive notes                                                               |
| [[Daily/README\|Daily/]]               | Daily notes (`YYYY-MM-DD.md`)                                                                       |
| [[Reviews/README\|Reviews/]]           | AI-generated inbox triage summaries and weekly reviews                                              |
| [[Templates/README\|Templates/]]       | Reusable templates (`Daily Note`, `Project`, `Resource`, `Book`, `Show or Movie`, `Weekly Review`) |
| [[AGENTS]]                             | Strict operating rules for future AI sessions                                                       |

*(Note: An empty `Inbox/` folder from an earlier setup was left untouched to respect the non-destructive file rule.)*

---

## Installed & Pre-Configured Automatically

- **Theme & CSS Styling**
  - **AnuPpuccin** (`v1.5.1`) — Cozy dark/light theme in `.obsidian/themes/AnuPpuccin/`
  - `.obsidian/snippets/launchpad-komorebi.css` — Scoped 3-column bento layout, Pomodoro ring, 16-week heatmap, and Pixel mobile responsiveness on [[Home]]
  - `.obsidian/snippets/media-shelves.css` — Scoped 3D hardcover book spines for [[03 Resources/Bookshelf|Bookshelf]] and 35mm perforated cinema frames for [[03 Resources/Cinema|Cinema]]
  - `.obsidian/graph.json` — Color-coded Graph View groups by folder (Projects = green, Daily = blue, Reviews = mauve, Inbox = peach, Books = gold, Shows & Movies = pink)
- **Core Settings**
  - `.obsidian/daily-notes.json` → Folder: `Daily`, Template: `Templates/Daily Note`, Format: `YYYY-MM-DD`
  - `.obsidian/templates.json` → Folder: `Templates`, Date: `YYYY-MM-DD`, Time: `HH:mm`
  - Core **Bases** enabled for [[03 Resources/Books.base|Books.base]] and [[03 Resources/Shows & Movies.base|Shows & Movies.base]]
- **Community Plugins** (`.obsidian/plugins/` & `.obsidian/community-plugins.json`)
  - **Dataview** (`dataview`) — DataviewJS enabled to power all Launchpad widgets on [[Home]]
  - **Templater** (`templater-obsidian`) — Dynamic templates (`Templates/`)
  - **Tasks** (`obsidian-tasks-plugin`) — Interactive task checklist on [[Home]] and across the vault
  - **Smart Connections** (`smart-connections`) — Local AI semantic search and related-note discovery
  - **Style Settings** (`obsidian-style-settings`) — Visual toggles and accent tweaks for AnuPpuccin
  - **Homepage** (`homepage`) — Automatically opens [[Home]] in Reading View on startup
  - **Iconic** (`iconic`) — Color-coded Lucide icons on folders, hubs, and tabs
  - **Media DB** (`obsidian-media-db-plugin`) — Search books, movies, shows, anime, and games into `03 Resources/Books/` and `03 Resources/Shows & Movies/`, downloading covers to `03 Resources/Covers/`
- **Git & Sync Hygiene**
  - `.gitignore` excludes `.obsidian/workspace.json`, `.obsidian/workspace-mobile.json`, `.obsidian/cache`, `.obsidian/plugins/fit/data.json`, `.smart-env/`, `.trash/`, `.DS_Store`, and `Thumbs.db`.

---

## How to Use Your Launchpad & Shelves

1. **First Load on Mac & Pixel:** Once Git/Fit pulls these files, reload Obsidian (or turn on Community plugins if Restricted Mode was still active). **AnuPpuccin**, **Homepage**, **Iconic**, and the two CSS snippets activate automatically.
2. **Pomodoro Focus Timer:** Pick `Focus` (25m), `Break` (5m), or `Long` (15m) on [[Home]] and hit **Start**. The timer persists across tab switches and chimes softly when finished.
3. **Daily Stoic Quotes:** [[Home]] rotates a daily quote from [[03 Resources/Stoic Quotes|Stoic Quotes]] (linked back to [[03 Resources/Books/Meditations|Meditations]], [[03 Resources/Books/Letters on Ethics|Letters on Ethics]], [[03 Resources/Books/Enchiridion|Enchiridion]], and [[03 Resources/Books/Discourses|Discourses]]). Hit **🎲 Shuffle** anytime or add new quotes at the bottom of [[03 Resources/Stoic Quotes|Stoic Quotes]].
4. **Adding Books, Shows & Movies:**
   - Click **Add Media** in the Quick Launch box on [[Home]] (or press `Cmd/Ctrl + P` → **Media DB: Open search modal**).
   - For movies and TV shows via TMDB/OMDb, you can optionally paste a free TMDB/OMDb key under **Settings → Media DB** on your own device (Open Library book search works with zero keys!).
   - Or manually create a note inside `03 Resources/Books/` or `03 Resources/Shows & Movies/` using [[Templates/Book|Book]] or [[Templates/Show or Movie|Show or Movie]].
5. **Tweak Colors Anytime:** Open **Settings → Style Settings → AnuPpuccin** to try different Catppuccin flavors (`Mocha`, `Macchiato`, `Frappé`, `Latte`) or rainbow folders without breaking anything.
