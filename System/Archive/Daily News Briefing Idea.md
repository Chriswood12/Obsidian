---
type: idea
updated: 2026-12-18
status: archived
archived: 2026-12-22
---

# Daily News Briefing Idea

## Goal

Incorporate a brief, zero-noise daily news section (3–5 headlines) into `Daily/YYYY-MM-DD.md` during the Morning Briefing (keeping [[Home]] under 25 lines).

## Candidate Sources

- **Ground News** — multi-perspective coverage summary
- **DR.dk** — Danish and local news
- **BBC & CNN** — international headlines

## Next Actions

- [x] Decide daily news sources and format (e.g. DR.dk + BBC/CNN RSS vs. Ground News) and wire into Morning Briefing — wired `DR.dk` (Indland/Udland) + `BBC News` via `python3 .scripts/vault_ops.py news` (2026-12-18)

## Notes

- `DR.dk` (`indland`/`udland` RSS) and `BBC News` (Google News `site:bbc.com/news` RSS) are fetched by `python3 .scripts/vault_ops.py news --limit 3` during Morning Briefing and summarized under `## News` in `Daily/YYYY-MM-DD.md`.

---
[[Home]] · [[INDEX]]


this project can be counted as completed