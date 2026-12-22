---
name: agent-command
description: Execute inline @agent commands (plain or checkbox) in any Obsidian note, writing concise answers in-place, creating linked research notes, and handling Gmail/Calendar power actions.
---

# Agent Command Skill

Execute a single `@agent ...` command (plain `@agent ...`, `- @agent ...`, or `- [x] @agent ...`) directly inside the note where Chris wrote it, giving him full agent power right from Obsidian on Pixel or Mac.

## Expected Inputs

The caller (`vault_brain.py`) provides:

- **Target note path** (relative to the vault root, e.g., `Teknologi Rettelser og Afvigelser.md`)
- **Exact trigger line** (e.g., `@agent research: best joinery for an oak coffee table apron · *Working…*`, `- @agent ... · *Working…*`, or `- [x] @agent ... · *Working…*`)
- **Command prompt** (the text after `@agent`)

## Workflow

1. **Gather context:** Read the target note, `Home.md`, and `INDEX.md`, plus any `[[wikilinks]]` referenced in the target note or the prompt. Resolve relative dates in `Europe/Copenhagen`.
2. **Execute the request:**
   - **Answer / Edit / Draft in-place:** Write a concise, mobile-first answer directly underneath the trigger line (using a compact `> [!note] Agent` callout or clean indented bullets), or edit the specific section requested.
   - **Deep Research & Web / URL / PDF Summarization:** Search the web, fetch and summarize URLs, or inspect attached PDFs/files in `Files/` or Google Drive (`gdrive`).
     - For short answers, reply inline beneath the trigger line.
     - For substantial research or summaries, create a clean flat linked note at the vault root (or in `System/` if it's vault/VPS plumbing), add minimal YAML (`categories: ["[[Study]]" | "[[Health]]" | "[[Personal]]" | "[[Projects]]" | "[[Books]]"]`, `status: active`, `updated: YYYY-MM-DD`), update `INDEX.md` if it's an active life note, and place a crisp 2–4 bullet summary plus `[[wikilink]]` directly underneath the trigger line.
   - **Gmail, Calendar & Google Tasks Power Actions:**
     - Search or summarize threads with `gmail`, and save **Gmail drafts** when requested (in the requested language). **Never** send emails or trash Gmail messages without explicit approval.
     - Inspect schedules with `gcalendar`, and create **solo** Calendar events (checking for duplicates first; all-day if only a date is given, 1 hour default if only a start time is given). **Never** invite external guests or modify/delete shared events without explicit approval.
     - Manage Google Tasks via `.agents/skills/gtasks/SKILL.md` (`python3 .scripts/gtasks.py`) when requested — listing, adding (with built-in duplicate check), updating, and completing tasks are allowed; **never** delete Google Tasks without explicit approval.
   - **Tasks, Purity & Links:**
     - Keep each open `- [ ]` checkbox in one canonical active note; never duplicate open checkboxes into `Home.md` or `Daily/`.
     - Keep all notes pure Markdown (zero `dataview`, zero `dataviewjs`, zero `task-query`, zero inline Dataview fields, zero Templater syntax).
     - Use `[[wikilinks]]` and keep `Home.md` under 25 lines if touched.
3. **CRITICAL — Do NOT touch the trigger line itself:** Leave the `@agent ... · *Working…*` line (plain, bulleted, or checkbox) completely unmodified — do not edit, uncheck, reword, or remove it. `vault_brain.py` owns updating that exact line to `· *done HH:MM ✓*` (or `· *failed HH:MM*`) after `agy` exits.
4. **Verify:** Run `python3 .scripts/vault_ops.py check` before finishing and fix any broken wikilink or validation error you introduced.
