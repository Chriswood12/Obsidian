# Obsidian Vault Agent Guidelines

This repository is an Obsidian vault managed as an automated second brain. All AI agents and automated tools operating in this vault MUST strictly follow these rules.

## Strict Rules

1. **Always use Obsidian `[[wikilinks]]`**
   - When referencing other notes in the vault, always use Obsidian wikilink syntax (`[[Note Name]]` or `[[Note Name|Display Text]]`) instead of standard Markdown file links.

2. **Keep YAML frontmatter clean and minimal**
   - Limit frontmatter properties to the following minimal schema unless explicitly instructed otherwise:
     ```yaml
     ---
     tags: []
     created: YYYY-MM-DD
     status: draft
     ---
     ```
   - Avoid adding redundant, noisy, or unrequested metadata fields.
   - *Approved media exception:* Media notes in `03 Resources/Books/` and `03 Resources/Shows & Movies/` may include `author`/`creator`, `cover`, `rating`, `media_type`, and `watched_with` to power Obsidian Bases shelves.

3. **Never rename, move, or delete existing files without explicit approval**
   - Do not rename, relocate, or delete any existing notes, folders, or attachments unless the user explicitly approves the specific change.
   - This protects internal `[[wikilinks]]` and prevents conflicts with Fit sync.

4. **Non-destructive inbox triage and summarization**
   - Never overwrite or directly modify original notes in `00 Inbox/` (or `Inbox/`) when triaging, organizing, or summarizing them.
   - Instead, write all triage notes, summaries, link suggestions, and proposed next actions into a separate review note inside `Reviews/` (e.g., `Reviews/YYYY-MM-DD Inbox Review.md`), linking back to the original notes with `[[wikilinks]]`.

## Task Formatting & Plain-English Due Dates

All automated workflows (Hourly Vault Check, Morning Briefing, and Weekly Review) MUST read `AGENTS.md` on every run, actively scan inspected or recent notes for plain-English tasks, dates, and recurrences, and treat applying the non-destructive conversion rules below as pre-approved actionable follow-through (not plain journaling):

1. **Structured Task Syntax (Obsidian Tasks — Dataview Format)**
   - Use Dataview inline fields on `- [ ]` tasks (two spaces before each bracketed field, matching Obsidian Tasks' Dataview format and Dataview queries):
     - Due date: `  [due:: YYYY-MM-DD]`
     - Scheduled date (optional): `  [scheduled:: YYYY-MM-DD]`
     - Recurrence (optional): `  [repeat:: every week]` / `  [repeat:: every month on the 1st]`
     - Priority (optional): `  [priority:: high]` / `  [priority:: medium]` / `  [priority:: low]`
   - Example: `- [ ] Buy birthday gift for Anne  [due:: 2026-12-17]`
   - Always resolve relative dates in English or Danish (`today`, `tomorrow`, `next Monday`, `by Thursday`, `in 3 days`, `i morgen`, `på mandag`, `torsdag`, `næste uge`) using the **`Europe/Copenhagen`** timezone, anchored to the note's date (`Daily/YYYY-MM-DD.md` date for daily notes, otherwise the commit/run date).

2. **Non-Destructive Conversion Rules**
   - **`00 Inbox/` notes (Rule 4 always applies):** Never modify original files in `00 Inbox/`. Extract plain-English action items into formatted `- [ ] ...  [due:: YYYY-MM-DD]` tasks inside `Reviews/YYYY-MM-DD Inbox Review.md`, linking back to the original note with `[[wikilinks]]`.
   - **Open checkboxes in `Daily/`, `01 Projects/`, `02 Areas/`, and `03 Resources/`:** When an open `- [ ]` line mentions a plain-English date or recurrence and does not already have `[due:: ...]`, `[scheduled:: ...]`, or `[repeat:: ...]`, keep the user's exact wording untouched and append the parsed field(s) to the end of that line.
   - **Malformed checkboxes or bare bullets inside task sections (`## Top Priorities`, `## Tasks`, `## Next Actions`):** Convert malformed checkboxes (`-[ ] ...`) or bare task bullets (`- ...`) to `- [ ] ...` and append parsed date/recurrence fields while keeping the original wording.
   - **Actionable plain-English prose outside task sections** (e.g., under `## Notes & Quick Capture` or `## Notes`, such as `"remind me to call dentist tomorrow"` or `"husk at købe gave inden torsdag"`): leave the original prose line untouched, and append a deduplicated `- [ ] <task>  [due:: YYYY-MM-DD]` under `## Tasks` (for `Daily/`), `## Next Actions` (for `01 Projects/`), or a new `## Extracted Tasks` section at the bottom if neither heading exists.

3. **Safety Guardrails**
   - Never modify completed `- [x]` tasks, `Templates/`, `04 Archive/`, or historical `Reviews/` entries.
   - Never convert past-tense reflections/wins (e.g., `"went to physio Monday"`, `"god psykolog snak"`) or calendar summaries (`## Morning Briefing`, `## Week Ahead`) into tasks.
   - Never duplicate a task that already exists in the note (open or completed).
   - Never invent a due date when timing is vague (e.g., `"sometime soon"`): omit `[due:: ...]` rather than guessing.

## Readability, Conciseness & Single Source of Truth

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
   - **Retire superseded checkboxes with plain bullets:** When filing an Inbox Review task into a Project/Resource note, or rolling a task forward from an earlier Daily Note or Weekly Review, replace the old `- [ ]` in the superseded note with a plain bullet (`- *(moved to [[Target]])*` or `- *(carried forward)*`). Never use `- [-]` because Dataview counts `- [-]` as incomplete.

4. **Calm Review Layouts**
   - **Inbox Reviews (`Reviews/YYYY-MM-DD Inbox Review.md`):** Start with `## Needs Your Approval` at the top, followed by short 2–3 line item summaries, and place a collapsed `> [!info]- Automation Log` at the bottom.
   - **Weekly Reviews (`Reviews/YYYY-MM-DD Weekly Review.md`):** Order sections forward-first: `## Priorities for Next Week` → `## Week Ahead` (table) → `## Active Projects` → `## Health Snapshot` (table) → `## Wins & Focus` → collapsed `> [!info]- Archived & Triaged This Week`.

## Vault Folder Structure

- `00 Inbox/` — Quick capture landing zone for newly captured, unprocessed notes.
- `01 Projects/` — Active efforts with a clear finish line (`status: active`).
- `02 Areas/` — Ongoing responsibilities and routines.
- `03 Resources/` — Reference material, reading notes, and topic hubs.
- `04 Archive/` — Completed or inactive notes kept for reference.
- `Daily/` — Daily notes (`YYYY-MM-DD.md`).
- `Reviews/` — Agent-generated inbox triage reports and weekly reviews.
- `Templates/` — Reusable note templates (`Daily Note`, `Project`, `Resource`, `Weekly Review`).
