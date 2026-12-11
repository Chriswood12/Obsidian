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

3. **Never rename, move, or delete existing files without explicit approval**
   - Do not rename, relocate, or delete any existing notes, folders, or attachments unless the user explicitly approves the specific change.
   - This protects internal `[[wikilinks]]` and prevents conflicts with Fit sync.

4. **Non-destructive inbox triage and summarization**
   - Never overwrite or directly modify original notes in `00 Inbox/` (or `Inbox/`) when triaging, organizing, or summarizing them.
   - Instead, write all triage notes, summaries, link suggestions, and proposed next actions into a separate review note inside `Reviews/` (e.g., `Reviews/YYYY-MM-DD Inbox Review.md`), linking back to the original notes with `[[wikilinks]]`.

## Vault Folder Structure

- `00 Inbox/` — Quick capture landing zone for newly captured, unprocessed notes.
- `01 Projects/` — Active efforts with a clear finish line (`status: active`).
- `02 Areas/` — Ongoing responsibilities and routines.
- `03 Resources/` — Reference material, reading notes, and topic hubs.
- `04 Archive/` — Completed or inactive notes kept for reference.
- `Daily/` — Daily notes (`YYYY-MM-DD.md`).
- `Reviews/` — Agent-generated inbox triage reports and weekly reviews.
- `Templates/` — Reusable note templates (`Daily Note`, `Project`, `Resource`, `Weekly Review`).
