---
categories:
  - "[[Health]]"
type: plan
status: active
updated: 2026-12-22
tags:
  - health
  - training
---

# Progressive Overload Plan — Upper / Lower

> [!nav]
> [[Home|← Home]] [[Health]] [[Workouts]]

*Generated `2026-12-22 13:12 CET` · Model: **Double Progression** (with layoff, stall & recovery guardrails)*

- **Recovery check:** Weekly snapshot stale (2026-12-17, 5d old) — using pure double progression

## Upper
- **Hevy sync:** Updated 'Upper' (6 exercises)

| Exercise | Last | Next Target | Why |
| :--- | :--- | :--- | :--- |
| **Pull Up (Weighted)** | `20 kg × 8, 5, 3` (`2026-12-22`) | **`20 kg × 8, 5, 4`** | Build into 6–8 range (+1 rep on lowest set) |
| **Triceps Dip (Weighted)** | `BW × 8, 8, 8` (`2026-12-22`) | **`2.5 kg × 6, 6, 6`** | All sets ≥ 8 → bump to 2.5 kg, reset to 6 |
| **Iso-Lateral Row (Machine)** | `102.6 kg × 4, 5` (`2026-12-22`) | **`102.6 kg × 5, 5`** | Build into 6–8 range (+1 rep on lowest set) |
| **Incline Bench Press (Barbell)** | `70 kg × 5, 4` (`2026-12-22`) | **`70 kg × 5, 5`** | Build into 6–8 range (+1 rep on lowest set) |
| **Lateral Raise (Cable)** | `5.7 kg × 10, 10` (`2026-12-22`) | **`5.7 kg × 11, 10`** | Add +1 rep toward 12 across 2 sets |
| **Hammer Curl (Dumbbell)** | `15 kg × 10, 10` (`2026-12-22`) | **`15 kg × 11, 10`** | Add +1 rep toward 12 across 2 sets |

## Lower
- **Hevy sync:** Updated 'Lower' (4 exercises)

| Exercise | Last | Next Target | Why |
| :--- | :--- | :--- | :--- |
| **Squat (Barbell)** | `80 kg × 5, 5, 5` (`2026-02-18`) | **`67.5 kg × 3, 3, 3`** | 307d break → -15% return-to-lift (67.5 kg × 3) |
| **Romanian Deadlift (Dumbbell)** | `24 kg × 11, 8` (`2026-12-21`) | **`24 kg × 11, 9, 8`** | Add +1 rep toward 12 across 3 sets |
| **Farmers Walk** | `48 kg × 44m, 44m` (`2026-12-21`) | **`48 kg × 54m (×3)`** | Add +10m toward 60m |
| **Hanging Leg Raise** | `BW × 10, 10` (`2026-05-15`) | **`BW × 8, 8, 8`** | 221d break → rebuild cleanly at 8 reps |

## Rules
- Per-exercise rep ranges, increments, cable weight ladders, and layoff thresholds live in `.scripts/hevy_config.json`.
- **Layoff protection:** `45–89d` off holds last weight at bottom of rep range; `≥90d` off applies `-15%` return-to-lift load.
- **Stall protection:** 3 sessions at the same weight with no rep/e1RM gain triggers a `-10%` micro-deload.
- **Recovery hold:** only triggers when `Health Metrics Log.md` was synced within the last 3 days.

---
[[Home]] · [[Hevy Workout Summary]] · [[Health Metrics Log]]
