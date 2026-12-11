#!/usr/bin/env python3
"""Parse an Android Health Connect SQLite export (.zip or .db) into Obsidian Markdown.

Stdlib-only script that deduplicates overlapping sources (Fitbit primary for steps,
distance, calories, sleep, and vitals; Hevy preferred for overlapping strength sessions),
updates the managed block inside `03 Resources/Health Metrics Log.md`, and optionally
writes a weekly `## Health Snapshot` Markdown snippet for `Reviews/YYYY-MM-DD Weekly Review.md`.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sqlite3
import tempfile
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

STAGE_AWAKE = 1
STAGE_SLEEPING = 2
STAGE_LIGHT = 4
STAGE_DEEP = 5
STAGE_REM = 6
ASLEEP_STAGES = {STAGE_SLEEPING, STAGE_LIGHT, STAGE_DEEP, STAGE_REM}

EXERCISE_FALLBACK_TITLES = {
    4: "Bike",
    45: "Strength training",
    53: "Walk",
    56: "Running",
    58: "Racket sports",
}

MARK_START = "<!-- HEALTH-DATA:START -->"
MARK_END = "<!-- HEALTH-DATA:END -->"
OVERLAP_PAD_MS = 15 * 60 * 1000  # ±15 minutes


@dataclass
class WorkoutSession:
    start_ms: int
    end_ms: int
    start_dt: datetime.datetime
    date: datetime.date
    duration_min: float
    exercise_type: int
    title: str
    app_id: int
    source_label: str
    category: str  # "strength", "walk", "sport"
    is_hevy: bool
    is_fitbit: bool


def parse_iso_dt(raw: str, tz: ZoneInfo) -> datetime.datetime:
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(tz)


def ms_to_dt(ms: int, tz: ZoneInfo) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(ms / 1000.0, tz=datetime.timezone.utc).astimezone(tz)


def mean(vals: list[float]) -> float | None:
    return (sum(vals) / len(vals)) if vals else None


def fmt_delta(val: float | None, base: float | None, precision: int = 1, unit: str = "", pct: bool = False) -> str:
    if val is None or base is None:
        return ""
    diff = val - base
    if abs(diff) < (0.05 if precision == 1 else 0.5):
        return " (≈ baseline)"
    sign = "+" if diff > 0 else ""
    diff_s = f"{diff:,.{precision}f}" if precision == 0 else f"{diff:.{precision}f}"
    base_s = f"{base:,.{precision}f}" if precision == 0 else f"{base:.{precision}f}"
    if pct and base != 0:
        p = (diff / base) * 100.0
        return f" ({sign}{diff_s}{unit} / {sign}{p:.0f}% vs 4-wk avg {base_s}{unit})"
    return f" ({sign}{diff_s}{unit} vs 4-wk avg {base_s}{unit})"


def short_sport_label(title: str) -> str:
    t = title.strip().lower()
    if "racket" in t:
        return "racket"
    if "bike" in t or "cycl" in t:
        return "bike"
    if "run" in t:
        return "run"
    if "swim" in t:
        return "swim"
    if "hike" in t:
        return "hike"
    if "yoga" in t:
        return "yoga"
    return t if len(t) <= 16 else "sport"


def deduplicate_workouts(sessions: list[WorkoutSession]) -> list[WorkoutSession]:
    """Keep Hevy over overlapping Fitbit strength/sport sessions within ±15 minutes."""
    ordered = sorted(sessions, key=lambda s: (s.start_ms, 0 if s.is_hevy else 1, -s.duration_min))
    kept: list[WorkoutSession] = []

    for curr in ordered:
        matched_idx: int | None = None
        for idx, prev in enumerate(kept):
            if curr.app_id == prev.app_id:
                continue
            overlaps = (
                curr.start_ms < prev.end_ms + OVERLAP_PAD_MS
                and prev.start_ms < curr.end_ms + OVERLAP_PAD_MS
            )
            if not overlaps:
                continue
            both_strength = curr.exercise_type == 45 and prev.exercise_type == 45
            hevy_vs_fitbit = (
                (curr.is_hevy and prev.is_fitbit and prev.exercise_type in (45, 58))
                or (prev.is_hevy and curr.is_fitbit and curr.exercise_type in (45, 58))
            )
            if both_strength or hevy_vs_fitbit:
                matched_idx = idx
                break

        if matched_idx is None:
            kept.append(curr)
        else:
            prev = kept[matched_idx]
            if curr.is_hevy and not prev.is_hevy:
                kept[matched_idx] = curr
            elif prev.is_hevy and not curr.is_hevy:
                continue
            else:
                # Prefer a non-generic title or longer duration
                prev_generic = prev.title in EXERCISE_FALLBACK_TITLES.values() or prev.title == "Workout"
                curr_generic = curr.title in EXERCISE_FALLBACK_TITLES.values() or curr.title == "Workout"
                if prev_generic and not curr_generic:
                    kept[matched_idx] = curr
                elif curr_generic == prev_generic and curr.duration_min > prev.duration_min:
                    kept[matched_idx] = curr

    kept.sort(key=lambda s: s.start_ms)
    return kept


def load_health_data(
    db_path: Path,
    tz: ZoneInfo,
    export_dt_override: datetime.datetime | None,
) -> dict[str, Any]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = con.cursor()

    tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

    # 1. Dynamic application lookup
    app_rows = cur.execute("SELECT row_id, package_name, app_name FROM application_info_table").fetchall()
    fitbit_ids: set[int] = set()
    hevy_ids: set[int] = set()
    fit_ids: set[int] = set()
    phone_ids: set[int] = set()
    source_labels: dict[int, str] = {}

    for row_id, pkg, app_name in app_rows:
        pkg_s = pkg or ""
        if pkg_s == "com.fitbit.FitbitMobile":
            fitbit_ids.add(row_id)
            source_labels[row_id] = "Fitbit"
        elif pkg_s == "com.hevy":
            hevy_ids.add(row_id)
            source_labels[row_id] = "Hevy"
        elif pkg_s == "com.google.android.apps.fitness":
            fit_ids.add(row_id)
            source_labels[row_id] = "Google Fit"
        elif pkg_s.startswith("com.android.healthconnect.phone"):
            phone_ids.add(row_id)
            source_labels[row_id] = "Pixel 9a"
        else:
            source_labels[row_id] = app_name or pkg_s or f"App {row_id}"

    # Determine export timestamp if not provided
    if export_dt_override is not None:
        export_dt = export_dt_override
    else:
        max_ms = 0
        for tbl, col in (
            ("steps_record_table", "start_time"),
            ("heart_rate_record_table", "start_time"),
            ("sleep_session_record_table", "end_time"),
            ("exercise_session_record_table", "end_time"),
        ):
            if tbl in tables:
                val = cur.execute(f'SELECT MAX("{col}") FROM "{tbl}"').fetchone()[0]
                if val and val > max_ms:
                    max_ms = int(val)
        export_dt = ms_to_dt(max_ms, tz) if max_ms else datetime.datetime.now(tz)

    export_date = export_dt.date()
    is_partial_day = export_dt.hour < 22

    # 2. Steps (Fitbit primary, else max single app)
    steps_by_day_app: dict[datetime.date, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    if "steps_record_table" in tables:
        for st_ms, cnt, aid in cur.execute(
            "SELECT start_time, count, app_info_id FROM steps_record_table "
            "WHERE start_time IS NOT NULL AND count IS NOT NULL"
        ).fetchall():
            d = ms_to_dt(st_ms, tz).date()
            steps_by_day_app[d][aid] += int(cnt)

    daily_steps: dict[datetime.date, int] = {}
    for d, per_app in steps_by_day_app.items():
        fb = sum(v for aid, v in per_app.items() if aid in fitbit_ids)
        if fb > 0:
            daily_steps[d] = fb
        else:
            vals = [v for v in per_app.values() if v > 0]
            if vals:
                daily_steps[d] = max(vals)

    # 3. Distance (meters -> km, Fitbit primary, else max single app)
    dist_by_day_app: dict[datetime.date, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    if "distance_record_table" in tables:
        for st_ms, dist_m, aid in cur.execute(
            "SELECT start_time, distance, app_info_id FROM distance_record_table "
            "WHERE start_time IS NOT NULL AND distance IS NOT NULL"
        ).fetchall():
            d = ms_to_dt(st_ms, tz).date()
            dist_by_day_app[d][aid] += float(dist_m) / 1000.0

    daily_distance_km: dict[datetime.date, float] = {}
    for d, per_app in dist_by_day_app.items():
        fb = sum(v for aid, v in per_app.items() if aid in fitbit_ids)
        if fb > 0:
            daily_distance_km[d] = fb
        else:
            vals = [v for v in per_app.values() if v > 0]
            if vals:
                daily_distance_km[d] = max(vals)

    # 4. Total calories burned (calories -> kcal, Fitbit primary, ignore Hevy-only workout energy)
    kcal_by_day_app: dict[datetime.date, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    if "total_calories_burned_record_table" in tables:
        for st_ms, energy, aid in cur.execute(
            "SELECT start_time, energy, app_info_id FROM total_calories_burned_record_table "
            "WHERE start_time IS NOT NULL AND energy IS NOT NULL"
        ).fetchall():
            d = ms_to_dt(st_ms, tz).date()
            kcal_by_day_app[d][aid] += float(energy) / 1000.0

    daily_kcal: dict[datetime.date, float] = {}
    for d, per_app in kcal_by_day_app.items():
        fb = sum(v for aid, v in per_app.items() if aid in fitbit_ids)
        if fb > 0:
            daily_kcal[d] = fb
        else:
            non_hevy = [v for aid, v in per_app.items() if aid not in hevy_ids and v > 0]
            if non_hevy:
                daily_kcal[d] = max(non_hevy)

    # 5. Sleep sessions + stages (attributed to local wake date end_time; sum naps on same wake date)
    stages_by_session: dict[int, dict[int, float]] = defaultdict(dict)
    if "sleep_stages_table" in tables:
        for parent_key, stage_type, dur_min in cur.execute(
            "SELECT parent_key, stage_type, SUM(stage_end_time - stage_start_time) / 60000.0 "
            "FROM sleep_stages_table GROUP BY parent_key, stage_type"
        ).fetchall():
            if dur_min is not None and dur_min > 0:
                stages_by_session[int(parent_key)][int(stage_type)] = float(dur_min)

    daily_sleep: dict[datetime.date, dict[str, float]] = defaultdict(
        lambda: {"asleep_h": 0.0, "in_bed_h": 0.0, "deep_min": 0.0, "rem_min": 0.0, "light_min": 0.0, "awake_min": 0.0}
    )
    if "sleep_session_record_table" in tables:
        for row_id, st_ms, et_ms in cur.execute(
            "SELECT row_id, start_time, end_time FROM sleep_session_record_table "
            "WHERE start_time IS NOT NULL AND end_time IS NOT NULL"
        ).fetchall():
            wake_date = ms_to_dt(et_ms, tz).date()
            st_map = stages_by_session.get(int(row_id), {})
            in_bed_min = max(0.0, (et_ms - st_ms) / 60000.0)
            if st_map:
                asleep_min = sum(m for st, m in st_map.items() if st in ASLEEP_STAGES)
            else:
                asleep_min = in_bed_min
            rec = daily_sleep[wake_date]
            rec["asleep_h"] += asleep_min / 60.0
            rec["in_bed_h"] += in_bed_min / 60.0
            rec["deep_min"] += st_map.get(STAGE_DEEP, 0.0)
            rec["rem_min"] += st_map.get(STAGE_REM, 0.0)
            rec["light_min"] += st_map.get(STAGE_LIGHT, 0.0)
            rec["awake_min"] += st_map.get(STAGE_AWAKE, 0.0)

    # 6. Resting Heart Rate
    rhr_samples: dict[datetime.date, list[float]] = defaultdict(list)
    if "resting_heart_rate_record_table" in tables:
        for t_ms, bpm in cur.execute(
            "SELECT time, beats_per_minute FROM resting_heart_rate_record_table "
            "WHERE time IS NOT NULL AND beats_per_minute IS NOT NULL"
        ).fetchall():
            rhr_samples[ms_to_dt(t_ms, tz).date()].append(float(bpm))
    daily_rhr = {d: sum(v) / len(v) for d, v in rhr_samples.items() if v}

    # 7. HRV RMSSD (daily mean first, then weekly averages of daily means)
    hrv_samples: dict[datetime.date, list[float]] = defaultdict(list)
    if "heart_rate_variability_rmssd_record_table" in tables:
        for t_ms, ms_val in cur.execute(
            "SELECT time, heart_rate_variability_millis FROM heart_rate_variability_rmssd_record_table "
            "WHERE time IS NOT NULL AND heart_rate_variability_millis IS NOT NULL"
        ).fetchall():
            hrv_samples[ms_to_dt(t_ms, tz).date()].append(float(ms_val))
    daily_hrv = {d: sum(v) / len(v) for d, v in hrv_samples.items() if v}

    # 8. Respiratory rate
    resp_samples: dict[datetime.date, list[float]] = defaultdict(list)
    if "respiratory_rate_record_table" in tables:
        for t_ms, rate in cur.execute(
            "SELECT time, rate FROM respiratory_rate_record_table WHERE time IS NOT NULL AND rate IS NOT NULL"
        ).fetchall():
            resp_samples[ms_to_dt(t_ms, tz).date()].append(float(rate))
    daily_resp = {d: sum(v) / len(v) for d, v in resp_samples.items() if v}

    # 9. Skin temperature delta (attributed to local wake date end_time)
    skin_samples: dict[datetime.date, list[float]] = defaultdict(list)
    if "skin_temperature_record_table" in tables and "skin_temperature_delta_table" in tables:
        for et_ms, delta in cur.execute(
            "SELECT p.end_time, d.delta "
            "FROM skin_temperature_record_table p "
            "JOIN skin_temperature_delta_table d ON d.parent_key = p.row_id "
            "WHERE p.end_time IS NOT NULL AND d.delta IS NOT NULL"
        ).fetchall():
            skin_samples[ms_to_dt(et_ms, tz).date()].append(float(delta))
    daily_skin_delta = {d: sum(v) / len(v) for d, v in skin_samples.items() if v}

    # 10. Workouts (deduplicated)
    raw_workouts: list[WorkoutSession] = []
    if "exercise_session_record_table" in tables:
        for st_ms, et_ms, ex_type, title, aid in cur.execute(
            "SELECT start_time, end_time, exercise_type, title, app_info_id "
            "FROM exercise_session_record_table "
            "WHERE start_time IS NOT NULL AND end_time IS NOT NULL"
        ).fetchall():
            ex_t = int(ex_type) if ex_type is not None else 0
            clean_title = (title or "").strip()
            if not clean_title:
                clean_title = EXERCISE_FALLBACK_TITLES.get(ex_t, "Workout")
            st_dt = ms_to_dt(st_ms, tz)
            dur_min = max(0.0, (et_ms - st_ms) / 60000.0)
            is_hevy = aid in hevy_ids
            is_fitbit = aid in fitbit_ids
            if is_hevy or ex_t == 45:
                cat = "strength"
            elif ex_t == 53 or clean_title.lower() == "walk":
                cat = "walk"
            else:
                cat = "sport"
            raw_workouts.append(
                WorkoutSession(
                    start_ms=int(st_ms),
                    end_ms=int(et_ms),
                    start_dt=st_dt,
                    date=st_dt.date(),
                    duration_min=dur_min,
                    exercise_type=ex_t,
                    title=clean_title,
                    app_id=int(aid),
                    source_label=source_labels.get(int(aid), f"App {aid}"),
                    category=cat,
                    is_hevy=is_hevy,
                    is_fitbit=is_fitbit,
                )
            )
    workouts = deduplicate_workouts(raw_workouts)

    # 11. Nutrition (kcal = energy / 1000.0)
    daily_nutrition: dict[datetime.date, dict[str, Any]] = {}
    if "nutrition_record_table" in tables:
        nut_acc: dict[datetime.date, dict[str, Any]] = defaultdict(
            lambda: {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "entries": 0}
        )
        for st_ms, energy, prot, carb, fat in cur.execute(
            "SELECT start_time, energy, protein, total_carbohydrate, total_fat "
            "FROM nutrition_record_table WHERE start_time IS NOT NULL"
        ).fetchall():
            d = ms_to_dt(st_ms, tz).date()
            rec = nut_acc[d]
            rec["kcal"] += (float(energy) / 1000.0) if energy is not None else 0.0
            rec["protein"] += float(prot) if prot is not None else 0.0
            rec["carbs"] += float(carb) if carb is not None else 0.0
            rec["fat"] += float(fat) if fat is not None else 0.0
            rec["entries"] += 1
        daily_nutrition = dict(nut_acc)

    # 12. Weight (grams -> kg)
    weight_entries: list[tuple[datetime.date, float, str]] = []
    if "weight_record_table" in tables:
        for t_ms, w_g, aid in cur.execute(
            "SELECT time, weight, app_info_id FROM weight_record_table "
            "WHERE time IS NOT NULL AND weight IS NOT NULL ORDER BY time"
        ).fetchall():
            weight_entries.append(
                (ms_to_dt(t_ms, tz).date(), float(w_g) / 1000.0, source_labels.get(int(aid), "Unknown"))
            )

    con.close()

    return {
        "export_dt": export_dt,
        "export_date": export_date,
        "is_partial_day": is_partial_day,
        "daily_steps": daily_steps,
        "daily_distance_km": daily_distance_km,
        "daily_kcal": daily_kcal,
        "daily_sleep": dict(daily_sleep),
        "daily_rhr": daily_rhr,
        "daily_hrv": daily_hrv,
        "daily_resp": daily_resp,
        "daily_skin_delta": daily_skin_delta,
        "workouts": workouts,
        "daily_nutrition": daily_nutrition,
        "weight_entries": weight_entries,
    }


def summarize_window(data: dict[str, Any], start_d: datetime.date, end_d: datetime.date) -> dict[str, Any]:
    export_date: datetime.date = data["export_date"]
    is_partial_day: bool = data["is_partial_day"]

    def in_range(d: datetime.date) -> bool:
        return start_d <= d <= end_d

    def in_completed_activity_range(d: datetime.date) -> bool:
        if not (start_d <= d <= end_d):
            return False
        if is_partial_day and d == export_date:
            return False
        return True

    steps_vals = [v for d, v in data["daily_steps"].items() if in_completed_activity_range(d)]
    dist_vals = [v for d, v in data["daily_distance_km"].items() if in_completed_activity_range(d)]
    kcal_vals = [v for d, v in data["daily_kcal"].items() if in_completed_activity_range(d)]

    sleep_days = [(d, rec) for d, rec in sorted(data["daily_sleep"].items()) if in_range(d)]
    sleep_h_vals = [rec["asleep_h"] for _, rec in sleep_days]
    deep_vals = [rec["deep_min"] for _, rec in sleep_days]
    rem_vals = [rec["rem_min"] for _, rec in sleep_days]

    rhr_vals = [(d, v) for d, v in sorted(data["daily_rhr"].items()) if in_range(d)]
    hrv_vals = [(d, v) for d, v in sorted(data["daily_hrv"].items()) if in_range(d)]
    resp_vals = [(d, v) for d, v in sorted(data["daily_resp"].items()) if in_range(d)]
    skin_vals = [(d, v) for d, v in sorted(data["daily_skin_delta"].items()) if in_range(d)]

    wk_workouts = [w for w in data["workouts"] if in_range(w.date)]
    strength_workouts = [w for w in wk_workouts if w.category == "strength"]
    sport_workouts = [w for w in wk_workouts if w.category == "sport"]
    walk_workouts = [w for w in wk_workouts if w.category == "walk"]

    nut_days = [(d, rec) for d, rec in sorted(data["daily_nutrition"].items()) if in_range(d)]
    weight_in_win = [w for w in data["weight_entries"] if in_range(w[0])]

    return {
        "start_d": start_d,
        "end_d": end_d,
        "steps_avg": mean([float(x) for x in steps_vals]),
        "steps_min": min(steps_vals) if steps_vals else None,
        "steps_max": max(steps_vals) if steps_vals else None,
        "steps_days": len(steps_vals),
        "dist_avg": mean(dist_vals),
        "kcal_avg": mean(kcal_vals),
        "sleep_days": sleep_days,
        "sleep_avg": mean(sleep_h_vals),
        "sleep_min": min(sleep_h_vals) if sleep_h_vals else None,
        "sleep_max": max(sleep_h_vals) if sleep_h_vals else None,
        "deep_avg": mean(deep_vals),
        "rem_avg": mean(rem_vals),
        "rhr_days": rhr_vals,
        "rhr_avg": mean([v for _, v in rhr_vals]),
        "rhr_min": min(v for _, v in rhr_vals) if rhr_vals else None,
        "rhr_max": max(v for _, v in rhr_vals) if rhr_vals else None,
        "hrv_days": hrv_vals,
        "hrv_avg": mean([v for _, v in hrv_vals]),
        "hrv_min": min(v for _, v in hrv_vals) if hrv_vals else None,
        "hrv_max": max(v for _, v in hrv_vals) if hrv_vals else None,
        "resp_avg": mean([v for _, v in resp_vals]),
        "resp_min": min(v for _, v in resp_vals) if resp_vals else None,
        "resp_max": max(v for _, v in resp_vals) if resp_vals else None,
        "skin_avg": mean([v for _, v in skin_vals]),
        "skin_min": min(v for _, v in skin_vals) if skin_vals else None,
        "skin_max": max(v for _, v in skin_vals) if skin_vals else None,
        "strength_workouts": strength_workouts,
        "sport_workouts": sport_workouts,
        "walk_workouts": walk_workouts,
        "nutrition_days": nut_days,
        "weight_entries": weight_in_win,
    }


def format_workout_cell(summary: dict[str, Any]) -> str:
    parts: list[str] = []
    n_str = len(summary["strength_workouts"])
    if n_str:
        parts.append(f"{n_str} strength")
    sport_counts: dict[str, int] = defaultdict(int)
    for w in summary["sport_workouts"]:
        sport_counts[short_sport_label(w.title)] += 1
    for lbl, cnt in sorted(sport_counts.items()):
        parts.append(f"{cnt} {lbl}")
    base = ", ".join(parts) if parts else "0 workouts"
    n_walk = len(summary["walk_workouts"])
    if n_walk:
        suffix = "walk" if n_walk == 1 else "walks"
        return f"{base} (+{n_walk} {suffix})" if parts else f"{n_walk} {suffix}"
    return base


def build_iso_weeks(data: dict[str, Any]) -> list[dict[str, Any]]:
    vital_dates = (
        set(data["daily_sleep"].keys())
        | set(data["daily_rhr"].keys())
        | set(data["daily_hrv"].keys())
        | set(data["daily_skin_delta"].keys())
    )
    if not vital_dates:
        return []
    first_vital = min(vital_dates)
    first_iso = first_vital.isocalendar()
    first_monday = datetime.date.fromisocalendar(first_iso.year, first_iso.week, 1)

    export_date: datetime.date = data["export_date"]
    last_iso = export_date.isocalendar()
    last_monday = datetime.date.fromisocalendar(last_iso.year, last_iso.week, 1)

    weeks: list[dict[str, Any]] = []
    cur_mon = last_monday
    while cur_mon >= first_monday:
        cur_sun = cur_mon + datetime.timedelta(days=6)
        iso = cur_mon.isocalendar()
        is_partial_week = export_date < cur_sun
        label = f"{iso.year}-W{iso.week:02d}{'*' if is_partial_week else ''}"
        summary = summarize_window(data, cur_mon, cur_sun)
        weeks.append({
            "label": label,
            "monday": cur_mon,
            "sunday": cur_sun,
            "is_partial_week": is_partial_week,
            "summary": summary,
        })
        cur_mon -= datetime.timedelta(days=7)
    return weeks


def render_log_block(data: dict[str, Any]) -> str:
    export_dt: datetime.datetime = data["export_dt"]
    export_date: datetime.date = data["export_date"]
    tz_abbr = export_dt.tzname() or "CET"

    win7_start = export_date - datetime.timedelta(days=6)
    base_start = export_date - datetime.timedelta(days=34)
    base_end = export_date - datetime.timedelta(days=7)

    cur7 = summarize_window(data, win7_start, export_date)
    base28 = summarize_window(data, base_start, base_end)

    vital_dates = (
        set(data["daily_sleep"].keys())
        | set(data["daily_rhr"].keys())
        | set(data["daily_hrv"].keys())
    )
    all_dates = (
        vital_dates
        | set(data["daily_steps"].keys())
        | {w.date for w in data["workouts"]}
    )
    earliest_any = min(all_dates).isoformat() if all_dates else export_date.isoformat()
    earliest_vitals = min(vital_dates).isoformat() if vital_dates else export_date.isoformat()

    lines: list[str] = [
        f"*Last synced from Google Drive `Health data/Health Connect.zip`: **{export_dt.strftime('%Y-%m-%d %H:%M')} {tz_abbr}** · Wearable vitals coverage: `{earliest_vitals}` – `{export_date.isoformat()}` (earlier activity/workout logs from `{earliest_any}`).*",
        "",
        f"### Current 7-Day Snapshot (`{win7_start.isoformat()}` – `{export_date.isoformat()}`)",
        "",
    ]

    if cur7["sleep_avg"] is not None:
        deep_s = f"{cur7['deep_avg']:.0f}m" if cur7["deep_avg"] is not None else "—"
        rem_s = f"{cur7['rem_avg']:.0f}m" if cur7["rem_avg"] is not None else "—"
        lines.append(
            f"- **Sleep:** **{cur7['sleep_avg']:.2f} h/night** ({len(cur7['sleep_days'])} nights, range `{cur7['sleep_min']:.2f}–{cur7['sleep_max']:.2f} h`, avg {deep_s} Deep / {rem_s} REM){fmt_delta(cur7['sleep_avg'], base28['sleep_avg'], 2, ' h')}"
        )
    if cur7["steps_avg"] is not None:
        partial_note = f", excl. partial `{export_date.isoformat()}`" if data["is_partial_day"] else ""
        lines.append(
            f"- **Steps:** **{cur7['steps_avg']:,.0f}/day** ({cur7['steps_days']} completed days{partial_note}, range `{cur7['steps_min']:,}–{cur7['steps_max']:,}`){fmt_delta(cur7['steps_avg'], base28['steps_avg'], 0, '')}"
        )
    if cur7["rhr_avg"] is not None:
        lines.append(
            f"- **Resting HR:** **{cur7['rhr_avg']:.1f} bpm** (range `{cur7['rhr_min']:.0f}–{cur7['rhr_max']:.0f}`){fmt_delta(cur7['rhr_avg'], base28['rhr_avg'], 1, ' bpm')}"
        )
    if cur7["hrv_avg"] is not None:
        lines.append(
            f"- **HRV (RMSSD):** **{cur7['hrv_avg']:.1f} ms** (range `{cur7['hrv_min']:.1f}–{cur7['hrv_max']:.1f}`){fmt_delta(cur7['hrv_avg'], base28['hrv_avg'], 1, ' ms', pct=True)}"
        )
    if cur7["skin_avg"] is not None:
        lines.append(
            f"- **Skin Temp Delta:** **{cur7['skin_avg']:+.2f}°C** (range `{cur7['skin_min']:+.2f}` to `{cur7['skin_max']:+.2f}°C`)"
        )
    if cur7["resp_avg"] is not None:
        lines.append(
            f"- **Respiratory Rate:** **{cur7['resp_avg']:.1f} br/min** (range `{cur7['resp_min']:.1f}–{cur7['resp_max']:.1f}`)"
        )
    lines.append(f"- **Workouts (7d):** {format_workout_cell(cur7)}")
    if data["weight_entries"]:
        w_date, w_kg, w_src = data["weight_entries"][-1]
        lines.append(f"- **Latest Logged Weight:** **{w_kg:.1f} kg** (`{w_date.isoformat()}` via {w_src})")

    # Weekly Trends table
    weeks = build_iso_weeks(data)
    lines.extend([
        "",
        "### Weekly Trends (ISO Weeks)",
        "",
        "| Week | Dates | Sleep | Deep / REM | Steps/d | Workouts | RHR | HRV | Temp Δ |",
        "| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |",
    ])
    for wk in weeks:
        s = wk["summary"]
        dates_s = f"{wk['monday'].strftime('%b %d')}–{wk['sunday'].strftime('%b %d')}"
        sleep_s = f"{s['sleep_avg']:.2f} h" if s["sleep_avg"] is not None else "—"
        if s["deep_avg"] is not None and s["rem_avg"] is not None:
            stages_s = f"{s['deep_avg']:.0f}m / {s['rem_avg']:.0f}m"
        else:
            stages_s = "—"
        steps_s = f"{s['steps_avg']:,.0f}" if s["steps_avg"] is not None else "—"
        wk_s = format_workout_cell(s)
        rhr_s = f"{s['rhr_avg']:.1f}" if s["rhr_avg"] is not None else "—"
        hrv_s = f"{s['hrv_avg']:.1f}" if s["hrv_avg"] is not None else "—"
        temp_s = f"{s['skin_avg']:+.2f}°C" if s["skin_avg"] is not None else "—"
        lines.append(
            f"| `{wk['label']}` | {dates_s} | {sleep_s} | {stages_s} | {steps_s} | {wk_s} | {rhr_s} | {hrv_s} | {temp_s} |"
        )

    lines.extend([
        "",
        f"*Notes: `*` marks an in-progress week ending before Sunday. When exported before 22:00 local time, the export date itself is excluded from daily step/distance/calorie averages to avoid partial-day downward bias. Fitbit is used as primary source for steps, sleep, and vitals (falling back to Pixel 9a only if Fitbit is missing); overlapping Hevy + Fitbit strength sessions within ±15 min keep the Hevy entry. Earlier pre-Fitbit workouts and activity logs (`{earliest_any}` – `2026-09-06`) remain preserved in the Drive archive.*",
    ])

    # Recent Workouts (Last 30 Days)
    cutoff_30 = export_date - datetime.timedelta(days=29)
    recent_30 = [w for w in data["workouts"] if cutoff_30 <= w.date <= export_date]
    non_walks = [w for w in recent_30 if w.category != "walk"]
    walks_30 = [w for w in recent_30 if w.category == "walk"]

    lines.extend([
        "",
        f"### Recent Workouts (`{cutoff_30.isoformat()}` – `{export_date.isoformat()}`)",
        "",
    ])
    if non_walks:
        lines.extend([
            "| Date | Workout | Duration | Source |",
            "| --- | --- | ---: | --- |",
        ])
        for w in reversed(non_walks):
            lines.append(
                f"| `{w.start_dt.strftime('%Y-%m-%d %H:%M')}` | {w.title} | {w.duration_min:.0f} min | {w.source_label} |"
            )
    else:
        lines.append("- No strength or sport workouts logged in the last 30 days.")

    if walks_30:
        total_walk_min = sum(w.duration_min for w in walks_30)
        lines.append("")
        lines.append(
            f"- **Tracked Walks (30d):** {len(walks_30)} walks ({total_walk_min:.0f} min total, avg {total_walk_min / len(walks_30):.0f} min/walk)."
        )

    return "\n".join(lines)


def render_snapshot(data: dict[str, Any]) -> str:
    export_dt: datetime.datetime = data["export_dt"]
    export_date: datetime.date = data["export_date"]
    tz_abbr = export_dt.tzname() or "CET"

    win7_start = export_date - datetime.timedelta(days=6)
    base_start = export_date - datetime.timedelta(days=34)
    base_end = export_date - datetime.timedelta(days=7)

    cur7 = summarize_window(data, win7_start, export_date)
    base28 = summarize_window(data, base_start, base_end)

    lines: list[str] = [
        "## Health Snapshot",
        "",
        f"*Coverage: `{win7_start.isoformat()}` – `{export_date.isoformat()}` · Exported `{export_dt.strftime('%Y-%m-%d %H:%M')} {tz_abbr}` · Full history in [[Health Metrics Log]] · Area: [[Health & Physio]]*",
        "",
    ]

    # Sleep & Recovery bullet
    sleep_parts: list[str] = []
    if cur7["sleep_avg"] is not None:
        deep_s = f"{cur7['deep_avg']:.0f}m" if cur7["deep_avg"] is not None else "—"
        rem_s = f"{cur7['rem_avg']:.0f}m" if cur7["rem_avg"] is not None else "—"
        sleep_parts.append(
            f"**{cur7['sleep_avg']:.2f} h/night** ({len(cur7['sleep_days'])} nights, range `{cur7['sleep_min']:.2f}–{cur7['sleep_max']:.2f} h`, avg {deep_s} Deep / {rem_s} REM){fmt_delta(cur7['sleep_avg'], base28['sleep_avg'], 2, ' h')}"
        )
    if cur7["rhr_avg"] is not None:
        sleep_parts.append(
            f"**RHR {cur7['rhr_avg']:.1f} bpm** (`{cur7['rhr_min']:.0f}–{cur7['rhr_max']:.0f}`){fmt_delta(cur7['rhr_avg'], base28['rhr_avg'], 1, ' bpm')}"
        )
    if cur7["hrv_avg"] is not None:
        sleep_parts.append(
            f"**HRV {cur7['hrv_avg']:.1f} ms** (`{cur7['hrv_min']:.1f}–{cur7['hrv_max']:.1f}`){fmt_delta(cur7['hrv_avg'], base28['hrv_avg'], 1, ' ms', pct=True)}"
        )
    if cur7["resp_avg"] is not None:
        sleep_parts.append(f"Resp `{cur7['resp_avg']:.1f} br/min`")
    if cur7["skin_avg"] is not None:
        sleep_parts.append(f"Skin temp `{cur7['skin_avg']:+.2f}°C` (`{cur7['skin_min']:+.2f}` to `{cur7['skin_max']:+.2f}°C`)")
    lines.append("- **Sleep & Recovery:** " + (" · ".join(sleep_parts) if sleep_parts else "No wearable sleep/recovery metrics recorded in this window."))

    # Activity & Workouts bullet
    act_parts: list[str] = []
    if cur7["steps_avg"] is not None:
        partial_tag = f", excl. partial `{export_date.isoformat()}`" if data["is_partial_day"] else ""
        s_txt = f"**{cur7['steps_avg']:,.0f} steps/day** ({cur7['steps_days']} completed days{partial_tag}, range `{cur7['steps_min']:,}–{cur7['steps_max']:,}`){fmt_delta(cur7['steps_avg'], base28['steps_avg'], 0, '')}"
        act_parts.append(s_txt)
    if cur7["dist_avg"] is not None:
        act_parts.append(f"`{cur7['dist_avg']:.1f} km/day`")
    if cur7["kcal_avg"] is not None:
        act_parts.append(f"`{cur7['kcal_avg']:,.0f} kcal/day` total burn")

    non_walks_7 = cur7["strength_workouts"] + cur7["sport_workouts"]
    non_walks_7.sort(key=lambda w: w.start_ms)
    if non_walks_7:
        wk_desc = ", ".join(
            f"{w.title} (`{w.start_dt.strftime('%a %b %d')}`, {w.duration_min:.0f}m, {w.source_label})"
            for w in non_walks_7
        )
        walk_s = f" + {len(cur7['walk_workouts'])} tracked walks" if cur7["walk_workouts"] else ""
        act_parts.append(f"**Workouts:** {wk_desc}{walk_s}")
    elif cur7["walk_workouts"]:
        act_parts.append(f"**Workouts:** {len(cur7['walk_workouts'])} tracked walks (no strength/sport sessions logged)")
    else:
        act_parts.append("**Workouts:** None logged")

    lines.append("- **Activity & Workouts:** " + " · ".join(act_parts))

    # Nutrition / Weight only if logged in past 7 days
    nut_parts: list[str] = []
    if cur7["nutrition_days"]:
        n_cnt = len(cur7["nutrition_days"])
        avg_k = sum(rec["kcal"] for _, rec in cur7["nutrition_days"]) / n_cnt
        avg_p = sum(rec["protein"] for _, rec in cur7["nutrition_days"]) / n_cnt
        avg_c = sum(rec["carbs"] for _, rec in cur7["nutrition_days"]) / n_cnt
        avg_f = sum(rec["fat"] for _, rec in cur7["nutrition_days"]) / n_cnt
        days_list = ", ".join(f"`{d.strftime('%b %d')}`" for d, _ in cur7["nutrition_days"])
        nut_parts.append(
            f"Nutrition logged on {n_cnt} day{'s' if n_cnt > 1 else ''} ({days_list}): avg ~{avg_k:,.0f} kcal/day (`P {avg_p:.0f}g · C {avg_c:.0f}g · F {avg_f:.0f}g`)"
        )
    if cur7["weight_entries"]:
        w_d, w_kg, w_src = cur7["weight_entries"][-1]
        nut_parts.append(f"Weight logged: **{w_kg:.1f} kg** (`{w_d.isoformat()}` via {w_src})")
    if nut_parts:
        lines.append("- **Nutrition & Weight:** " + " · ".join(nut_parts))

    # Recovery & Physio Signals
    signals: list[str] = []
    short_nights = [(d, rec["asleep_h"]) for d, rec in cur7["sleep_days"] if rec["asleep_h"] < 6.0]
    if short_nights:
        ns = ", ".join(f"`{d.strftime('%a %b %d')}` ({h:.2f} h)" for d, h in short_nights)
        signals.append(f"Short sleep (<6 h) on {ns}")

    if cur7["rhr_avg"] is not None and base28["rhr_avg"] is not None and (cur7["rhr_avg"] - base28["rhr_avg"]) >= 2.0:
        signals.append(
            f"Weekly RHR elevated (`{cur7['rhr_avg']:.1f}` vs 4-wk baseline `{base28['rhr_avg']:.1f} bpm`)"
        )
    elif cur7["rhr_days"] and base28["rhr_avg"] is not None:
        elevated_rhr = [(d, v) for d, v in cur7["rhr_days"] if (v - base28["rhr_avg"]) >= 3.0]
        if elevated_rhr:
            rs = ", ".join(f"`{d.strftime('%a %b %d')}` ({v:.0f} bpm)" for d, v in elevated_rhr)
            signals.append(f"Late-week RHR uptick (≥+3 bpm vs 4-wk avg `{base28['rhr_avg']:.1f}`): {rs}")

    if cur7["hrv_avg"] is not None and base28["hrv_avg"] is not None and base28["hrv_avg"] > 0:
        if cur7["hrv_avg"] <= base28["hrv_avg"] * 0.80:
            pct_drop = ((cur7["hrv_avg"] - base28["hrv_avg"]) / base28["hrv_avg"]) * 100.0
            signals.append(
                f"Weekly HRV down {abs(pct_drop):.0f}% vs 4-wk baseline (`{cur7['hrv_avg']:.1f}` vs `{base28['hrv_avg']:.1f} ms`)"
            )
        else:
            low_hrv_days = [(d, v) for d, v in cur7["hrv_days"] if v <= base28["hrv_avg"] * 0.65]
            if low_hrv_days:
                hs = ", ".join(f"`{d.strftime('%a %b %d')}` ({v:.1f} ms)" for d, v in low_hrv_days)
                signals.append(f"Single-day HRV dip (>35% below 4-wk avg `{base28['hrv_avg']:.1f} ms`): {hs}")

    n_str = len(cur7["strength_workouts"])
    if n_str >= 2:
        signals.append(f"Consistent strength work ({n_str} sessions logged — check load & soreness alongside [[Health & Physio]])")
    elif n_str == 1:
        signals.append("1 strength session logged this week")
    else:
        signals.append("No strength/rehab workouts logged in the past 7 days")

    lines.append("- **Recovery & Physio Signals:** " + ("; ".join(signals) if signals else "All recovery markers steady relative to your 4-week baseline."))

    return "\n".join(lines) + "\n"


def update_managed_log(log_path: Path, block_content: str) -> None:
    text = log_path.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(MARK_START) + r".*?" + re.escape(MARK_END),
        flags=re.DOTALL,
    )
    if not pattern.search(text):
        raise ValueError(f"Could not find {MARK_START} ... {MARK_END} markers in {log_path}")
    replacement = f"{MARK_START}\n{block_content.rstrip()}\n{MARK_END}"
    new_text = pattern.sub(lambda _: replacement, text, count=1)
    log_path.write_text(new_text, encoding="utf-8")


def update_weekly_review(review_path: Path, snapshot_md: str) -> bool:
    if not review_path.exists():
        return False

    text = review_path.read_text(encoding="utf-8")
    sec_re = re.compile(
        r"^## Health Snapshot\b.*?(?=^## |\n---\n|\Z)",
        flags=re.MULTILINE | re.DOTALL,
    )
    match = sec_re.search(text)
    if match:
        section_text = match.group(0)
        if "*Coverage:" in section_text:
            return False
        if "- Metrics & trends (" in section_text:
            tail = text[match.end():]
            repl = snapshot_md.rstrip() + ("\n" if tail.startswith("\n---") or tail == "" else "\n\n")
            new_text = text[:match.start()] + repl + tail
            review_path.write_text(new_text, encoding="utf-8")
            return True
        return False

    footer_marker = "\n---\nBack to [[Home]]"
    if footer_marker in text:
        idx = text.index(footer_marker)
        prefix = text[:idx].rstrip("\n")
        new_text = prefix + "\n\n" + snapshot_md.rstrip() + "\n" + text[idx:]
    else:
        new_text = text.rstrip("\n") + "\n\n" + snapshot_md.rstrip() + "\n"
    review_path.write_text(new_text, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse Health Connect export (.zip or .db) for Obsidian.")
    parser.add_argument("source", help="Path to Health Connect .zip or .db file")
    parser.add_argument("--tz", default="Europe/Copenhagen", help="IANA timezone (default: Europe/Copenhagen)")
    parser.add_argument("--export-modified", default=None, help="ISO-8601 timestamp of the export")
    parser.add_argument("--update-log", default=None, help="Markdown log file with HEALTH-DATA markers to update")
    parser.add_argument("--update-review", default=None, help="Weekly Review Markdown file to populate with ## Health Snapshot")
    parser.add_argument("--snapshot-out", default=None, help="Output path for ## Health Snapshot Markdown")
    parser.add_argument("--json-out", default=None, help="Output path for structured JSON summary")
    args = parser.parse_args()

    tz = ZoneInfo(args.tz)
    src = Path(args.source)
    if not src.exists():
        raise FileNotFoundError(f"Source file not found: {src}")

    export_dt_override = parse_iso_dt(args.export_modified, tz) if args.export_modified else None

    if src.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory() as tmpdir:
            with zipfile.ZipFile(src, "r") as zf:
                db_names = [n for n in zf.namelist() if n.endswith(".db")]
                target_name = "health_connect_export.db" if "health_connect_export.db" in db_names else (db_names[0] if db_names else None)
                if target_name is None:
                    raise ValueError(f"No .db file found inside {src}")
                if export_dt_override is None:
                    info = zf.getinfo(target_name)
                    export_dt_override = datetime.datetime(*info.date_time, tzinfo=tz)
                extracted = Path(zf.extract(target_name, tmpdir))
                data = load_health_data(extracted, tz, export_dt_override)
    else:
        data = load_health_data(src, tz, export_dt_override)

    if args.update_log:
        log_block = render_log_block(data)
        update_managed_log(Path(args.update_log), log_block)

    snap: str | None = None
    if args.snapshot_out or args.update_review:
        snap = render_snapshot(data)

    if args.update_review and snap is not None:
        update_weekly_review(Path(args.update_review), snap)

    if args.snapshot_out and snap is not None:
        Path(args.snapshot_out).write_text(snap, encoding="utf-8")

    if args.json_out:
        export_date: datetime.date = data["export_date"]
        cur7 = summarize_window(data, export_date - datetime.timedelta(days=6), export_date)
        base28 = summarize_window(data, export_date - datetime.timedelta(days=34), export_date - datetime.timedelta(days=7))
        payload = {
            "export_dt": data["export_dt"].isoformat(),
            "export_date": export_date.isoformat(),
            "is_partial_day": data["is_partial_day"],
            "cur7": {
                "steps_avg": cur7["steps_avg"],
                "steps_days": cur7["steps_days"],
                "sleep_avg": cur7["sleep_avg"],
                "deep_avg": cur7["deep_avg"],
                "rem_avg": cur7["rem_avg"],
                "rhr_avg": cur7["rhr_avg"],
                "hrv_avg": cur7["hrv_avg"],
                "resp_avg": cur7["resp_avg"],
                "skin_avg": cur7["skin_avg"],
                "strength_count": len(cur7["strength_workouts"]),
                "sport_count": len(cur7["sport_workouts"]),
                "walk_count": len(cur7["walk_workouts"]),
            },
            "base28": {
                "steps_avg": base28["steps_avg"],
                "sleep_avg": base28["sleep_avg"],
                "rhr_avg": base28["rhr_avg"],
                "hrv_avg": base28["hrv_avg"],
            },
            "weeks_count": len(build_iso_weeks(data)),
        }
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
