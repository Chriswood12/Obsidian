---
tags:
  - resource
  - automation
  - second-brain
created: 2026-12-11
status: draft
---

# Vault Automation Ideas

## Source

- Requested in [[Improve Second Brain]] (`@agent suggest ideas`), tailored to your current setup: [[Home]], [[AGENTS|Agent Rules]], Mac + Pixel Fit/Git sync, Google Calendar, and Gmail.

## Key Takeaways

- Focus on automations that eliminate manual copy-paste between your calendar, email, and Pixel captures without breaking [[AGENTS|Agent Rules]] or causing Fit sync conflicts.
- Keep human control at the boundaries: automated capture and structuring into [[Reviews/README|Reviews]] / [[Daily/README|Daily]], with explicit `@agent` tags or checkboxes before moving/archiving notes.

## Notes

### 1. Upgrade Your Existing Scheduled Vault Automations
- **Morning Briefing (`Daily/YYYY-MM-DD.md`):** Keep pulling Google Calendar (`chris.axel.wood@gmail.com`, `Teknologi`, `Anne`, `Anne - Studie`), and add a compact **Due Today / Overdue Tasks** summary pulled from open `[due:: YYYY-MM-DD]` tasks so deadlines like Anne's birthday card stay top-of-mind.
- **Standardized Inline `@agent` Commands:** Use short, predictable tags inside any Daily, Project, or Inbox note during mobile capture:
  - `@agent archive` — archive a resolved inbox note cleanly to [[04 Archive/README|04 Archive]]
  - `@agent project` — scaffold a new project in [[01 Projects/README|01 Projects]] from [[Templates/Project|Project]]
  - `@agent resource: <topic>` — draft a structured note in [[03 Resources/README|03 Resources]] from [[Templates/Resource|Resource]]
  - `@agent summarize` — summarize a messy note into [[Reviews/README|Reviews]]
- **Gmail Action & Deadline Triage:** During Morning Briefing or Hourly Check, scan  starred/unread important emails (e.g., `msn26gr2` school notices, ProTreatment physio confirmations, receipts with deadlines) and propose extracted `- [ ] ...  [due:: YYYY-MM-DD]` tasks in [[Reviews/README|Reviews]].
- **Weekly Review Auto-Carryover:** Automatically roll unresolved `## Priorities for Next Week` or stalled [[01 Projects/README|01 Projects]] items into Monday's [[Daily/README|Daily]] note so nothing slips between weeks.

### 2. Mobile Capture & Voice Shortcuts (Pixel)
- **One-Tap Voice / Quick Capture to `00 Inbox/`:** Use Obsidian Mobile's Android voice capture / Gboard voice typing directly into [[00 Inbox/README|00 Inbox]], letting the hourly vault check parse Danish or English relative dates (`i morgen`, `på mandag`, `by Thursday`) into `[due:: YYYY-MM-DD]` tasks per [[AGENTS|Agent Rules]].
- **Auto-Proposed Filenames for `Untitled` Notes:** When quick captures land as `00 Inbox/Untitled*.md`, let the hourly review suggest a clean descriptive title alongside the archive checkbox so your [[04 Archive/README|04 Archive]] stays searchable.

### 3. In-Vault Plugin Automations (Zero Cloud Required)
- **QuickAdd (Community Plugin):** Create one-tap capture macros — *"Add Task to Today's Daily Note"*, *"Append Quote to [[03 Resources/Stoic Quotes|Stoic Quotes]]"*, and *"New Project from [[Templates/Project|Project]]"* — with automatic `{{date}}` and `{{title}}` expansion so raw template placeholders never stick around.
- **Templater Folder Templates:** Bind `Templates/Project` to `01 Projects/` and `Templates/Resource` to `03 Resources/` so every new note created inside a folder starts with clean minimal YAML frontmatter automatically.
- **Linter (Community Plugin):** Auto-format frontmatter order (`tags`, `created`, `status`), blank lines, and trailing whitespace on save across Mac and Pixel.
- **Media DB + Bases Pipeline:** Keep dropping books/shows into `03 Resources/Books/` and `03 Resources/Shows & Movies/` via the installed Media DB plugin so [[03 Resources/Bookshelf|Bookshelf]] and [[03 Resources/Cinema|Cinema]] stay updated with zero manual YAML editing.

### 4. Study & Knowledge Pipeline (`Teknologi` + `NotebookLM`)
- **Weekly `Teknologi` Study Bundle:** Organize class notes in [[03 Resources/README|03 Resources]] linked back to [[Studie - Teknologi]], feed a week's clean Markdown notes into NotebookLM for Q&A / audio summaries before tests, and store distilled key takeaways back in your vault.

## Related Notes

- [[Improve Second Brain]]
- [[Second Brain & Systems]]
- [[03 Resources/Obsidian UI Improvements Research|Obsidian UI Improvements Research]]
- [[AGENTS|Agent Rules]]
- [[Home]]

---
Back to [[Home]] · [[03 Resources/README|03 Resources]]
