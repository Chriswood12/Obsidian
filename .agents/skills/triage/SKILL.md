---
name: triage
description: Process Inbox/ drops and NOW.md Scratchpad into clean linked notes in Notes/, optionally create solo Google Calendar events or Gmail drafts, and update INDEX.md and NOW.md.
---

# Triage Skill

Turn raw thoughts, voice-dictated captures, and `Inbox/` files into clean, linked plain Markdown with zero manual effort from Chris.

## Workflow

1. Read `NOW.md`, `INDEX.md`, and list all files in `Inbox/` (ignoring `.gitkeep`).
2. Inspect every capture in `Inbox/` and every bullet under `## Scratchpad` in `NOW.md`. Note: `- [ ] Triage to Agent` / `- [x] Triage to Agent` in `NOW.md` (which may carry a status suffix like `· *Triaging…*` or `· *last: HH:MM ✓*` managed by the watcher script) is the agent trigger button, not a scratchpad capture — never move it to `Notes/`, though if text was accidentally dictated onto that same line after `Triage to Agent`, triage that text too.
3. For each item:
   - **Task:** Move `- [ ] ...` to its canonical note in `Notes/` (create a short focused note if none fits). Never leave duplicate open checkboxes in `NOW.md`.
   - **Note / Idea / Reference:** Create or append to a concise note in `Notes/` with minimal YAML (`type`, `status`, `updated: YYYY-MM-DD`) and connect related notes with `[[wikilinks]]`.
   - **Image / Media:** Store binaries in `Files/` and embed with `![[Files/...]]`.
   - **Calendar Event (`gcalendar`):** If a capture contains an actionable appointment, exam, deadline, or reminder with a specific date/time (or `#cal`), resolve in `Europe/Copenhagen`, check `gcalendar` for duplicates first, and create a **solo** event on Chris's primary calendar (all-day if only a date is given; 1 hour default if only a start time is given). Record a 1-line confirmation in the relevant note in `Notes/` and/or today's `Daily/YYYY-MM-DD.md`. **Never** invite external guests or modify/delete existing shared events without explicit approval.
   - **Email Draft (`gmail`):** If a capture asks to write or draft an email, save a **Gmail draft** via `gmail` (in the requested language) and note in `Notes/` / `Daily/YYYY-MM-DD.md` that the draft is ready for review. **Never** send emails or trash messages without explicit approval.
   - **Done / Ephemeral:** Summarize outcome in today's `Daily/YYYY-MM-DD.md` if worth keeping, and remove the processed scratch item or empty inbox file.
4. Update `INDEX.md` if any note was added, renamed, or finished.
5. Clear processed bullets from `NOW.md` `## Scratchpad` (leave a single empty `- ` bullet, a blank line, and `- [ ] Triage to Agent` unchecked at the bottom; the watcher script stamps its completion status) and update `NOW.md` `## Focus` if priorities shifted.
6. Run `python3 .scripts/vault_ops.py check` to confirm all links and files are valid.
