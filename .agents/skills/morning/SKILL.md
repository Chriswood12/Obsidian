---
name: morning
description: Refresh Home.md and optionally today's Daily note from Google Calendar, important Gmail, and open vault tasks in Europe/Copenhagen timezone.
---

# Morning Briefing Skill

Give Chris a calm, zero-noise snapshot of today in `Europe/Copenhagen`.

## Workflow

1. Resolve today's date in `Europe/Copenhagen`.
2. Run `python3 .scripts/vault_ops.py tasks` to see open tasks across active notes and `Inbox/`.
3. Check today's and the next 2 days' events via `gcalendar` (read-only), and scan recent important/unread `gmail` threads for actionable deadlines (school `msn26gr2`, ProTreatment physio, apprenticeship replies).
4. Update `Home.md`:
   - Set `*<Day DD Mon YYYY> · Aarhus*` under `# Home`.
   - Update `## Today` with today's key calendar items and link `[[Daily/YYYY-MM-DD|Daily note]]`.
   - Refresh `## Focus` with up to 3 concise 1-line pointers to active root notes (never duplicate `- [ ]` checkboxes into `Home.md`).
   - Keep `Home.md` under 25 lines total.
5. Fetch 3–5 concise, zero-noise daily headlines from **DR.dk** (Denmark) and **BBC News** (international) via `python3 .scripts/vault_ops.py news --limit 3`.
6. Check the 1-line AI model quota summary via `python3 .scripts/vault_ops.py usage`.
7. Create or update `Daily/YYYY-MM-DD.md` with brief plain-Markdown context (schedule, notable email updates, a 1-line `- **AI Quota:** <output>` bullet, and a compact `## News` section with the 3–5 headlines) if needed.
8. **External safety:** Never send emails, trash Gmail messages, or modify Google Calendar events with external guests without Chris's explicit approval.
9. Run `python3 .scripts/vault_ops.py check`.
