---
type: note
status: active
updated: 2026-12-19
---

# Personlige Opgaver

Små personlige gøremål og påmindelser.
@agent alt hvad der havner her skal sendes til tasks· *Working…*
> [!note] Agent
> Klaret! Reglen er gemt og alle eksisterende opgaver er synkroniseret til Google Tasks (`Mine opgaver`):
> - **Tilføjet nu (4):** *Køb lampe til Mads* (`2026-12-23`), *Pak gaver ind* (`2026-12-23`), *Skriv kort* (`2026-12-23`) og *Læs Jacobs sci-fi-novelle*.
> - **Allerede i Google Tasks (3):** *Kig på jakkesæt til nytårsaften*, *Husk Raspberry Pi når du er ude på Mols* og *Look for Blade Runner Deckard-type trench coat*.
> - **Fremover:** `AGENTS.md` og `triage`-skillen er opdateret, så alt hvad der triageres eller tilføjes til [[Personlige Opgaver]] automatisk sendes til Google Tasks (med duplikat-tjek).

## Tasks

- [ ] Køb lampe til Mads (inden `2026-12-23`)
- [ ] Pak gaver ind (inden `2026-12-23`)
- [ ] Skriv kort (inden `2026-12-23`)
- [ ] Læs Jacobs sci-fi-novelle (se analyse i [[Jacobs Sci-Fi Novelle - Vishnu I]])
- [ ] Kig på jakkesæt til nytårsaften
- [ ] Husk Raspberry Pi når du er ude på Mols
- [ ] Look for Blade Runner Deckard-type trench coat

## Captures

![[Files/JPEG_20261219_192337_4287030466954958225.jpg]]


@agent add these things as tasks in gcalendar but not as an event · *done 18:44 ✓*
> [!note] Agent
> Google Calendar's **Tasks** use the separate Google Tasks API, which isn't connected yet — the `gcalendar` tool here can only create Calendar **events**, not Tasks.
> - **No events were created.** Your 4 tasks remain in [[Personlige Opgaver]] (and show up in [[NOW]]).
> - If you'd like them as solo Calendar events instead (e.g., all-day or timed reminders), reply with the dates/times you want.
@agent let · *Working…*s setup the task api then?
> [!note] Agent
> There's no official Antigravity plugin for Google Tasks yet (only `gcalendar`, `gmail`, `gdrive`, `gdocs`), so we can wire it up with a tiny Python script on the VPS (~5 min):
> 1. In **Google Cloud Console** (your existing GCP project) → **APIs & Services → Library** → enable **Google Tasks API**.
> 2. Go to **Credentials → Create Credentials → OAuth client ID** (*Desktop app*) and download the JSON. *(Make sure your Gmail is listed under OAuth consent screen → Test users.)*
> 3. Save it on the VPS at `~/.config/obsidian-brain/gtasks_credentials.json`.
> 4. Once that file is in place, reply with `- [x] @agent build gtasks script` and I'll create `.scripts/gtasks.py` + a `gtasks` skill (you'll just click one OAuth link over SSH to authorize).
>
> *Tip: This fired mid-sentence on `@agent let` — use `- [ ] @agent ...` while typing longer prompts and check `[x]` when ready.*
