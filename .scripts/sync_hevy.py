#!/usr/bin/env python3
"""Sync Hevy workouts (API) into References/Workouts/ for Obsidian Bases.

Zero-dependency. Reads HEVY_API_KEY from env or ~/.config/obsidian-brain/env.
One pure-Markdown note per workout (YYYY-MM-DD HHMM Title.md); idempotent.
"""
from __future__ import annotations
import datetime as dt, json, os, pathlib, re, sys, urllib.request
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "References" / "Workouts"
ENV = pathlib.Path.home() / ".config/obsidian-brain/env"
API = "https://api.hevyapp.com/v1/workouts"


def key() -> str:
    k = os.environ.get("HEVY_API_KEY", "").strip()
    if k:
        return k
    if ENV.exists():
        for raw in ENV.read_text(encoding="utf-8").splitlines():
            if raw.strip().startswith("HEVY_API_KEY="):
                return raw.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("HEVY_API_KEY missing")


def get(k: str, page: int) -> dict:
    req = urllib.request.Request(f"{API}?page={page}&pageSize=10", headers={"api-key": k})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def local(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(TZ)


def render(w: dict) -> tuple[str, str]:
    s, e = local(w["start_time"]), local(w["end_time"])
    mins = round((e - s).total_seconds() / 60)
    body, vol, nsets = [], 0.0, 0
    for ex in w.get("exercises", []):
        body.append(f"## {ex['title']}")
        for i, st in enumerate(ex.get("sets", []), 1):
            wt, reps = st.get("weight_kg"), st.get("reps")
            dist = st.get("distance_meters")
            tag = "" if st.get("type") == "normal" else f" ({st.get('type')})"
            if st.get("duration_seconds"):
                body.append(f"- {i}. {st['duration_seconds']}s{tag}")
            elif dist:
                body.append(f"- {i}. {wt or 0} kg × {dist}m{tag}")
            else:
                body.append(f"- {i}. {wt or 0} kg × {reps or 0}{tag}")
            if st.get("type") != "warmup":
                vol += (wt or 0) * (reps or 0)
            nsets += 1
        if ex.get("notes"):
            body.append(f"> {ex['notes']}")
        body.append("")
    title = (w.get("title") or "Workout").strip()
    safe = re.sub(r'[\\/:*?"<>|#^\[\]]', "", title)
    name = f"{s:%Y-%m-%d %H%M} {safe}.md"
    fm = (
        "---\ntype: workout\nsource: hevy\n"
        f"hevy_id: {w['id']}\ndate: {s:%Y-%m-%d}\ntitle: \"{safe}\"\n"
        f"duration_min: {mins}\nexercises: {len(w.get('exercises', []))}\n"
        f"sets: {nsets}\nvolume_kg: {round(vol)}\n---\n\n"
        f"# {safe} — {s:%Y-%m-%d}\n\n"
    )
    return name, fm + "\n".join(body).rstrip() + "\n"


def main() -> None:
    k = key()
    OUT.mkdir(parents=True, exist_ok=True)
    existing = {}
    for p in OUT.glob("*.md"):
        m = re.search(r"^hevy_id: (\S+)", p.read_text(encoding="utf-8"), re.M)
        if m:
            existing[m.group(1)] = p
    page, pages, new, upd = 1, 1, 0, 0
    while page <= pages:
        d = get(k, page)
        pages = d.get("page_count", 1)
        for w in d.get("workouts", []):
            name, text = render(w)
            p = existing.get(w["id"], OUT / name)
            if p.exists():
                if p.read_text(encoding="utf-8") == text:
                    continue
                upd += 1
            else:
                new += 1
            p.write_text(text, encoding="utf-8")
        page += 1
    print(f"Hevy sync: {new} new, {upd} updated, {len(existing)+new} total")


if __name__ == "__main__":
    main()
