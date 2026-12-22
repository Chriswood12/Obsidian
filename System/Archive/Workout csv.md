---
type: note
status: archived
archived: 2026-12-22
updated: 2026-12-22
tags:
  - health
---

# Workout csv (Hevy API Setup Log)

Superseded by live Hevy API auto-sync (`.scripts/sync_hevy.py` → [[Workouts]]) and automated double progression (`.scripts/hevy_overload.py` → [[Progressive Overload Plan]]).

## Summary of Decision

- Chose **Hevy Pro API** over manual CSV exports or Health Connect-only sessions.
- Initial sync pulled `434` workouts into `Notes/Workouts/` with `_Workouts.base` table view.
- `HEVY_API_KEY` stored in VPS `~/.config/obsidian-brain/env` (never in vault notes or Git).
- VPS runs `obsidian-hevy.timer` (every `30m`) and `obsidian-hevy-overload.timer` (daily `07:20`).

---
[[Workouts]] · [[Progressive Overload Plan]] · [[Hevy Workout Summary]] · [[Archive]]
