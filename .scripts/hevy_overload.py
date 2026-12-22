#!/usr/bin/env python3
"""Automated Progressive Overload engine for Hevy + Obsidian (Upper/Lower & multi-routine).

Zero-dependency Python 3 script. Reads workout history across ALL sessions from:
  - Hevy Public API (`GET https://api.hevyapp.com/v1/workouts`) when HEVY_API_KEY is set
  - Obsidian notes in `References/Workouts/*.md` as offline fallback

Features:
  - Multi-routine support (default: `Upper` + `Lower` from `.scripts/hevy_config.json`)
  - Cross-workout exercise history (adapts to each routine's working-set count)
  - Double progression with per-exercise rep ranges, increments, weight ladders
    (e.g. cable stacks `5.7 -> 7.9 kg`), and carriage offsets (`41.3 + 5.0 = 46.3 kg`)
  - Distance progression for carries (`Farmers Walk`: distance -> +weight)
  - Bodyweight-only progression (`Hanging Leg Raise`: never adds fake kg)
  - 2-tier layoff / detraining guardrail (`45-89d` hold weight & reset reps; `>=90d` -15% rebuild)
  - Stall detection (3 sessions with no improvement -> -10% micro-deload)
  - Fresh Health Connect recovery guardrail (`<=3d` sync age only)
  - Safe `PUT /v1/routines/{id}`: `GET`s full routine first, preserves warmups,
    supersets, rest timers, template IDs, and unmatched exercises.

Usage:
  python3 .scripts/hevy_overload.py plan [--routine Upper] [--write-note]
  python3 .scripts/hevy_overload.py apply [--routine Upper] [--dry-run] [--write-note]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any
from zoneinfo import ZoneInfo

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
DEFAULT_CONFIG = SCRIPT_DIR / "hevy_config.json"
HEVY_API_BASE = "https://api.hevyapp.com/v1"
TZ = ZoneInfo("Europe/Copenhagen")


@dataclass
class SetPerf:
    weight_kg: float
    reps: int
    distance_m: int | None = None
    set_type: str = "normal"


@dataclass
class ExerciseLog:
    name: str
    sets: list[SetPerf] = field(default_factory=list)


@dataclass
class WorkoutLog:
    date: str
    title: str
    hevy_id: str = ""
    exercises: dict[str, ExerciseLog] = field(default_factory=dict)
    source_rel: str = ""


@dataclass
class RecoveryStatus:
    fresh: bool
    synced_date: str | None
    hold_recommended: bool
    summary: str
    flags: list[str] = field(default_factory=list)


def load_config(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "routines": ["Upper", "Lower"],
            "default_rep_range": [6, 10],
            "default_increment_kg": 2.5,
            "stall_sessions": 3,
            "deload_factor": 0.9,
            "layoff_hold_days": 45,
            "layoff_deload_days": 90,
            "layoff_deload_factor": 0.85,
            "recovery_max_age_days": 3,
            "routine_exercises": {},
            "exercise_rules": {},
        }
    return json.loads(path.read_text(encoding="utf-8"))


def get_api_key() -> str:
    key = os.environ.get("HEVY_API_KEY", "").strip()
    if key:
        return key
    env_file = pathlib.Path.home() / ".config" / "obsidian-brain" / "env"
    if env_file.exists():
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if line.startswith("HEVY_API_KEY="):
                val = line.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    return val
    return ""


def hevy_request(method: str, path: str, api_key: str, payload: dict[str, Any] | None = None) -> Any:
    url = f"{HEVY_API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "api-key": api_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "obsidian-hevy-overload/2.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Hevy API {method} {path} failed ({exc.code}): {body[:300]}") from exc


def round_to_step(value: float, step: float) -> float:
    if step <= 0:
        return round(value, 1)
    return round(round(value / step) * step, 2)


def bump_weight(current: float, rule: dict[str, Any], default_step: float) -> float:
    ladder = rule.get("weight_ladder")
    if isinstance(ladder, list) and ladder:
        vals = sorted(float(x) for x in ladder)
        for v in vals:
            if v > current + 0.05:
                return v
        return round(current + float(rule.get("increment_kg", default_step)), 2)
    step = float(rule.get("increment_kg", default_step))
    if rule.get("preserve_offset"):
        return round(current + step, 2)
    return round_to_step(current + step, step)


def reduce_weight(current: float, factor: float, rule: dict[str, Any], default_step: float) -> float:
    if current <= 0:
        return 0.0
    target = current * factor
    ladder = rule.get("weight_ladder")
    if isinstance(ladder, list) and ladder:
        vals = sorted(float(x) for x in ladder)
        below = [v for v in vals if v <= target + 0.05]
        if below:
            return below[-1]
        return vals[0]
    step = float(rule.get("increment_kg", default_step))
    if rule.get("preserve_offset"):
        # Step down in multiples of step while keeping carriage offset (e.g. 41.3 -> 36.3)
        steps_down = max(1, round((current - target) / step))
        return max(0.0, round(current - steps_down * step, 2))
    reduced = max(0.0, round_to_step(target, step))
    if reduced >= current:
        reduced = max(0.0, round(current - step, 2))
    return reduced


def fmt_weight(kg: float) -> str:
    if abs(kg) < 1e-6:
        return "BW"
    if float(kg).is_integer():
        return f"{int(kg)} kg"
    return f"{kg:g} kg"


def parse_workout_md(path: pathlib.Path, root: pathlib.Path) -> WorkoutLog | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    end_fm = text.find("\n---", 3)
    if end_fm == -1:
        return None
    fm_block = text[3:end_fm]
    body = text[end_fm + 4 :]

    fm: dict[str, str] = {}
    for line in fm_block.splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            fm[m.group(1).strip()] = m.group(2).strip().strip('"').strip("'")
    if fm.get("type") != "workout":
        return None
    date_s = fm.get("date", "")
    title = fm.get("title", path.stem)
    if not date_s:
        return None

    wl = WorkoutLog(
        date=date_s[:10],
        title=title,
        hevy_id=fm.get("hevy_id", ""),
        source_rel=path.relative_to(root).as_posix(),
    )

    current_ex: ExerciseLog | None = None
    for raw in body.splitlines():
        line = raw.strip()
        m_h = re.match(r"^##\s+(.+)$", line)
        if m_h:
            ex_name = m_h.group(1).strip()
            current_ex = ExerciseLog(name=ex_name)
            wl.exercises[ex_name.lower()] = current_ex
            continue
        if current_ex is None:
            continue
        if "(warmup)" in line.lower():
            continue
        m_set = re.match(r"^[-*]\s*(?:\d+\.\s*)?([0-9.]+)\s*kg\s*[×xX]\s*(\d+)\s*(m)?", line)
        if m_set:
            kg = float(m_set.group(1))
            val = int(m_set.group(2))
            is_dist = bool(m_set.group(3))
            current_ex.sets.append(
                SetPerf(
                    weight_kg=kg,
                    reps=0 if is_dist else val,
                    distance_m=val if is_dist else None,
                    set_type="normal",
                )
            )
    return wl


def load_all_workouts_from_vault(root: pathlib.Path) -> list[WorkoutLog]:
    workouts_dir = root / "References" / "Workouts"
    if not workouts_dir.exists():
        return []
    logs: list[WorkoutLog] = []
    for p in sorted(workouts_dir.glob("*.md")):
        wl = parse_workout_md(p, root)
        if wl is not None:
            logs.append(wl)
    logs.sort(key=lambda w: (w.date, w.source_rel))
    return logs


def load_recent_workouts_from_api(api_key: str, max_pages: int = 8) -> list[WorkoutLog]:
    logs: list[WorkoutLog] = []
    for page in range(1, max_pages + 1):
        resp = hevy_request("GET", f"/workouts?page={page}&pageSize=10", api_key)
        raw_list = resp.get("workouts") or []
        if not raw_list:
            break
        for w in raw_list:
            title = str(w.get("title") or "").strip()
            start_time = str(w.get("start_time") or "")
            wl = WorkoutLog(date=start_time[:10], title=title, hevy_id=str(w.get("id") or ""))
            for ex in w.get("exercises") or []:
                ex_name = str(ex.get("title") or "").strip()
                if not ex_name:
                    continue
                ex_log = ExerciseLog(name=ex_name)
                for s in ex.get("sets") or []:
                    if str(s.get("type") or "normal") == "warmup":
                        continue
                    kg = float(s.get("weight_kg") or 0.0)
                    reps = int(s.get("reps") or 0)
                    dist = s.get("distance_meters")
                    dist_m = int(dist) if dist is not None else None
                    ex_log.sets.append(SetPerf(weight_kg=kg, reps=reps, distance_m=dist_m, set_type=str(s.get("type") or "normal")))
                if ex_log.sets:
                    wl.exercises[ex_name.lower()] = ex_log
            logs.append(wl)
        if page >= int(resp.get("page_count") or 1):
            break
    logs.sort(key=lambda w: (w.date, w.hevy_id))
    return logs


def merge_workouts(vault_logs: list[WorkoutLog], api_logs: list[WorkoutLog]) -> list[WorkoutLog]:
    """Merge full vault history with fresh API workouts (API wins on matching hevy_id)."""
    by_id: dict[str, WorkoutLog] = {}
    extras: list[WorkoutLog] = []
    for w in vault_logs:
        if w.hevy_id:
            by_id[w.hevy_id] = w
        else:
            extras.append(w)
    for w in api_logs:
        if w.hevy_id:
            by_id[w.hevy_id] = w
        else:
            extras.append(w)
    merged = list(by_id.values()) + extras
    merged.sort(key=lambda w: (w.date, w.hevy_id or w.source_rel))
    return merged


def read_recovery_status(root: pathlib.Path, max_age_days: int = 3) -> RecoveryStatus:
    """Read Health Metrics Log snapshot; ignore flags if sync is stale."""
    log_path = root / "Health Metrics Log.md"
    if not log_path.exists():
        return RecoveryStatus(False, None, False, "Health Metrics Log not found")

    text = log_path.read_text(encoding="utf-8")
    m_sync = re.search(r"Last synced[^\n]*?\*\*(\d{4}-\d{2}-\d{2})", text)
    synced_date = m_sync.group(1) if m_sync else None
    today = dt.datetime.now(TZ).date()
    fresh = False
    age_days: int | None = None
    if synced_date:
        try:
            age_days = (today - dt.date.fromisoformat(synced_date)).days
            fresh = age_days <= max_age_days
        except ValueError:
            fresh = False

    flags: list[str] = []
    m_sleep = re.search(r"\*\*Sleep:\*\*\s*\*\*([0-9.]+)\s*h/night\*\*", text)
    if m_sleep and float(m_sleep.group(1)) < 6.0:
        flags.append(f"Sleep {m_sleep.group(1)}h < 6.0h")
    m_rhr = re.search(r"\*\*Resting HR:\*\*.*?\(([+-][0-9.]+)\s*bpm\s*vs", text)
    if m_rhr and float(m_rhr.group(1)) >= 3.0:
        flags.append(f"RHR {m_rhr.group(1)} bpm")
    m_hrv = re.search(r"\*\*HRV \(RMSSD\):\*\*.*?([+-][0-9]+)%\s*vs", text)
    if m_hrv and int(m_hrv.group(1)) <= -10:
        flags.append(f"HRV {m_hrv.group(1)}% vs 4-wk avg")
    m_temp = re.search(r"\*\*Skin Temp Delta:\*\*\s*\*\*([+-][0-9.]+)°C\*\*", text)
    if m_temp and float(m_temp.group(1)) >= 0.5:
        flags.append(f"Temp Δ {m_temp.group(1)}°C")

    if not fresh:
        age_lbl = f"{age_days}d old" if age_days is not None else "unknown age"
        return RecoveryStatus(
            fresh=False,
            synced_date=synced_date,
            hold_recommended=False,
            summary=f"Weekly snapshot stale ({synced_date or 'none'}, {age_lbl}) — using pure double progression",
            flags=flags,
        )

    if flags:
        return RecoveryStatus(
            fresh=True,
            synced_date=synced_date,
            hold_recommended=True,
            summary=f"Recovery caution ({', '.join(flags)}) — holding loads instead of bumping",
            flags=flags,
        )
    return RecoveryStatus(
        fresh=True,
        synced_date=synced_date,
        hold_recommended=False,
        summary=f"Recovered (synced {synced_date}) — normal progression",
        flags=[],
    )


def get_rule_for_exercise(name: str, cfg: dict[str, Any]) -> dict[str, Any]:
    rules = cfg.get("exercise_rules") or {}
    norm = name.lower().strip()
    for k, v in rules.items():
        if k.lower().strip() == norm:
            return dict(v)
    for k, v in rules.items():
        if k.lower().strip() in norm or norm in k.lower().strip():
            return dict(v)
    inc = float(cfg.get("default_increment_kg", 2.5))
    if "dumbbell" in norm or "(db)" in norm:
        inc = 2.0
    elif "machine" in norm or "cable" in norm or "leg press" in norm:
        inc = 5.0
    return {
        "mode": "double",
        "rep_range": list(cfg.get("default_rep_range", [6, 10])),
        "increment_kg": inc,
    }


def _epley_score(sets: list[SetPerf]) -> float:
    if not sets:
        return 0.0
    best = 0.0
    for s in sets:
        if s.distance_m is not None:
            score = s.weight_kg * max(1, s.distance_m)
        else:
            eff_w = s.weight_kg if s.weight_kg > 0 else 1.0
            score = eff_w * (1.0 + s.reps / 30.0)
        if score > best:
            best = score
    return best


def _fit_reps_to_set_count(reps: list[int], target_sets: int) -> list[int]:
    if not reps:
        return [0] * target_sets
    if len(reps) >= target_sets:
        return list(reps[:target_sets])
    # Extend with the last working set's reps (realistic fatigue tail)
    return list(reps) + [reps[-1]] * (target_sets - len(reps))


def compute_exercise_target(
    ex_name: str,
    history: list[tuple[str, list[SetPerf]]],
    cfg: dict[str, Any],
    recovery: RecoveryStatus,
    target_set_count: int | None = None,
    today: dt.date | None = None,
) -> dict[str, Any]:
    """Compute next session prescription for a single exercise."""
    rule = get_rule_for_exercise(ex_name, cfg)
    mode = str(rule.get("mode") or "double")
    default_step = float(cfg.get("default_increment_kg", 2.5))
    stall_n = int(cfg.get("stall_sessions", 3))
    deload_factor = float(cfg.get("deload_factor", 0.9))
    layoff_hold = int(cfg.get("layoff_hold_days", 45))
    layoff_deload = int(cfg.get("layoff_deload_days", 90))
    layoff_factor = float(cfg.get("layoff_deload_factor", 0.85))
    ref_today = today or dt.datetime.now(TZ).date()

    last_date, last_sets = history[-1]
    set_count = max(1, target_set_count or len(last_sets))
    max_w = max(s.weight_kg for s in last_sets)

    days_since = 0
    try:
        days_since = max(0, (ref_today - dt.date.fromisoformat(last_date)).days)
    except ValueError:
        days_since = 0

    # 1. Distance-based carry progression (Farmers Walk)
    if mode == "distance":
        d_min, d_max = rule.get("distance_range_m", [30, 60])
        d_step = int(rule.get("distance_step_m", 10))
        known_dists = [s.distance_m for s in last_sets if s.distance_m and s.distance_m > 0]
        if not known_dists:
            return {
                "exercise": ex_name,
                "mode": "distance",
                "last_date": last_date,
                "last_summary": f"{fmt_weight(max_w)} × (no dist)",
                "target_sets": [{"weight_kg": max_w, "reps": None, "distance_meters": int(d_min)} for _ in range(set_count)],
                "target_summary": f"{fmt_weight(max_w)} × {d_min}m (×{set_count})",
                "reason": "Log carry distance in Hevy to auto-progress",
                "note": f"Target: {fmt_weight(max_w)} × {d_min}m (×{set_count})",
            }
        min_d = min(known_dists)
        if recovery.hold_recommended:
            next_w, next_d = max_w, min_d
            reason = f"Recovery hold ({', '.join(recovery.flags)})"
        elif days_since >= layoff_deload:
            next_w = reduce_weight(max_w, layoff_factor, rule, default_step)
            next_d = int(d_min)
            reason = f"{days_since}d break → rebuild at {fmt_weight(next_w)} × {d_min}m"
        elif days_since >= layoff_hold:
            next_w, next_d = max_w, min_d
            reason = f"{days_since}d break → hold {fmt_weight(max_w)} × {min_d}m"
        elif min_d >= d_max:
            next_w = bump_weight(max_w, rule, default_step)
            next_d = int(d_min)
            reason = f"Hit {d_max}m → bump to {fmt_weight(next_w)}, reset to {d_min}m"
        else:
            next_w = max_w
            next_d = min(int(d_max), min_d + d_step)
            reason = f"Add +{d_step}m toward {d_max}m"
        target_sets = [{"weight_kg": next_w, "reps": None, "distance_meters": next_d} for _ in range(set_count)]
        t_sum = f"{fmt_weight(next_w)} × {next_d}m (×{set_count})"
        return {
            "exercise": ex_name,
            "mode": "distance",
            "last_date": last_date,
            "last_summary": f"{fmt_weight(max_w)} × {', '.join(f'{d}m' for d in known_dists)}",
            "target_sets": target_sets,
            "target_summary": t_sum,
            "reason": reason,
            "note": f"Target: {t_sum} ({reason})",
        }

    # 2. Bodyweight-only progression (e.g. Hanging Leg Raise)
    rep_lo, rep_hi = (int(x) for x in rule.get("rep_range", cfg.get("default_rep_range", [8, 12])))
    raw_reps = [s.reps for s in last_sets]
    fitted_reps = _fit_reps_to_set_count(raw_reps, set_count)
    last_summary = f"{fmt_weight(max_w)} × {', '.join(str(r) for r in raw_reps)}"

    if mode == "bodyweight":
        if recovery.hold_recommended:
            next_reps = fitted_reps
            reason = f"Recovery hold ({', '.join(recovery.flags)})"
        elif days_since >= layoff_hold:
            next_reps = [rep_lo] * set_count
            reason = f"{days_since}d break → rebuild cleanly at {rep_lo} reps"
        elif all(r >= rep_hi for r in fitted_reps):
            next_reps = [rep_hi] * set_count
            reason = f"Hit {rep_hi} across all sets → slow eccentric or harder variation"
        else:
            next_reps = list(fitted_reps)
            cands = [i for i, r in enumerate(next_reps) if r < rep_hi]
            if cands:
                idx = min(cands, key=lambda i: (next_reps[i], i))
                next_reps[idx] += 1
            reason = f"Add +1 rep toward {rep_hi} across {set_count} sets"
        target_sets = [{"weight_kg": None, "reps": r, "distance_meters": None} for r in next_reps]
        t_sum = f"BW × {', '.join(str(r) for r in next_reps)}"
        return {
            "exercise": ex_name,
            "mode": "bodyweight",
            "rep_range": [rep_lo, rep_hi],
            "last_date": last_date,
            "last_summary": last_summary,
            "target_sets": target_sets,
            "target_summary": t_sum,
            "reason": reason,
            "note": f"Target: {t_sum} (last {last_date}: {last_summary})",
        }

    # 3. Standard double progression (barbell, dumbbell, cable, weighted BW, machine)
    stalled = False
    if len(history) >= stall_n and days_since < layoff_hold:
        recent = history[-stall_n:]
        scores = [_epley_score(sets) for _, sets in recent]
        weights = [max(s.weight_kg for s in sets) for _, sets in recent]
        if max(weights) == min(weights) and scores[-1] <= scores[0] + 1e-6:
            stalled = True

    if recovery.hold_recommended:
        next_sets = [{"weight_kg": max_w, "reps": r, "distance_meters": None} for r in fitted_reps]
        reason = f"Recovery hold ({', '.join(recovery.flags)})"
    elif days_since >= layoff_deload and max_w > 0:
        re_w = reduce_weight(max_w, layoff_factor, rule, default_step)
        next_sets = [{"weight_kg": re_w, "reps": rep_lo, "distance_meters": None} for _ in range(set_count)]
        reason = f"{days_since}d break → -15% return-to-lift ({fmt_weight(re_w)} × {rep_lo})"
    elif days_since >= layoff_hold:
        next_sets = [{"weight_kg": max_w, "reps": rep_lo, "distance_meters": None} for _ in range(set_count)]
        reason = f"{days_since}d break → hold {fmt_weight(max_w)}, rebuild {rep_lo}–{rep_hi}"
    elif stalled and max_w > 0:
        deload_w = reduce_weight(max_w, deload_factor, rule, default_step)
        next_sets = [{"weight_kg": deload_w, "reps": rep_lo, "distance_meters": None} for _ in range(set_count)]
        reason = f"Stall ({stall_n} sessions) → deload {fmt_weight(deload_w)} × {rep_lo}"
    elif all(r >= rep_hi for r in fitted_reps) and all(s.weight_kg >= max_w for s in last_sets):
        next_w = bump_weight(max_w, rule, default_step)
        next_sets = [{"weight_kg": next_w, "reps": rep_lo, "distance_meters": None} for _ in range(set_count)]
        reason = f"All sets ≥ {rep_hi} → bump to {fmt_weight(next_w)}, reset to {rep_lo}"
    elif min(fitted_reps) < rep_lo and max_w > 0:
        target_reps = list(fitted_reps)
        low_i = target_reps.index(min(target_reps))
        target_reps[low_i] = min(rep_hi, target_reps[low_i] + 1)
        next_sets = [{"weight_kg": max_w, "reps": tr, "distance_meters": None} for tr in target_reps]
        reason = f"Build into {rep_lo}–{rep_hi} range (+1 rep on lowest set)"
    else:
        target_reps = list(fitted_reps)
        cands = [i for i, r in enumerate(target_reps) if r < rep_hi]
        if cands:
            low_i = min(cands, key=lambda i: (target_reps[i], i))
            target_reps[low_i] += 1
        next_sets = [{"weight_kg": max_w, "reps": tr, "distance_meters": None} for tr in target_reps]
        reason = f"Add +1 rep toward {rep_hi} across {set_count} sets"

    t_w = next_sets[0]["weight_kg"]
    t_reps = ", ".join(str(s["reps"]) for s in next_sets)
    t_summary = f"{fmt_weight(t_w)} × {t_reps}"
    return {
        "exercise": ex_name,
        "mode": "double",
        "rep_range": [rep_lo, rep_hi],
        "last_date": last_date,
        "last_summary": last_summary,
        "target_sets": next_sets,
        "target_summary": t_summary,
        "reason": reason,
        "note": f"Target: {t_summary} (last {last_date}: {last_summary})",
    }


def exercise_history_across_workouts(
    workouts: list[WorkoutLog], ex_name: str
) -> list[tuple[str, list[SetPerf]]]:
    key = ex_name.lower().strip()
    out: list[tuple[str, list[SetPerf]]] = []
    for w in workouts:
        ex = w.exercises.get(key)
        if ex and ex.sets:
            out.append((w.date, ex.sets))
    return out


def fetch_hevy_routines_by_title(api_key: str) -> dict[str, dict[str, Any]]:
    resp = hevy_request("GET", "/routines?page=1&pageSize=10", api_key)
    out: dict[str, dict[str, Any]] = {}
    for r in resp.get("routines") or []:
        t = str(r.get("title") or "").strip()
        if t:
            out[t.lower()] = r
    return out


def build_routine_plan(
    routine_title: str,
    workouts: list[WorkoutLog],
    cfg: dict[str, Any],
    recovery: RecoveryStatus,
    hevy_routine: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    specs: list[tuple[str, int]] = []
    if hevy_routine:
        for ex in hevy_routine.get("exercises") or []:
            name = str(ex.get("title") or "").strip()
            normal_sets = [s for s in (ex.get("sets") or []) if str(s.get("type") or "normal") != "warmup"]
            if name:
                specs.append((name, max(1, len(normal_sets))))
    else:
        cfg_map = cfg.get("routine_exercises") or {}
        raw_specs = cfg_map.get(routine_title) or []
        for item in raw_specs:
            specs.append((str(item["name"]), int(item.get("sets", 3))))
        if not specs:
            # Fallback to latest workout matching routine_title
            matching = [w for w in workouts if routine_title.lower() in w.title.lower()]
            if matching:
                for ex in matching[-1].exercises.values():
                    specs.append((ex.name, max(1, len(ex.sets))))

    targets: list[dict[str, Any]] = []
    for ex_name, set_count in specs:
        hist = exercise_history_across_workouts(workouts, ex_name)
        if not hist:
            continue
        targets.append(
            compute_exercise_target(
                ex_name, hist, cfg, recovery, target_set_count=set_count
            )
        )
    return targets


def apply_to_hevy_routine(
    api_key: str,
    routine_summary: dict[str, Any],
    targets: list[dict[str, Any]],
    dry_run: bool = False,
) -> tuple[bool, str]:
    routine_id = str(routine_summary["id"])
    full_resp = hevy_request("GET", f"/routines/{urllib.parse.quote(routine_id, safe='')}", api_key)
    routine = full_resp.get("routine") or full_resp
    target_by_name = {t["exercise"].lower().strip(): t for t in targets}

    updated_exercises: list[dict[str, Any]] = []
    changed: list[str] = []
    for ex in routine.get("exercises") or []:
        ex_title = str(ex.get("title") or "").strip()
        ex_payload: dict[str, Any] = {
            "exercise_template_id": ex["exercise_template_id"],
            "superset_id": ex.get("superset_id"),
            "rest_seconds": ex.get("rest_seconds"),
            "notes": ex.get("notes"),
            "sets": [],
        }
        t = target_by_name.get(ex_title.lower())
        t_idx = 0
        for s in ex.get("sets") or []:
            s_type = str(s.get("type") or "normal")
            s_out: dict[str, Any] = {
                "type": s_type,
                "weight_kg": s.get("weight_kg"),
                "reps": s.get("reps"),
                "distance_meters": s.get("distance_meters"),
                "duration_seconds": s.get("duration_seconds"),
            }
            if t and s_type != "warmup" and t_idx < len(t["target_sets"]):
                ts = t["target_sets"][t_idx]
                s_out["weight_kg"] = ts["weight_kg"]
                if ts.get("distance_meters") is not None:
                    s_out["distance_meters"] = ts["distance_meters"]
                    s_out["reps"] = None
                else:
                    s_out["reps"] = ts["reps"]
                t_idx += 1
            ex_payload["sets"].append(s_out)

        if t and t_idx > 0:
            ex_payload["notes"] = t["note"]
            changed.append(f"{ex_title}: {t['target_summary']}")
        updated_exercises.append(ex_payload)

    put_body = {
        "routine": {
            "title": routine.get("title", ""),
            "notes": routine.get("notes"),
            "exercises": updated_exercises,
        }
    }

    if dry_run:
        return True, f"[dry-run] Would update '{routine.get('title')}' ({len(changed)} ex): " + "; ".join(changed)

    hevy_request("PUT", f"/routines/{urllib.parse.quote(routine_id, safe='')}", api_key, put_body)
    return True, f"Updated '{routine.get('title')}' ({len(changed)} exercises)"


def render_plan_markdown(
    plans_by_routine: list[tuple[str, list[dict[str, Any]], str | None]],
    recovery: RecoveryStatus,
) -> str:
    today_s = dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    split_name = " / ".join(name for name, _, _ in plans_by_routine)
    lines = [
        "---",
        "categories:",
        '  - "[[Health]]"',
        "type: plan",
        "status: active",
        f"updated: {dt.datetime.now(TZ).date().isoformat()}",
        "tags:",
        "  - health",
        "  - training",
        "---",
        "",
        f"# Progressive Overload Plan — {split_name}",
        "",
        "> [!nav]",
        "> [[Home|← Home]] [[Health]] [[Workouts]]",
        "",
        f"*Generated `{today_s} CET` · Model: **Double Progression** (with layoff, stall & recovery guardrails)*",
        "",
        f"- **Recovery check:** {recovery.summary}",
    ]

    for routine_name, targets, sync_msg in plans_by_routine:
        lines.extend(["", f"## {routine_name}"])
        if sync_msg:
            lines.append(f"- **Hevy sync:** {sync_msg}")
        lines.append("")
        if not targets:
            lines.append("- No exercise history found yet.")
            continue
        lines.extend([
            "| Exercise | Last | Next Target | Why |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for t in targets:
            lines.append(
                f"| **{t['exercise']}** | `{t['last_summary']}` (`{t['last_date']}`) | **`{t['target_summary']}`** | {t['reason']} |"
            )

    lines.extend([
        "",
        "## Rules",
        "- Per-exercise rep ranges, increments, cable weight ladders, and layoff thresholds live in `.scripts/hevy_config.json`.",
        "- **Layoff protection:** `45–89d` off holds last weight at bottom of rep range; `≥90d` off applies `-15%` return-to-lift load.",
        "- **Stall protection:** 3 sessions at the same weight with no rep/e1RM gain triggers a `-10%` micro-deload.",
        "- **Recovery hold:** only triggers when `Health Metrics Log.md` was synced within the last 3 days.",
        "",
        "---",
        "[[Home]] · [[Hevy Workout Summary]] · [[Health Metrics Log]]",
        "",
    ])
    return "\n".join(lines)


def resolve_target_routines(args_routine: str | None, cfg: dict[str, Any]) -> list[str]:
    if args_routine:
        return [r.strip() for r in args_routine.split(",") if r.strip()]
    env_r = os.environ.get("HEVY_TARGET_ROUTINES") or os.environ.get("HEVY_TARGET_ROUTINE")
    if env_r:
        return [r.strip() for r in env_r.split(",") if r.strip()]
    if isinstance(cfg.get("routines"), list) and cfg["routines"]:
        return [str(r).strip() for r in cfg["routines"] if str(r).strip()]
    return [str(cfg.get("routine_title") or "Upper")]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hevy automated progressive overload planner & routine updater")
    parser.add_argument("--root", type=pathlib.Path, default=DEFAULT_ROOT, help="Vault root directory")
    parser.add_argument("--config", type=pathlib.Path, default=DEFAULT_CONFIG, help="JSON rules config")
    parser.add_argument("--routine", default=None, help="Comma-separated routine title(s) (default: from config)")
    parser.add_argument("--source", choices=("auto", "vault", "api"), default="auto", help="Workout history source")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Compute next workout targets")
    p_plan.add_argument("--write-note", action="store_true", help="Write Progressive Overload Plan.md")
    p_plan.add_argument("--json", action="store_true", help="Emit JSON output")

    p_apply = sub.add_parser("apply", help="Compute targets and PUT updated routine(s) to Hevy API")
    p_apply.add_argument("--dry-run", action="store_true", help="Preview Hevy routine updates without sending PUT")
    p_apply.add_argument("--write-note", action="store_true", help="Also write Progressive Overload Plan.md")

    args = parser.parse_args(argv)
    root = args.root.resolve()
    cfg = load_config(args.config.resolve())
    routine_names = resolve_target_routines(args.routine, cfg)
    recovery = read_recovery_status(root, max_age_days=int(cfg.get("recovery_max_age_days", 3)))

    api_key = get_api_key()
    vault_logs = load_all_workouts_from_vault(root)
    hevy_routines: dict[str, dict[str, Any]] = {}

    if args.source == "api" or (args.source == "auto" and api_key):
        if not api_key:
            print("ERROR: HEVY_API_KEY not set.", file=sys.stderr)
            return 1
        api_logs = load_recent_workouts_from_api(api_key, max_pages=8)
        workouts = merge_workouts(vault_logs, api_logs)
        hevy_routines = fetch_hevy_routines_by_title(api_key)
    else:
        workouts = vault_logs

    plans_out: list[tuple[str, list[dict[str, Any]], str | None]] = []
    all_ok = True

    for rname in routine_names:
        matched_routine = hevy_routines.get(rname.lower())
        if matched_routine is None:
            for k, v in hevy_routines.items():
                if rname.lower() in k:
                    matched_routine = v
                    break
        targets = build_routine_plan(rname, workouts, cfg, recovery, hevy_routine=matched_routine)
        sync_msg: str | None = None
        if args.cmd == "apply":
            if not api_key:
                print("ERROR: HEVY_API_KEY not set.", file=sys.stderr)
                return 1
            if matched_routine is None:
                avail = ", ".join(str(v.get("title")) for v in hevy_routines.values()) or "(none)"
                sync_msg = f"Routine '{rname}' not found in Hevy (available: {avail})"
                all_ok = False
            else:
                ok, sync_msg = apply_to_hevy_routine(api_key, matched_routine, targets, dry_run=args.dry_run)
                if not ok:
                    all_ok = False
            print(f"[hevy-overload] {sync_msg}")
        plans_out.append((rname, targets, sync_msg))

    if args.cmd == "plan" and args.json:
        print(
            json.dumps(
                {
                    "routines": {name: t for name, t, _ in plans_out},
                    "recovery": recovery.__dict__,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    md = render_plan_markdown(plans_out, recovery)
    if args.write_note:
        dest = root / "Progressive Overload Plan.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(md, encoding="utf-8")
        total_ex = sum(len(t) for _, t, _ in plans_out)
        print(f"[hevy-overload] Wrote {dest.relative_to(root).as_posix()} ({len(plans_out)} routine(s), {total_ex} exercise(s))")
    elif args.cmd == "plan":
        sys.stdout.write(md)

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
