# Vault Setup Guide

Your Obsidian Second Brain combines **calm mobile-first reading**, **Integrated Task Manager + Tasks**, **Templater Study Workflows**, **3-Tier ACE Maps of Content**, and **Obsidian Bases** across Mac and Pixel.

---

## Vault Structure (PARA + ACE)

| Folder / File | Purpose |
| --- | --- |
| [[Home]] | Minimal calm dashboard: Today's schedule & priorities, upcoming deadlines, active projects, and 8 live spaces |
| [[Categories/Home MOC\|Categories/Home MOC]] | Tier 1 **Atlas** entry point linking Topic MOCs, ACE lenses, Study Hubs, and `.base` views |
| [[Courses/University Dashboard\|Courses/]] | Course hubs, lectures, Feynman concepts, term prep guides, and spaced repetition (`Year/Course/Topics` & `Terms`) |
| [[References/README\|References/]] | External entities, media, people, places, and podcasts named after title (1–7 rating scale) |
| [[Clippings/README\|Clippings/]] | Externally authored articles & web clips distilled with CODE 4-layer Progressive Summarization |
| [[00 Inbox/README\|00 Inbox/]] | Quick capture landing zone with one-tap capture button, live queue, and [[00 Inbox/Tasks Inbox\|Tasks Inbox]] |
| [[01 Projects/README\|01 Projects/]] | Live project hub (`tags: [project]`, Integrated Task Manager hubs with H2 sections) |
| [[02 Areas/README\|02 Areas/]] | Live topic hubs (`Studie - Teknologi`, `Health & Physio`, `Second Brain & Systems`) |
| [[03 Resources/README\|03 Resources/]] | Live resource index plus [[03 Resources/Bookshelf\|Bookshelf]], [[03 Resources/Cinema\|Cinema]], [[03 Resources/Stoic Quotes\|Stoic Quotes]], and [[03 Resources/Health Metrics Log\|Health Metrics Log]] |
| [[04 Archive/README\|04 Archive/]] | Compact index of completed projects and archived captures |
| [[Daily/README\|Daily/]] | Chronological daily log (`YYYY-MM-DD.md`) with `task-query` dashboards and Morning Briefings |
| [[Reviews/README\|Reviews/]] | Pending approval queue, inbox triage reports, and 5-step Weekly Sweep logs |
| [[Templates/README\|Templates/]] | Core templates (`Daily Note`, `Atomic Note`, `Fractal Note`, `Project`, `Reference`, `Clipping`, `Book`, `Show or Movie`, `Weekly Review`) & `Templates/Study/` |
| `_templater_scripts/` | Central JavaScript config & helpers (`universityConfig.js`, `getUniversityContext.js`, `universityNoteUtils.js`) |
| `Attachments/` | Default folder for images, PDFs, audio, and video attachments |
| [[AGENTS]] | Operating specification, dual task syntax, readability rules, and Weekly Sweep routines |

---

## Installed & Pre-Configured

- **Theme & CSS Snippets**
  - **AnuPpuccin** (`v1.5.1`) in `.obsidian/themes/AnuPpuccin/`
  - `.obsidian/snippets/calm-reading.css` (mirrored from `Templates/Styles/calm-reading.css`) — 720px reading measure, softer spacing, subtle metadata pills, clean tables, and live hub cards
  - `.obsidian/snippets/launchpad-komorebi.css` (mirrored from `Templates/Styles/launchpad-komorebi.css`) — Minimal calm 2-column layout for [[Home]] (mobile-first on Pixel)
  - `.obsidian/snippets/media-shelves.css` (mirrored from `Templates/Styles/media-shelves.css`) — 3D hardcover book spines and 35mm cinema strips on [[03 Resources/Bookshelf|Bookshelf]] and [[03 Resources/Cinema|Cinema]]
  - `.obsidian/graph.json` — Color-coded Graph View groups across PARA, `References/`, `Clippings/`, `Courses/`, and `Categories/` with `hideUnresolved: false`
