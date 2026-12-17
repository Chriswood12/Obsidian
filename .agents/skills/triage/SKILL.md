---
name: triage
description: Process Inbox/ drops and NOW.md Scratchpad into clean linked notes in Notes/ and update INDEX.md and NOW.md.
---

# Triage Skill

Turn raw thoughts, voice-dictated captures, and `Inbox/` files into clean, linked plain Markdown with zero manual effort from Chris.

## Workflow

1. Read `NOW.md`, `INDEX.md`, and list all files in `Inbox/` (ignoring `.gitkeep`).
2. Inspect every capture in `Inbox/` and every bullet under `## Scratchpad` in `NOW.md`.
3. For each item:
   - **Task:** Move `- [ ] ...` to its canonical note in `Notes/` (create a short focused note if none fits). Never leave duplicate open checkboxes in `NOW.md`.
   - **Note / Idea / Reference:** Create or append to a concise note in `Notes/` with minimal YAML (`type`, `status`, `updated: YYYY-MM-DD`) and connect related notes with `[[wikilinks]]`.
   - **Image / Media:** Store binaries in `Files/` and embed with `![[Files/...]]`.
   - **Done / Ephemeral:** Summarize outcome in today's `Daily/YYYY-MM-DD.md` if worth keeping, and remove the processed scratch item or empty inbox file.
4. Update `INDEX.md` if any note was added, renamed, or finished.
5. Clear processed bullets from `NOW.md` `## Scratchpad` (leave a single empty `- ` bullet) and update `NOW.md` `## Focus` if priorities shifted.
6. Run `python3 .scripts/vault_ops.py check` to confirm all links and files are valid.
