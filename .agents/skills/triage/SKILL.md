---
name: triage
description: Process Inbox/ drops and Home.md Scratchpad into clean flat notes with categories:, optionally create solo Google Calendar events or Gmail drafts, and update INDEX.md and Home.md.
---

# Triage Skill

Turn raw thoughts, voice-dictated captures, and `Inbox/` files into clean, linked plain Markdown with zero manual effort from Chris.

## Workflow

1. Read `Home.md`, `INDEX.md`, and list all files in `Inbox/` (ignoring `.gitkeep` and `README.md`).
2. Inspect every capture in `Inbox/` and every bullet under `## Scratchpad` in `Home.md`. Note: `- [ ] Triage to Agent` / `- [x] Triage to Agent` in `Home.md` (which may carry a status suffix like `· *Triaging…*` or `· *last: HH:MM ✓*` managed by the watcher script) is the agent trigger button, not a scratchpad capture — never move it out of `Home.md`, though if text was accidentally dictated onto that same line after `Triage to Agent`, triage that text too.
3. For each item:
   - **Task:** Move `- [ ] ...` to its canonical flat note at the vault root (create a short focused note if none fits). Never leave duplicate open checkboxes in `Home.md`.
   - **Note / Idea / Reference:** Create or append to a concise flat note at the vault root with minimal YAML (`categories: ["[[Study]]" | "[[Health]]" | "[[Personal]]" | "[[Projects]]" | "[[Books]]"]`, `status: active`, `updated: YYYY-MM-DD`) and connect related notes with `[[wikilinks]]`. Put Obsidian/VPS setup docs in `System/` (not root) and archived/finished notes in `System/Archive/`.
   - **Image / Media:** Store binaries in `Files/` and embed with `![[Files/...]]`.
   - **Calendar Event (`gcalendar`):** If a capture contains an actionable appointment, exam, deadline, or reminder with a specific date/time (or `#cal`), resolve in `Europe/Copenhagen`, check `gcalendar` for duplicates first, and create a **solo** event on Chris's primary calendar (all-day if only a date is given; 1 hour default if only a start time is given). Record a 1-line confirmation in the relevant note and/or today's `Daily/YYYY-MM-DD.md`. **Never** invite external guests or modify/delete existing shared events without explicit approval.
   - **Google Tasks (`gtasks`):** If a capture explicitly asks to add a Google Task / Tasks reminder (without a calendar block), OR whenever any `- [ ]` task is routed to `Personlige Opgaver.md`, use `.agents/skills/gtasks/SKILL.md` (`python3 .scripts/gtasks.py add ...`, which checks for duplicates automatically) with `YYYY-MM-DD` due dates resolved in `Europe/Copenhagen`, and record a 1-line confirmation in the relevant note or `Daily/YYYY-MM-DD.md`. **Never** delete Google Tasks without explicit approval.
   - **Email Draft (`gmail`):** If a capture asks to write or draft an email, save a **Gmail draft** via `gmail` (in the requested language) and note in the relevant note / `Daily/YYYY-MM-DD.md` that the draft is ready for review. **Never** send emails or trash messages without explicit approval.
   - **Done / Ephemeral:** Summarize outcome in today's `Daily/YYYY-MM-DD.md` if worth keeping, and remove the processed scratch item or empty inbox file.
4. Update `INDEX.md` if any active life note was added, renamed, or archived (keep `INDEX.md` slim — do not list `System/` or `System/Archive/` notes there).
5. Clear processed bullets from `Home.md` `## Scratchpad` (leave a single empty `- ` bullet, a blank line, and `- [ ] Triage to Agent` unchecked at the bottom; the watcher script stamps its completion status) and update `Home.md` `## Focus` if priorities shifted.
6. Run `python3 .scripts/vault_ops.py check` to confirm all links and files are valid.

## Evening Cleanup — Folding Completed `@agent` Threads

Runs during scheduled evening triage (or when explicitly asked). Daytime `Triage to Agent` stays focused on `Inbox/` and `Home.md` Scratchpad so it finishes fast.

1. Run `python3 .scripts/vault_ops.py stale-threads --min-age 30` to find active notes with completed `@agent ... · *done HH:MM ✓*` threads untouched for at least 30 minutes.
2. For each flagged note:
   - Fold durable facts, decisions, workflows, status updates, and next actions from the completed `@agent` prompts and their `> [!note] Agent` reply blocks into clean structured sections.
   - Update `updated: YYYY-MM-DD` in frontmatter, remove the folded `@agent ... · *done HH:MM ✓*` lines and transient callout wrappers, and redact/remove any plaintext secrets or API keys already moved to env files.
3. **Safety rules:**
   - Never alter or delete unchecked `- [ ] @agent ...` drafts, active `· *Working…*` lines, unresolved `· *failed HH:MM*` lines (unless clearly superseded by a later completed reply in the same note), or user-authored prose/tasks outside the folded Q&A.
   - Always run `python3 .scripts/vault_ops.py check` before finishing.
