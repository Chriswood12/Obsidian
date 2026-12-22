---
name: gtasks
description: Read, add, update, and complete Google Tasks via the zero-dependency .scripts/gtasks.py CLI with OAuth 2.0 PKCE and built-in duplicate prevention.
---

# Google Tasks Skill

Manage Chris's Google Tasks using `python3 .scripts/gtasks.py` (zero external Python dependencies). Credentials live outside the vault at `~/.config/obsidian-brain/gtasks_credentials.json` (`0600`) and tokens at `~/.config/obsidian-brain/gtasks_token.json` (`0600`, auto-refreshed on expiry). Override paths with `GTASKS_CREDENTIALS` / `GTASKS_TOKEN` if needed.

## Commands

```bash
# Check live connectivity (prints list count & names, never tokens)
python3 .scripts/gtasks.py status

# List task lists
python3 .scripts/gtasks.py lists [--json]

# List open tasks (default list is @default; accepts list ID or case-insensitive title)
python3 .scripts/gtasks.py list [--list "My Tasks"] [--include-completed] [--json]

# Add a task (checks open tasks for normalized title duplicates by default)
python3 .scripts/gtasks.py add "Title" [--notes "Details"] [--due YYYY-MM-DD] [--list "My Tasks"] [--allow-duplicate] [--json]

# Mark a task completed
python3 .scripts/gtasks.py complete <TASK_ID> [--list "My Tasks"] [--json]

# Update a task
python3 .scripts/gtasks.py update <TASK_ID> [--title "..."] [--notes "..."] [--due YYYY-MM-DD | --clear-due] [--status needsAction|completed] [--list "My Tasks"] [--json]

# Re-authorize OAuth if tokens are missing or revoked
python3 .scripts/gtasks.py auth [--no-browser] [--port 0]
```

## Rules & Limitations

- **Date handling (`Europe/Copenhagen`):** Resolve relative dates in `Europe/Copenhagen` and pass `--due YYYY-MM-DD`. The Google Tasks API stores **date-only** due dates (not exact clock times) — if Chris asks for a timed notification/alert, mention that limitation and suggest or pair it with a solo `gcalendar` event.
- **Duplicate prevention:** Keep the default duplicate check enabled when calling `add`. Only pass `--allow-duplicate` if Chris explicitly asks for a second copy.
- **Safety:** Listing, adding, updating, and completing Google Tasks when explicitly requested are allowed. **Never** run `delete` without explicit user approval.
- **Vault single source of truth:** Keep canonical Obsidian `- [ ]` checkboxes inside active root notes — mirror or push to Google Tasks only when requested, and do not silently delete or replace Obsidian tasks.
- **Never expose secrets:** Never print, copy into the vault, or commit `gtasks_credentials.json` or `gtasks_token.json`.