- **Core Settings & Plugins**
  - `.obsidian/app.json` → Attachments saved to `Attachments/`, shortest `[[wikilinks]]` enabled
  - `.obsidian/daily-notes.json` → Folder: `Daily`, Template: `Templates/Daily Note`, Format: `YYYY-MM-DD`
  - `.obsidian/zk-prefixer.json` → Unique Note Creator (`YYYY-MM-DD HHmm` fractal capture in Vault Root via `Templates/Fractal Note`)
  - `.obsidian/templates.json` → Folder: `Templates`, Date: `YYYY-MM-DD`, Time: `HH:mm`
  - `.obsidian/types.json` → Standardized Date, Number (`rating`, `priority`), Text, and List (`author`, `concepts`, `aliases`) property types
  - Core **Bases** & **Random Note** enabled for [[03 Resources/Books.base|Books.base]], [[03 Resources/Shows & Movies.base|Shows & Movies.base]], [[Categories/Courses & Tasks.base|Courses & Tasks.base]], [[Categories/References.base|References.base]], and [[Categories/Active Efforts.base|Active Efforts.base]]
- **Community Plugins (`.obsidian/plugins/` & `.obsidian/community-plugins.json`)**
  - **Integrated Task Manager** (`integrated-task-manager`) — Markdown-native Inbox (`00 Inbox/Tasks Inbox.md`), Today, Upcoming, Projects (`01 Projects`, H2 sections), Calendar, Kanban, Gantt, and live `task-query` blocks
  - **Tasks** (`obsidian-tasks-plugin`) — Configured to `taskFormat: "dataview"` (`.obsidian/plugins/obsidian-tasks-plugin/data.json`) with custom `[ ]`, `[/]`, `[?]`, `[x]`, `[-]` statuses so `[due:: YYYY-MM-DD]` and `[completion:: YYYY-MM-DD]` sync cleanly
  - **Dataview** (`dataview`) — Powers interactive widgets on [[Home]], hub READMEs, [[Courses/University Dashboard|University Dashboard]], and [[Courses/Year 1/Teknologi/Teknologi Hub|Teknologi Hub]]
  - **Templater** (`templater-obsidian`) — Configured with `templates_folder: Templates` and `user_scripts_folder: _templater_scripts`
  - **Smart Connections**, **Style Settings**, **Homepage**, **Iconic**, **Media DB**, **Fit**, and **Git**
- **Git & Sync Hygiene**
  - `.gitignore` excludes `.obsidian/workspace.json`, `.obsidian/workspace-mobile.json`, `.obsidian/cache`, `.obsidian/plugins/fit/data.json`, `.smart-env/`, `.trash/`, `.DS_Store`, and `Thumbs.db`.

---

## Quick Tips on Mac & Pixel

1. **Pixel Fit Sync Note:** Because Fit skips `.obsidian/`, [[Home]] and every hub note auto-load the synced CSS stylesheets directly from `Templates/Styles/`. On Pixel, if you use Obsidian's **Tasks** modal directly, keep **Settings → Tasks → Task format** on **Dataview** so due dates stay consistent with your Mac and automated briefings.
2. **Dual Task Management:** Check off tasks directly inside [[Home]], [[01 Projects/README|Projects]], [[Reviews/README|Reviews]], or any [[02 Areas/README|Area]] dashboard — or open **Integrated Task Manager** in the sidebar / run **Toggle task mode** inside any `#project` note for Kanban, Calendar, and Gantt views.
3. **Study Workflow (`Courses/`):** Run **Templater: Open Insert Template modal** (`Alt/Opt + E`) and pick `Templates/Study/Lecture Note`, `Concept Note Template`, `Quick Create Concept`, `Parcial Prep Note`, or `Mark Reviewed`. Pre-configured for `Courses/` and `Teknologi` (`Year 1`).
4. **7-Point Rating Scale (`rating`):** Rate books, shows, and references using integers `1`–`7` (`7 = Perfect`, `6 = Excellent`, `5 = Good`, `4 = Passable`, `3 = Bad`, `2 = Atrocious`, `1 = Evil`).
5. **Adding Books, Shows & Movies:** Press `Cmd/Ctrl + P` → **Media DB: Open search modal**, or create a note using [[Templates/Book|Book]] / [[Templates/Show or Movie|Show or Movie]].
