# Obsidian Vault Agent Guidelines (Gemini Neon Second Brain)

This repository is an Obsidian vault managed as an automated, local-first Second Brain (**file-over-app**, **CODE**, **PARA + ACE**, **Integrated Task Manager + Tasks**, **Templater Study Workflows**, **Obsidian Bases**, and **calm mobile-first readability**). All AI agents and automated tools operating in this vault MUST read and follow these guidelines on every run.

---

## 1. Vault Hierarchy, Placement Matrix & PARA vs. ACE

### Placement Decision Matrix

When creating or filing a note, always place it according to these explicit rules (preserving existing numbered PARA folders):

1. **Vault Root (`/`):** Personal journal entries, essays, personal reflections, syntheses, fractal capture fragments (`YYYY-MM-DD HHmm ...`), and atomic **evergreen** notes representing the user's own thinking.
2. **`References/`:** External objects, media, places, people, podcasts, and tools — always named strictly after the entity or work title (e.g., `References/Book Title.md`). *(Existing books and shows/movies remain in `03 Resources/Books/` and `03 Resources/Shows & Movies/`.)*
3. **`Clippings/`:** Externally authored articles, essays, and web excerpts (e.g., imported via Obsidian Web Clipper).
4. **`01 Projects/`:** Time-bounded efforts with a defined goal and deadline (`tags: [project]`).
5. **`02 Areas/`:** Ongoing responsibilities and standards without an end date (e.g., `Health & Physio`, `Studie - Teknologi`, `Second Brain & Systems`).
6. **`03 Resources/`:** Topic-based reference collections, media shelves (`Books/`, `Shows & Movies/`, `Covers/`), quotes, and non-actionable knowledge hubs.
7. **`04 Archive/`:** Completed projects and inactive items from Projects, Areas, or Resources.

### Administrative, Study & Navigation Folders

