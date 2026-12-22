---
type: note
status: archived
archived: 2026-12-22
updated: 2026-12-22
---

# Hevy csv

## Parsed summary (`workout_data.csv`, Drive)
- **Lifetime (`2024-02-01` – `2026-12-10`):** **433 workouts**, **7,447 sets**, **2,276.6 tonnes**, avg `51 min` (`166` in 2024 · `171` in 2025 · `96` in 2026).
- **Top PRs:** Deadlift `140 kg × 1`, Squat `130 kg × 1`, Bench `110 kg × 1` (`90 × 8`), Weighted Pull Up `+20 kg × 7`, Weighted Dip `+20 kg × 5`.
- Full breakdown: [[Hevy Workout Summary]].

## Sync status
- Not on VPS: Obsidian Sync is limited to `image, audio, pdf, video`, so `.csv` is skipped.
- **Option 1:** enable *Sync all other types* in Sync settings, then on VPS `ob sync-config --path ~/vault --file-types image,audio,video,pdf,unsupported && systemctl --user restart obsidian-sync`.
- **Option 2 (lighter):** keep CSVs in Drive `Health data/` (next to `Health Connect.zip`, see [[Health Metrics Log]]) and ask `@agent parse workout_data.csv from Drive Health data`.
