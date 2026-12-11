# Vault Setup Guide

Your Obsidian Second Brain foundation is ready. This note summarizes what was created, what is pre-installed, and the few manual clicks needed inside Obsidian.

---

## Vault Structure

| Folder / File                          | Purpose                                                                   |
| -------------------------------------- | ------------------------------------------------------------------------- |
| [[Home]]                               | Central dashboard with static wikilinks and live Dataview tables          |
| [[00 Inbox/README\|00 Inbox/]]         | Quick capture landing zone (especially on mobile)                         |
| [[01 Projects/README\|01 Projects/]]   | Active efforts with a clear finish line (`status: active`)                |
| [[02 Areas/README\|02 Areas/]]         | Ongoing responsibilities, habits, and routines                            |
| [[03 Resources/README\|03 Resources/]] | Reference notes, reading highlights, and topic knowledge                  |
| [[04 Archive/README\|04 Archive/]]     | Completed projects and inactive notes                                     |
| [[Daily/README\|Daily/]]               | Daily notes (`YYYY-MM-DD.md`)                                             |
| [[Reviews/README\|Reviews/]]           | AI-generated inbox triage summaries and weekly reviews                    |
| [[Templates/README\|Templates/]]       | Reusable templates (`Daily Note`, `Project`, `Resource`, `Weekly Review`) |
| [[AGENTS]]                             | Strict operating rules for future AI sessions                             |

*(Note: An empty `Inbox/` folder from an earlier setup was left untouched to respect the non-destructive file rule. You may delete it manually if you only want `00 Inbox/`.)*

---

## Installed & Pre-Configured Automatically

- **Core Settings**
  - `.obsidian/daily-notes.json` → Folder: `Daily`, Template: `Templates/Daily Note`, Format: `YYYY-MM-DD`
  - `.obsidian/templates.json` → Folder: `Templates`, Date: `YYYY-MM-DD`, Time: `HH:mm`
- **Community Plugins** (downloaded from GitHub Releases into `.obsidian/plugins/` and registered in `.obsidian/community-plugins.json`)
  - **Dataview** (`dataview`, release `0.5.70`) — Powers dynamic tables and lists on [[Home]]
  - **Templater** (`templater-obsidian`, `2.27.0`) — Pre-configured with `templates_folder: "Templates"`
  - **Tasks** (`obsidian-tasks-plugin`, `8.7.0`) — Vault-wide task querying and due-date tracking
  - **Smart Connections** (`smart-connections`, `4.7.2`) — Local AI semantic search and related-note discovery
- **Git & Sync Hygiene**
  - `.gitignore` excludes `.obsidian/workspace.json`, `.obsidian/workspace-mobile.json`, `.obsidian/cache`, `.obsidian/plugins/fit/data.json`, `.smart-env/`, `.trash/`, `.DS_Store`, and `Thumbs.db`.

---

## Manual Clicks Needed in Obsidian

1. **Enable Community Plugins:** Open **Settings → Community plugins** and click **Turn on community plugins** (if Restricted Mode is on), then reload Obsidian so the 4 installed plugins activate.
2. **Verify Core Plugins:** In **Settings → Core plugins**, confirm **Daily notes** and **Templates** are toggled on.
3. **Configure Fit Sync (if using Fit):** Enable **Fit** in Community plugins and enter your GitHub credentials locally. Its token file (`.obsidian/plugins/fit/data.json`) is gitignored so credentials never sync to Git.
4. **Initialize Smart Connections:** Open **Settings → Smart Connections** and allow it to build its local embeddings index (or pick your preferred embedding provider). Its local cache (`.smart-env/`) is gitignored.
5. **Optional Mobile Capture Default:** In **Settings → Files and links → Default location for new notes**, select **In the folder specified below** and enter `00 Inbox`.

---

## How to Start Using the Vault

1. **Pin [[Home]]:** Open [[Home]] and pin the tab (or bookmark it) as your daily entry point. Its top wikilinks work immediately, and the Dataview sections populate automatically once Dataview is active.
2. **Capture into [[00 Inbox/README|00 Inbox]]:** Drop rough ideas, quotes, links, and mobile notes straight into `00 Inbox/` without worrying about structure.
3. **Start a Day or Project:**
   - Click the **Open today's daily note** ribbon button to create today's note in `Daily/` from [[Templates/Daily Note|Daily Note]].
   - Create active initiatives in `01 Projects/` using [[Templates/Project|Project]] with `status: active` so they automatically appear on [[Home]].
4. **Triage Safely via [[Reviews/README|Reviews]]:** When running an AI triage or weekly review, summaries and suggested links are written into `Reviews/` (using [[Templates/Weekly Review|Weekly Review]] or a dated inbox review) rather than overwriting your original notes in `00 Inbox/`.