- **`00 Inbox/`:** Default landing zone for unprocessed quick captures, screenshots, drafts, and `Tasks Inbox.md`.
- **`Daily/`:** Daily notes named strictly in ISO format `YYYY-MM-DD.md`.
- **`Courses/`:** Course hubs, lectures, Feynman concepts, and term prep notes organized under `Courses/<Year>/<Course>/` (e.g., `Courses/Year 1/Teknologi/`).
- **`Templates/`:** Standardized core templates (`Templates/*.md`), CSS snippets (`Templates/Styles/*.css`), and Templater study templates (`Templates/Study/*.md`).
- **`_templater_scripts/`:** Shared JavaScript automation (`universityConfig.js`, `getUniversityContext.js`, `universityNoteUtils.js`, `scriptLoader.js`, `templateBootstrap.js`).
- **`Attachments/`:** Central archive for images, audio, video, and PDF files (set as Obsidian's default attachment folder).
- **`Categories/`:** 3-tier Maps of Content (`Home MOC`, Topic MOCs) and native Obsidian `.base` database views.
- **`Reviews/`:** Agent-generated inbox triage reports (`YYYY-MM-DD Inbox Review.md`) and weekly sweeps (`YYYY-MM-DD Weekly Review.md`).

### PARA versus ACE Sorting Criteria

- **PARA (Actionability):**
  - `01 Projects/` — Short-term goals with a deadline.
  - `02 Areas/` — Ongoing standards and maintenance.
  - `03 Resources/` — Topics of interest without active deadlines.
  - `04 Archive/` — Inactive or completed items.
- **ACE (Headspaces & Lenses):**
  - **Atlas (Knowledge & Spatial Overview):** MOCs in `Categories/`, evergreen notes in Vault Root, and `References/` — *"Where do you want to go?"*
  - **Calendar (Time & Reflection):** `Daily/`, fractal `YYYY-MM-DD HHmm` notes, and `Reviews/` — *"What is on your mind?"*
  - **Efforts (Action & Creation):** `01 Projects/`, active tasks, and `Courses/` deliverables — *"What can you work on?"*

---

## 2. YAML Frontmatter, Properties & Progressive Summarization

### Property & Tag Standards

- **Plural Tags:** Always use pluralized tags and category names to remove ambiguity (e.g., `#books`, `#lectures`, `#concepts`, `#references`, `#clippings`, `#notes`, `#areas`, `#resources`, `#reviews`, `#mocs`).
  - *Required plugin exceptions:* Project hubs in `01 Projects/` keep `project` in `tags` so **Integrated Task Manager** detects them as projects (`tags: [project, ...]`); recurring routine notes use `recurring-task`; daily notes may retain `daily`.
- **Concise Reusable Keys:** Prefer short, uniform property names across note types (e.g., `date`, `created`, `due`, `start`, `end date`, `deadline`, `status`, `rating`, `tags`, `aliases`, `author`, `summary`, `next_review`). Keep frontmatter clean and avoid noisy/unrequested fields.
- **List Datatypes:** Use YAML lists (never plain comma strings) whenever multiple values or links are possible (`aliases`, `tags`, `author`, `concepts`, `categories`).
- **Media Exception:** Media and reference notes in `03 Resources/Books/`, `03 Resources/Shows & Movies/`, and `References/` include `author`/`creator`, `cover`, `rating`, `media_type`, `url`, `watched_with`, and `summary` to power Obsidian Bases.

### ISO 8601 Dates & Steph Ango's 7-Point Rating Scale

- **ISO 8601 Dates:** All date fields (`date`, `created`, `due`, `published`, `start`, `end date`, `deadline`, `next_review`, `last_reviewed`) MUST use `YYYY-MM-DD` (or `YYYY-MM-DD HH:mm`).
- **7-Point Evaluation Scale (`rating`):** Integer from `1` to `7` on references, books, shows/movies, and experiences:
  - `7` — **Perfect:** Life-changing, exceptional quality; actively seek out.
  - `6` — **Excellent:** Outstanding, worth repeating.
  - `5` — **Good:** Good and enjoyable, though not extraordinary.
  - `4` — **Passable:** Usable in a pinch.
  - `3` — **Bad:** Poor; avoid if possible.
  - `2` — **Atrocious:** Miserable and off-putting; actively avoid.
  - `1` — **Evil:** Harmful or extremely negative.

### Core Property Reference

| Property | Type | Format / Values | Purpose |
| --- | --- | --- | --- |
| `date` / `created` / `due` | Date | `YYYY-MM-DD` | Scheduling, filtering, streak tracking |
| `status` | Text | `raw`, `draft`, `in progress`, `waiting`, `reviewed`, `complete`, `active`, `done` | Note or effort pipeline stage |
| `rating` | Number | Integer `1`–`7` (`1=Evil` … `7=Perfect`) | Standardized reference evaluation |
| `tags` | List | Pluralized tags (`books`, `lectures`, `references`, …) | Cross-vault taxonomy |
| `author` / `aliases` / `concepts` | List | YAML arrays of strings or `"[[Wikilinks]]"` | Multi-value attributions and links |

### Progressive Summarization (CODE — Distill)

Structure clipped and reference notes using Tiago Forte's 4 layers:

- **Layer 1:** Original raw captured text, highlights, or quotes.
- **Layer 2:** Key sentences and main points emphasized in **bold**.
- **Layer 3:** The single most essential core phrases inside bold text marked with `==highlight==`.
- **Layer 4:** A 1–2 line executive synthesis in your own words at the very top (`summary` / overview callout).

---

## 3. Task Management: Integrated Task Manager & Tasks Plugin

This vault supports **Integrated Task Manager** (`task-query`) and the **Obsidian Tasks** plugin (`taskFormat: "dataview"`) side-by-side in pure Markdown.

### Standardized Checkbox Statuses

- `- [ ]`: **To do**
- `- [/]`: **In progress**
- `- [?]`: **Waiting**
- `- [x]`: **Done**
- `- [-]`: **Cancelled** *(use only for genuinely cancelled tasks; never use `- [-]` when retiring/moving a superseded task, because Dataview counts `- [-]` as incomplete — see Section 4)*

### Integrated Task Manager Inline Syntax (Plain Text, No Emojis)

- Scheduled date: `YYYY-MM-DD` or `[[YYYY-MM-DD]]`
- Time & duration: `09:00`, `2h`, `45m`, `1h30m`
- Deadline: `{YYYY-MM-DD}` or `{YYYY-MM-DD HH:MM}`
- Priority: `p1` (high), `p2` (medium), `p3` (low)
- Recurrence: `every week`, `every month`, `every monday`
- Completion stamp: `✓YYYY-MM-DD` (auto-inserted on completion)

Example:
```markdown
- [/] Udarbejd kapitel 3 om netværksstrukturer 2026-10-12 09:00 2h p2 #writing
- [?] Modtag bekræftelse fra vejleder 2026-10-04 {2026-10-19} #email
```

### Tasks Plugin Dataview & Emoji Compatibility

- **Dataview inline format (default for `.obsidian/plugins/obsidian-tasks-plugin/data.json` and automated briefings):**
  - Due date: `  [due:: YYYY-MM-DD]`
  - Scheduled date: `  [scheduled:: YYYY-MM-DD]`
  - Recurrence: `  [repeat:: every week]`
  - Priority: `  [priority:: high]` / `[priority:: medium]` / `[priority:: low]`
  - Completion: `  [completion:: YYYY-MM-DD]`
- **Emoji syntax (supported in Tasks plugin):** `📅 YYYY-MM-DD` (due), `⏳ YYYY-MM-DD` (scheduled), `🛫 YYYY-MM-DD` (start), `⏫`/`🔼`/`🔽`/`⏬` (priority), `🔁` (recurrence), `✅ YYYY-MM-DD` (done).

### Project Note Frontmatter & `task-query` Dashboards

Notes tagged `#project` act as Integrated Task Manager project hubs whose H2 headings define project sections:

```yaml
---
tags: [project, software]
date: 2026-08-10
end date: 2027-02-26
deadline: 2027-03-08
priority: 3
status: "In progress"
color: "purple"
parent: "[[Systemarkitektur]]"
description: "Project summary."
---
```

Embed live task views in daily notes or dashboards using `task-query`:

````markdown
```task-query
title: Due & Today
view: today
sort: priority desc
```
````

### Plain-English Date Extraction (Hourly Check / Morning Briefing / Weekly Review)

All automated workflows MUST read `AGENTS.md` on every run, actively scan inspected or recent notes for plain-English tasks, dates, and recurrences, and treat applying the non-destructive conversion rules below as pre-approved actionable follow-through:

1. **Resolve Relative Dates:** Resolve English or Danish relative dates (`today`, `tomorrow`, `next Monday`, `by Thursday`, `in 3 days`, `i morgen`, `på mandag`, `torsdag`, `næste uge`) in **`Europe/Copenhagen`**, anchored to the note's date (`Daily/YYYY-MM-DD.md` date or run date).
2. **`00 Inbox/` & `00 Inbox/Tasks Inbox.md` during Hourly Checks:** File clear, unambiguous captures (quick tasks with dates, references, clippings, or updates to existing projects/areas) directly per Section 1, archive the raw capture to `04 Archive/`, and log the move in `Reviews/YYYY-MM-DD Inbox Review.md` inside `> [!info]- Automation Log`. Leave genuinely ambiguous captures untouched in `00 Inbox/` and surface them under `## Needs Your Approval` in `Reviews/YYYY-MM-DD Inbox Review.md` with `[[wikilinks]]`. *(During Weekly Sweep, Section 7 autonomy applies.)*
3. **Open Checkboxes & Task Sections (`Daily/`, `01 Projects/`, `02 Areas/`, `03 Resources/`, `Courses/`, `00 Inbox/Tasks Inbox.md`):** Keep exact user wording and append parsed `[due:: YYYY-MM-DD]` / `[scheduled:: YYYY-MM-DD]` / `[repeat:: ...]` fields (or ITM syntax if already in ITM format). Convert malformed checkboxes (`-[ ] ...`) or bare bullets inside `## Top Priorities`, `## Tasks`, or `## Next Actions` into `- [ ] ...`.
4. **Actionable Prose Outside Task Sections:** Leave the original prose line untouched and append a deduplicated `- [ ] ...` under `## Tasks`, `## Next Actions`, or `## Extracted Tasks`.
5. **Safety Guardrails:** Never modify completed `- [x]` tasks, `Templates/`, `04 Archive/`, or historical `Reviews/`. Never convert past-tense reflections/wins or calendar summaries (`## Morning Briefing`, `## Week Ahead`) into tasks. Never duplicate existing tasks or invent a due date when timing is vague.

---

## 4. Readability, Conciseness & Single Source of Truth

All automated notes (Morning Briefings, Weekly Reviews, Inbox Reviews, and Resource summaries) MUST optimize for effortless mobile reading rather than exhaustive logs:

1. **30-Second Scan Rule**
   - Put what needs focus or a decision at the top; tuck background details, archive receipts, and automation logs into collapsed callouts (`> [!info]- Automation Log`).
   - Keep bullets to 1–2 lines. Never dump multi-clause walls of text or 10-item `Suggested wikilinks` lists.
2. **Zero Noise & Clean Formatting**
   - **No empty statuses:** Never list empty calendars (`Personal, Familie, Vagtplan... No events`). When free, write `- No events scheduled today.`
   - **No spam/receipt logs:** Never list ignored promotional or auto-paid emails. When nothing needs action, write `- **Gmail:** Nothing actionable.`
   - **Plain-language schedule:** Drop internal class/teacher/room codes (`msn26gr2-fælles alle`, `CHKS`, `EA25S-3`) unless directly needed to act, and avoid wrapping everyday names, dates, or apps in code backticks.
   - **Tables for structured schedules/metrics:** Use compact Markdown tables for multi-day `Week Ahead` previews and `Health Snapshot` metrics instead of dense bullet paragraphs.
   - **Short task wording:** Keep `- [ ]` lines concise (aim for ≤ 12–15 words) with at most one short `([[Note|Label]])` link.
3. **Single Source of Truth (No Duplicate Checkboxes)**
   - Every real obligation should have **one** canonical `- [ ]` checkbox (in `01 Projects/`, `03 Resources/`, the current `Reviews/` note, or `Daily/YYYY-MM-DD.md`).
   - **Never duplicate checkboxes in `## Morning Briefing`:** Summarize project items and upcoming deadlines inside `## Morning Briefing` as plain bullets (`- ...`), never `- [ ]`.
   - **Retire superseded checkboxes with plain bullets:** When filing an Inbox Review task into a Project/Resource note, or rolling a task forward from an earlier Daily Note or Weekly Review, replace the old `- [ ]` in the superseded note with a plain bullet (`- *(moved to [[Target]])*` or `- *(carried forward)*`). Never use `- [-]` for retired/moved checkboxes because Dataview counts `- [-]` as incomplete (reserve `- [-]` strictly for intentionally cancelled tasks).
4. **Calm Review Layouts**
   - **Inbox Reviews (`Reviews/YYYY-MM-DD Inbox Review.md`):** Start with `## Needs Your Approval` at the top, followed by short 2–3 line item summaries, and place a collapsed `> [!info]- Automation Log` at the bottom.
   - **Weekly Reviews (`Reviews/YYYY-MM-DD Weekly Review.md`):** Order sections forward-first: `## Priorities for Next Week` → `## Week Ahead` (table) → `## Active Projects` → `## Health Snapshot` (table) → `## Wins & Focus` → collapsed `> [!info]- Weekly Sweep Log (Inbox, Evergreen, MOCs & Archive)`.

---

## 5. Templater Study Workflow (`Courses/` & `_templater_scripts/`)

- **Configuration:** `_templater_scripts/universityConfig.js` defines `universityRoot: "Courses"`, `parcialContainer: "Terms"`, `temaContainer: "Topics"`, `features.parcial: true`, English labels, and spaced-repetition intervals (`easy: 14`, `medium: 7`, `hard: 3`, `blank: 1`).
- **Context & Safety Helpers:** `getUniversityContext.js` infers `course`, `year`, and `parcial` from path + frontmatter; `universityNoteUtils.js` safely creates missing folders, sanitizes filenames, and prevents collisions.
- **Study Templates (`Templates/Study/`):** `Lecture Note`, `Concept Note Template` (Feynman + Technique), `Subject Hub`, `Parcial Prep Note` (pre-peek recall dump), `General Note`, `University Dashboard`, plus utilities (`Mark Reviewed`, `Quick Create Concept`, `Link Concepts to Note`, `Assign Tema to Current Note`, `Update Note Status`).
- **Spaced Repetition Loop:** Running `Mark Reviewed` prompts `Easy` / `Medium` / `Hard` / `Blank` and updates `last_reviewed` + `next_review` in YAML frontmatter, feeding `Courses/University Dashboard.md` and `Categories/Courses & Tasks.base`.

---

## 6. Navigation Network: Wikilinks, 3-Tier MOCs & Obsidian Bases

- **Always use `[[wikilinks]]`** (never `[text](file.md)` links). Create a `[[Note Name]]` link at the **first mention** of a concept, person, book, or entity.
- **Preserve Unresolved Links:** Intentionally leave `[[Uncreated Concept]]` wikilinks intact as graph breadcrumbs marking future notes (`hideUnresolved: false` in `.obsidian/graph.json`).
- **3-Tier MOC Hierarchy (`Categories/`):**
  1. **Home MOC (`Categories/Home MOC.md`):** Top-level ACE entry point linking all Topic MOCs, study hubs, shelves, and Bases.
  2. **Topic MOCs (`Categories/* MOC.md`):** Curated subject maps (`Teknologi MOC`, `Second Brain MOC`, `Stoicism & Reading MOC`).
  3. **Atomic / Evergreen Notes:** Individual knowledge units in Vault Root `/` and `Courses/`.
- **Obsidian Bases (`.base`):** Native YAML-queried views:
  - `Categories/Courses & Tasks.base` — Table views for lectures, assignments, exam prep, and spaced repetition queue.
  - `Categories/References.base` — Cards/gallery and table views for `References/` and media sorted by `rating` (1–7) and `author`.
  - `Categories/Active Efforts.base` — List and table views for in-progress and active projects.
  - `03 Resources/Books.base` & `03 Resources/Shows & Movies.base` — Media shelves using the 1–7 rating scale.

---

## 7. Agent Execution Routines & Autonomy Rules

### Quick Capture & Fractal Journaling

- Accept thoughts, quotes, voice transcripts, and links into `00 Inbox/` or `Daily/YYYY-MM-DD.md` without forcing immediate categorization.
- For standalone fragmentary thoughts during the day, use Steph Ango's timestamp prefix `YYYY-MM-DD HHmm <Title>.md` in Vault Root (via Unique Note Creator / `zk-prefixer`) and periodically synthesize fragments into weekly, monthly, and yearly summaries.

### Hourly Vault Check & Daily Inbox Triage

- **Multi-Source Change Detection:** Pull `origin/main` first, then inspect commits since the last `Hourly vault check` commit (fallback: last 3 hours, ignoring `_fit/` and automated agent commits). Also inspect live vault state directly (newly checked `- [x]` approvals under `## Needs Your Approval`, unprocessed `00 Inbox/` notes, `00 Inbox/Tasks Inbox.md`, and `@agent` / `AI:` directives across `00 Inbox/`, `01 Projects/`, `02 Areas/`, `03 Resources/`, `Daily/`, `Reviews/`, `Courses/`, `References/`, `Clippings/`, `Categories/`, and Vault Root `/`), plus read-only external updates from **Gmail** (actionable emails only — zero promos or receipts), **Google Calendar** (today and next 7 days), and **Google Drive** (`Health data/Health Connect.zip` newer than the last sync in `03 Resources/Health Metrics Log.md`). Stop early with no edits if none of these sources have actionable updates.
- **Act-First Safe Execution:** Execute checked `- [x]` approvals under `## Needs Your Approval` and clear `@agent` / `AI:` directives immediately. Auto-file unambiguous `00 Inbox/` captures and `00 Inbox/Tasks Inbox.md` items per Section 1, update internal `[[wikilinks]]`, archive raw captures to `04 Archive/` (never permanently delete), and log every automated move in `Reviews/YYYY-MM-DD Inbox Review.md` inside `> [!info]- Automation Log`. Reserve `## Needs Your Approval` for real judgment calls (e.g., Project vs. Resource, archiving an entire project, or unclear intent). Apply Section 3 plain-English date and task formatting across `Daily/`, `01 Projects/`, `02 Areas/`, `03 Resources/`, `Courses/`, and `00 Inbox/Tasks Inbox.md`.
- **Live Dashboard & Project Refresh:** Update affected `01 Projects/` or `02 Areas/` notes when actionable Gmail or Calendar updates occur (e.g., apprenticeship outreach/replies or cancelled/rescheduled appointments). Refresh today's `Daily/YYYY-MM-DD.md` (and the active `Reviews/* Weekly Review.md` if this week's schedule changed) with concise plain-text schedule/status updates or a compact `### Live Updates` bullet under `## Morning Briefing` — never duplicating `- [ ]` checkboxes. If `Health Connect.zip` on Drive is newer than the last logged sync, run `.scripts/parse_health_connect.py` to refresh health metrics.
- **External Write Guardrail:** Never send emails, trash messages, or delete/modify external Google Calendar events with guests without explicit user approval.

