#!/usr/bin/env python3
"""Sync Stremio library and watch history into Notes/Watchlist/ for Obsidian Bases.

Zero-dependency Python 3 script. Reads STREMIO_AUTH_KEY from the environment or
~/.config/obsidian-brain/env, fetches libraryItem records from Stremio's API,
and idempotently creates/updates pure-Markdown notes in Notes/Watchlist/ while
preserving user ratings and personal notes.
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
import urllib.request
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
STREMIO_API_URL = "https://api.strem.io/api/datastoreGet"
ENV_FALLBACK = pathlib.Path.home() / ".config/obsidian-brain/env"


def load_auth_key() -> str:
    key = os.environ.get("STREMIO_AUTH_KEY", "").strip()
    if key:
        return key
    if ENV_FALLBACK.exists():
        for raw in ENV_FALLBACK.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "STREMIO_AUTH_KEY":
                return v.strip().strip('"').strip("'")
    return ""


def fetch_library(auth_key: str) -> list[dict]:
    payload = json.dumps(
        {
            "authKey": auth_key,
            "collection": "libraryItem",
            "ids": [],
            "all": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        STREMIO_API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "ObsidianWatchlistSync/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(f"Stremio API error: {data['error']}")
    return data.get("result", []) if isinstance(data, dict) else []


def parse_watched_date(raw: str | None) -> str:
    if not raw or not isinstance(raw, str):
        return ""
    s = raw.strip()
    if not s or s.startswith("1970-01-01"):
        return ""
    try:
        # Handle Go-style nanoseconds (up to 9 fractional digits) + Z
        m = re.match(
            r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})?$",
            s,
        )
        if m:
            base, frac, tz_part = m.groups()
            frac_us = (frac[:6].ljust(6, "0")) if frac else "000000"
            tz_iso = "+00:00" if (not tz_part or tz_part == "Z") else tz_part
            parsed = dt.datetime.fromisoformat(f"{base}.{frac_us}{tz_iso}")
            if parsed.year <= 1970:
                return ""
            return parsed.astimezone(TZ).strftime("%Y-%m-%d")
    except ValueError:
        pass
    if len(s) >= 10 and re.match(r"^\d{4}-\d{2}-\d{2}", s) and not s.startswith("1970"):
        return s[:10]
    return ""


def parse_year(raw: object) -> str:
    if raw is None:
        return ""
    m = re.search(r"\b(19\d{2}|20\d{2})\b", str(raw))
    return m.group(1) if m else ""


def classify_item(item: dict) -> str | None:
    """Return 'watched', 'watching', 'watchlist', or None (skip)."""
    media_type = (item.get("type") or "").strip().lower()
    if media_type not in ("movie", "series"):
        return None
    name = (item.get("name") or "").strip()
    if not name:
        return None

    removed = bool(item.get("removed"))
    temp = bool(item.get("temp"))
    st = item.get("state") or {}
    times_watched = int(st.get("timesWatched") or 0)
    flagged_watched = int(st.get("flaggedWatched") or 0)
    time_offset = int(st.get("timeOffset") or 0)
    duration = int(st.get("duration") or 0)
    overall_time = int(st.get("overallTimeWatched") or 0)

    movie_finished_by_progress = (
        media_type == "movie" and duration > 0 and (time_offset / duration) >= 0.85
    )

    if (
        not removed
        and time_offset > 0
        and not movie_finished_by_progress
        and (media_type == "series" or (duration > 0 and time_offset / duration < 0.85))
        and flagged_watched == 0
    ):
        return "watching"

    if (
        times_watched > 0
        or flagged_watched > 0
        or movie_finished_by_progress
        or overall_time >= 600_000
    ):
        return "watched"

    if not removed and not temp:
        return "watchlist"

    return None


def sanitize_filename(name: str) -> str:
    s = name.strip()
    s = re.sub(r"\s*:\s*", " - ", s)
    s = re.sub(r'[\\/*?"<>|]', "", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s or "Untitled"


def upgrade_poster_url(url: str | None, imdb_id: str) -> str:
    if url and isinstance(url, str) and url.strip():
        u = url.strip()
        if "images.metahub.space/poster/small/" in u:
            return u.replace("/poster/small/", "/poster/medium/")
        return u
    if re.match(r"^tt\d+$", imdb_id):
        return f"https://images.metahub.space/poster/medium/{imdb_id}/img"
    return ""


def yaml_quote(val: str) -> str:
    if not val:
        return '""'
    if re.search(r'[:#\[\]{}&*!|>\'"%@`?,-]|^\s|\s$', val):
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return val


def parse_existing_note(path: pathlib.Path) -> tuple[dict[str, str], str]:
    """Return (frontmatter_kv, body_after_frontmatter)."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    fm_block = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, str] = {}
    for line in fm_block.splitlines():
        if ":" in line and not line.startswith(" ") and not line.startswith("-"):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, body


