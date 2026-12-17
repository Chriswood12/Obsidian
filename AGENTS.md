# Obsidian Vault Agent Guidelines

Always read `Assistant.md` at the start of a session for Chris's current context and priorities.

## Vault Layout

- `Home.md` — Calm mobile-first / desktop-expanded launchpad
- `Assistant.md` — Personal profile, focus, and assistant context
- `Inbox/` — Unprocessed captures and quick drops (`Inbox/Inbox.base`)
- `Daily/` — Daily notes (`YYYY-MM-DD.md`)
- `Projects/` — Active time-bound efforts (`Projects/Projects.base`)
- `Notes/` — Ongoing areas, study notes, health log, quotes, and `Notes/Books/` (`Notes/Notes.base`, `Notes/Books/Books.base`)
- `Templates/` — Core Obsidian templates (`Daily`, `Project`, `Note`)
- `Attachments/` — Images, screenshots, and book covers (`Attachments/Covers/`)
- `Archive/` — Completed projects and `Archive/Legacy/` (archived old setup)

## Strict Simplicity Guardrails

- **Pure Markdown + Core Obsidian only:** Do NOT add `dataviewjs`, `task-query`, Dataview inline fields (`[due:: ...]`), Templater `<% %>` syntax, or any new community plugins unless the user explicitly asks.
- **Keep links standard:** Use `[[wikilinks]]` and update links whenever moving files.
- **Single source of truth:** Keep each `- [ ]` task in one place; never duplicate open checkboxes into `Home.md` or daily summaries.
- **Mobile-first readability:** Keep bullets concise (1–2 lines) and tables compact so notes read effortlessly on Pixel.
- **Never delete user notes:** Move completed or inactive files to `Archive/` instead of deleting.

## External Safety

- Resolve dates in `Europe/Copenhagen`.
- Never send emails, trash Gmail messages, or modify Google Calendar events with external guests without explicit user approval.