### Autonomous 5-Step Weekly Sweep (Full Spec Autonomy)

During Weekly Review / Weekly Sweep runs, agents are pre-authorized to execute all 5 steps directly across the vault:

1. **Empty `00 Inbox/`:** Inspect all unprocessed notes in `00 Inbox/` (excluding `00 Inbox/README.md`, `00 Inbox/Tasks Inbox.md`, and attachments actively referenced by unresolved drafts unless ready). Populate clean YAML frontmatter (`tags`, `date`, `status`, etc.) and move each processed note to its target location per the Section 1 Placement Decision Matrix (Vault Root `/`, `References/`, `Clippings/`, `Courses/`, `01 Projects/`, `02 Areas/`, `03 Resources/`, or `04 Archive/`).
2. **Update Active Projects:** Review all notes tagged `project` in `01 Projects/`. Update deadlines, next actions, and `status` (`In progress`, `Waiting`, `Done`, `Cancelled`).
3. **Scan Week's Daily Notes:** Review the week's `Daily/` logs and fractal captures; extract durable insights, quotes, or evergreen concepts into standalone atomic notes in Vault Root `/` linked with `[[wikilinks]]`.
4. **Update Relevant MOCs:** Add newly created permanent notes and study concepts to their respective Topic MOCs in `Categories/` (and `Home MOC` if needed) with a brief context line.
5. **Archive Completed Items:** Move finished projects (`status: done` / `complete` / `cancelled`) and inactive resources to `04 Archive/`.

**Safety & Traceability Requirements for Autonomous Sweeps:**
- **Never permanently delete user notes or attachments.** Archive to `04 Archive/` instead of deleting.
- **Update internal `[[wikilinks]]`** whenever moving a note so no existing link breaks.
- **Log every moved, extracted, or archived file** in `Reviews/YYYY-MM-DD Weekly Review.md` inside the collapsed Weekly Sweep Log callout with `[[wikilinks]]` for full auditability.

### Random Revisit Routine

Periodically sample random notes across the vault and inspect their shallow local link neighborhood to:
- Identify and connect or clarify unresolved `[[...]]` breadcrumbs,
- Upgrade legacy frontmatter properties to current plural/ISO/1–7 conventions, and
- Link older evergreen thoughts to active projects and Topic MOCs.

### File-Over-App Guarantee

All knowledge, tasks, study records, and dashboard definitions MUST remain stored in plain local Markdown (`.md`), YAML `.base`, and standard `.obsidian/` config files — never locked inside proprietary cloud services or closed binary databases.