def build_note_content(
    *,
    title: str,
    media_type: str,
    status: str,
    watched_date: str,
    year: str,
    times_watched: int,
    rating: int,
    imdb_id: str,
    cover: str,
    existing_body: str | None,
) -> str:
    fm_lines = [
        "---",
        "tags:",
        "  - watchlist",
        f"  - {media_type}",
        f"media_type: {media_type}",
        f"status: {status}",
    ]
    if watched_date:
        fm_lines.append(f"watched_date: {watched_date}")
    if year:
        fm_lines.append(f"year: {year}")
    if times_watched > 0:
        fm_lines.append(f"times_watched: {times_watched}")
    fm_lines.append(f"rating: {rating}")
    if imdb_id:
        fm_lines.append(f"imdb_id: {yaml_quote(imdb_id)}")
    if cover:
        fm_lines.append(f"cover: {yaml_quote(cover)}")
    fm_lines.append("source: stremio")
    fm_lines.append("---")

    if existing_body is not None and existing_body.strip():
        body = existing_body.lstrip("\n")
    else:
        imdb_link = f"https://www.imdb.com/title/{imdb_id}/" if imdb_id.startswith("tt") else ""
        meta_bits = [media_type.capitalize()]
        if year:
            meta_bits.append(year)
        if imdb_link:
            meta_bits.append(f"[IMDb]({imdb_link})")
        meta_line = " · ".join(meta_bits)
        body = (
            f"# {title}\n\n"
            f"*{meta_line}*\n\n"
            "## Notes\n\n"
            "- \n\n"
            "---\n"
            "[[Notes/Watchlist/Watchlist.base|Watchlist]] · [[NOW]]\n"
        )
    return "\n".join(fm_lines) + "\n\n" + body


def sync(root: pathlib.Path, dry_run: bool = False) -> int:
    auth_key = load_auth_key()
    if not auth_key:
        print(
            "ERROR: STREMIO_AUTH_KEY not set in environment or ~/.config/obsidian-brain/env",
            file=sys.stderr,
        )
        return 1

    try:
        items = fetch_library(auth_key)
    except (urllib.error.URLError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"ERROR: Failed to fetch Stremio library: {exc}", file=sys.stderr)
        return 1

    out_dir = root / "Notes" / "Watchlist"
    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    # Index existing notes by imdb_id so renames/deduping never duplicate files
    existing_by_id: dict[str, pathlib.Path] = {}
    if out_dir.exists():
        for md in sorted(out_dir.glob("*.md")):
            meta, _ = parse_existing_note(md)
            if meta.get("imdb_id"):
                existing_by_id[meta["imdb_id"]] = md

    # Filter & classify items
    classified: list[tuple[dict, str]] = []
    for item in items:
        status = classify_item(item)
        if status is not None:
            classified.append((item, status))

    # Count sanitized basenames to disambiguate collisions
    name_counts: dict[str, int] = {}
    for item, _ in classified:
        base = sanitize_filename(item.get("name", ""))
        name_counts[base] = name_counts.get(base, 0) + 1

    created = 0
    updated = 0
    unchanged = 0
    counts_by_status = {"watched": 0, "watching": 0, "watchlist": 0}
    used_paths: set[pathlib.Path] = set()

    for item, status in classified:
        counts_by_status[status] += 1
        imdb_id = str(item.get("_id") or "").strip()
        title = (item.get("name") or "").strip()
        media_type = (item.get("type") or "movie").strip().lower()
        year = parse_year(item.get("year"))
        st = item.get("state") or {}
        times_watched = int(st.get("timesWatched") or 0)
        if status == "watched" and times_watched == 0:
            times_watched = 1
        watched_date = (
            parse_watched_date(st.get("lastWatched"))
            if status in ("watched", "watching")
            else ""
        )
        cover = upgrade_poster_url(item.get("poster"), imdb_id)

        if imdb_id and imdb_id in existing_by_id:
            target = existing_by_id[imdb_id]
        else:
            base = sanitize_filename(title)
            if name_counts.get(base, 0) > 1:
                suffix = f" ({year})" if year else (f" ({imdb_id})" if imdb_id else "")
                filename = f"{base}{suffix}.md"
            else:
                filename = f"{base}.md"
            target = out_dir / filename
            if target in used_paths:
                target = out_dir / f"{base} ({imdb_id or 'dup'}).md"

        used_paths.add(target)

        existing_rating = 0
        existing_body: str | None = None
        old_text: str | None = None
        if target.exists():
            old_text = target.read_text(encoding="utf-8")
            old_meta, existing_body = parse_existing_note(target)
            try:
                existing_rating = int(old_meta.get("rating", "0") or "0")
            except ValueError:
                existing_rating = 0
            # Keep manually filled year if Stremio omits it
            if not year and old_meta.get("year"):
                year = old_meta["year"]

        new_text = build_note_content(
            title=title,
            media_type=media_type,
            status=status,
            watched_date=watched_date,
            year=year,
            times_watched=times_watched,
            rating=existing_rating,
            imdb_id=imdb_id,
            cover=cover,
            existing_body=existing_body,
        )

        if old_text == new_text:
            unchanged += 1
            continue

        if old_text is None:
            created += 1
        else:
            updated += 1

        if not dry_run:
            target.write_text(new_text, encoding="utf-8")

    print(
        f"Watchlist sync complete: {len(classified)} titles "
        f"(watched={counts_by_status['watched']}, watching={counts_by_status['watching']}, "
        f"watchlist={counts_by_status['watchlist']}) | "
        f"created={created}, updated={updated}, unchanged={unchanged}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync Stremio watch history into Notes/Watchlist/")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Vault root directory")
    parser.add_argument("--dry-run", action="store_true", help="Preview counts without writing files")
    args = parser.parse_args()
    return sync(pathlib.Path(args.root).resolve(), dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
