#!/usr/bin/env python3
"""Zero-dependency vault helper for tasks, Colab/Gemini bundling, news, and integrity checks."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent

NEWS_FEEDS = (
    ("DR.dk (Indland)", "https://www.dr.dk/nyheder/service/feeds/indland"),
    ("DR.dk (Udland)", "https://www.dr.dk/nyheder/service/feeds/udland"),
    (
        "BBC News",
        "https://news.google.com/rss/search?q=site:bbc.com/news+when:1d&hl=en-GB&gl=GB&ceid=GB:en",
    ),
)


def iter_active_notes(root: pathlib.Path, include_historical_daily: bool = False) -> list[pathlib.Path]:
    notes: list[pathlib.Path] = []
    for name in ("Home.md", "INDEX.md", "AGENTS.md"):
        p = root / name
        if p.exists():
            notes.append(p)
    seen = set(notes)
    for p in sorted(root.rglob("*.md")):
        if p in seen:
            continue
        rel_parts = p.relative_to(root).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        top = rel_parts[0]
        if top == "Templates":
            continue
        if top == "Daily":
            if len(rel_parts) == 2 and (include_historical_daily or p.stem >= "2026-12-17"):
                notes.append(p)
            elif len(rel_parts) > 2:
                notes.append(p)
            continue
        notes.append(p)
    return notes


def iter_task_notes(root: pathlib.Path) -> list[pathlib.Path]:
    """Return canonical note files where open - [ ] tasks live (excludes Home/INDEX/AGENTS, Daily, References, Archive, Templates, Categories)."""
    notes: list[pathlib.Path] = []
    skip_root = {"Home.md", "INDEX.md", "AGENTS.md"}
    skip_dirs = {"Daily", "Templates", "References", "Categories", "Files"}
    for p in sorted(root.rglob("*.md")):
        rel_parts = p.relative_to(root).parts
        if any(part.startswith(".") for part in rel_parts):
            continue
        if len(rel_parts) == 1:
            if rel_parts[0] in skip_root:
                continue
            notes.append(p)
            continue
        if rel_parts[0] in skip_dirs:
            continue
        if len(rel_parts) >= 2 and rel_parts[0] == "System" and rel_parts[1] == "Archive":
            continue
        notes.append(p)
    return notes


TRIGGER_LINE_RE = re.compile(
    r"^\s*[-*]\s*\[\s\]\s+(?:Triage to Agent\b|@agent\b)",
    re.IGNORECASE,
)
TRIAGE_ACTIVE_RE = re.compile(r"^\s*[-*]\s*\[[xX]\]\s+Triage to Agent\b(.*)$")
AGENT_CMD_ACTIVE_RE = re.compile(r"^\s*[-*]\s*\[[xX]\]\s+@agent\b(.*)$", re.IGNORECASE)
CHECKBOX_PREFIX_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]")
PLAIN_AGENT_RE = re.compile(r"^\s*(?:[-*]\s+)?@agent\b(.*)$", re.IGNORECASE)
STATUS_SUFFIX_RE = re.compile(r"\s*·\s*\*[^*\n]+\*\s*$")
DEEP_PREFIX_RE = re.compile(r"^(?:deep|research)\s*:\s*", re.IGNORECASE)
COMPLETED_AGENT_RE = re.compile(
    r"^\s*(?:[-*]\s*(?:\[[xX]\]\s*)?)?@agent\b.*·\s*\*done\s+\d{2}:\d{2}\s+✓\*\s*$",
    re.IGNORECASE,
)
STALE_THREAD_EXCLUDED_FILES = frozenset({"System/VPS Obsidian Brain.md"})
GEMINI_DEFAULT_BY_EFFORT = {
    "none": "gemini-helium-low",
    "low": "gemini-helium-medium",
    "medium": "gemini-helium-high",
    "high": "gemini-4-neon-high",
    "xhigh": "gemini-4-neon-xhigh",
    "max": "gemini-4-neon-xhigh",
}
CLAUDE_FALLBACK_BY_EFFORT = {
    "none": "claude-sonnet-5-5-low",
    "low": "claude-sonnet-5-5-low",
    "medium": "claude-sonnet-5-5-medium",
    "high": "claude-sonnet-5-5-high",
    "xhigh": "claude-sonnet-5-5-high",
    "max": "claude-sonnet-5-5-high",
}
EXCLUDED_PARTS = frozenset({".git", ".obsidian", ".scripts", ".agents", ".trash", "Templates"})


SKIP_ROOT_DOCS = frozenset({"AGENTS.md", "INDEX.md"})


def iter_trigger_notes(root: pathlib.Path) -> list[pathlib.Path]:
    notes: list[pathlib.Path] = []
    now_file = root / "Home.md"
    if now_file.exists():
        notes.append(now_file)
    for p in sorted(root.rglob("*.md")):
        rel_parts = p.relative_to(root).parts
        if any(part.startswith(".") or part == "Templates" for part in rel_parts):
            continue
        rel = p.relative_to(root).as_posix()
        if rel == "Home.md" or rel in SKIP_ROOT_DOCS:
            continue
        notes.append(p)
    return notes


def scan_triggers(root: pathlib.Path) -> list[dict[str, object]]:
    """Return active, unprocessed Triage and @agent trigger lines across the vault."""
    found: list[dict[str, object]] = []
    for path in iter_trigger_notes(root):
        rel = path.relative_to(root).as_posix()
        is_now = rel == "Home.md"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue

        in_fence = False
        for idx, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if is_now:
                m_triage = TRIAGE_ACTIVE_RE.match(line)
                if m_triage:
                    if "· *Triaging…*" in line:
                        continue
                    tail = STATUS_SUFFIX_RE.sub("", m_triage.group(1)).strip()
                    tail = re.sub(r"^[:\-–—]+\s*", "", tail)
                    found.append(
                        {
                            "kind": "triage",
                            "trigger_style": "checkbox",
                            "path": rel,
                            "line_no": idx,
                            "line": line,
                            "prompt": tail,
                            "effort": "low",
                            "timeout": "5m",
                        }
                    )
                    continue

            m_cmd = AGENT_CMD_ACTIVE_RE.match(line)
            if m_cmd:
                if (
                    "· *Working…*" in line
                    or "· *done " in line
                    or "· *failed " in line
                ):
                    continue
                prompt = STATUS_SUFFIX_RE.sub("", m_cmd.group(1)).strip()
                prompt = re.sub(r"^[:\-–—]+\s*", "", prompt)
                if DEEP_PREFIX_RE.match(prompt):
                    effort = "high"
                    timeout = "15m"
                else:
                    effort = "medium"
                    timeout = "10m"
                found.append(
                    {
                        "kind": "command",
                        "trigger_style": "checkbox",
                        "path": rel,
                        "line_no": idx,
                        "line": line,
                        "prompt": prompt,
                        "effort": effort,
                        "timeout": timeout,
                    }
                )
                continue

            if CHECKBOX_PREFIX_RE.match(line):
                continue
            after_bullet = re.sub(r"^\s*[-*]\s+", "", line).lstrip()
            if after_bullet.startswith("`"):
                continue
            m_plain = PLAIN_AGENT_RE.match(line)
            if m_plain:
                if (
                    "· *Working…*" in line
                    or "· *done " in line
                    or "· *failed " in line
                ):
                    continue
                prompt = STATUS_SUFFIX_RE.sub("", m_plain.group(1)).strip()
                prompt = re.sub(r"^[:\-–—]+\s*", "", prompt)
                if len(prompt) < 2:
                    continue
                if DEEP_PREFIX_RE.match(prompt):
                    effort = "high"
                    timeout = "15m"
                else:
                    effort = "medium"
                    timeout = "10m"
                found.append(
                    {
                        "kind": "command",
                        "trigger_style": "plain",
                        "path": rel,
                        "line_no": idx,
                        "line": line,
                        "prompt": prompt,
                        "effort": effort,
                        "timeout": timeout,
                    }
                )
    return found


def cmd_tasks(root: pathlib.Path) -> int:
    targets = iter_task_notes(root)

    total = 0
    for path in targets:
        rel = path.relative_to(root).as_posix()
        open_lines = []
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if TRIGGER_LINE_RE.match(line):
                continue
            if re.match(r"^\s*-\s*\[\s\]\s+", line):
                open_lines.append((idx, line.strip()))
        if open_lines:
            print(f"## {rel}")
            for idx, text in open_lines:
                print(f"  L{idx}: {text}")
            total += len(open_lines)
            print()

    if total == 0:
        print("No open tasks found across active notes or Inbox/.")
    else:
        print(f"Total open tasks: {total}")
    return 0


def cmd_triggers(root: pathlib.Path, as_json: bool) -> int:
    triggers = scan_triggers(root)
    if as_json:
        print(json.dumps(triggers, indent=2, ensure_ascii=False))
        return 0
    if not triggers:
        print("No active triggers found.")
        return 0
    for t in triggers:
        print(f"[{t['kind']}:{t['effort']}] {t['path']}:{t['line_no']} — {t['prompt'] or '(triage)'}")
    return 0


def scan_completed_agent_threads(
    root: pathlib.Path, min_age_minutes: float = 30.0
) -> list[dict[str, object]]:
    """Find active notes containing completed '@agent ... · *done HH:MM ✓*' lines."""
    now_ts = time.time()
    min_age_seconds = max(0.0, float(min_age_minutes)) * 60.0
    items: list[dict[str, object]] = []
    for path in iter_task_notes(root):
        rel_parts = path.relative_to(root).parts
        if rel_parts[0] == "Inbox":
            continue
        rel = path.relative_to(root).as_posix()
        if rel in STALE_THREAD_EXCLUDED_FILES:
            continue
        if min_age_seconds > 0:
            try:
                if now_ts - path.stat().st_mtime < min_age_seconds:
                    continue
            except OSError:
                continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue

        line_nos: list[int] = []
        in_fence = False
        for idx, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            after_bullet = re.sub(r"^\s*[-*]\s+", "", line).lstrip()
            if after_bullet.startswith("`"):
                continue
            if COMPLETED_AGENT_RE.match(line):
                line_nos.append(idx)

        if line_nos:
            items.append({"path": rel, "count": len(line_nos), "lines": line_nos})
    return items


def cmd_stale_threads(root: pathlib.Path, min_age: float, as_json: bool) -> int:
    items = scan_completed_agent_threads(root, min_age_minutes=min_age)
    if as_json:
        print(json.dumps(items, indent=2, ensure_ascii=False))
        return 0
    if not items:
        print("No notes with stale completed @agent threads.")
        return 0
    for item in items:
        line_list = ", ".join(f"L{n}" for n in item["lines"])
        print(f"{item['path']} ({item['count']} completed @agent line(s): {line_list})")
    return 0


def cmd_bundle(root: pathlib.Path, out_path: str | None) -> int:
    sections: list[str] = []
    seen: set[pathlib.Path] = set()
    for name in ("Home.md", "INDEX.md", "AGENTS.md"):
        p = root / name
        if p.exists():
            seen.add(p)
            sections.append(f"<!-- FILE: {name} -->\n\n{p.read_text(encoding='utf-8').strip()}")

    for p in iter_task_notes(root):
        if p in seen or p.relative_to(root).parts[0] == "Inbox":
            continue
        seen.add(p)
        rel = p.relative_to(root).as_posix()
        sections.append(f"<!-- FILE: {rel} -->\n\n{p.read_text(encoding='utf-8').strip()}")

    for sub in ("Categories", "References/Books", "References/Watchlist"):
        d = root / sub
        if d.exists():
            for p in sorted(d.glob("*.md")):
                if p in seen:
                    continue
                seen.add(p)
                rel = p.relative_to(root).as_posix()
                sections.append(f"<!-- FILE: {rel} -->\n\n{p.read_text(encoding='utf-8').strip()}")

    daily_dir = root / "Daily"
    if daily_dir.exists():
        recent_daily = sorted(daily_dir.glob("*.md"))[-7:]
        for p in recent_daily:
            rel = p.relative_to(root).as_posix()
            sections.append(f"<!-- FILE: {rel} -->\n\n{p.read_text(encoding='utf-8').strip()}")

    bundle_text = "\n\n---\n\n".join(sections) + "\n"
    if out_path is None or out_path == "-":
        sys.stdout.write(bundle_text)
    else:
        dest = pathlib.Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(bundle_text, encoding="utf-8")
        print(f"Wrote {len(bundle_text)} bytes ({len(sections)} files) to {dest}")
    return 0


def strip_code(text: str) -> str:
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`\n]+`", "", text)
    return text


def find_unreferenced_attachments(
    root: pathlib.Path, base_files: list[pathlib.Path] | None = None
) -> list[pathlib.Path]:
    """Return Files/* attachments not referenced anywhere in active notes or .base files."""
    files_dir = root / "Files"
    if not files_dir.exists():
        return []
    if base_files is None:
        base_files = sorted(root.rglob("*.base"))
    ref_corpus_parts: list[str] = []
    for md in iter_active_notes(root, include_historical_daily=True):
        try:
            ref_corpus_parts.append(md.read_text(encoding="utf-8"))
        except OSError:
            continue
    for bf in base_files:
        try:
            ref_corpus_parts.append(bf.read_text(encoding="utf-8"))
        except OSError:
            continue
    ref_corpus = "\n".join(ref_corpus_parts)
    unused: list[pathlib.Path] = []
    for af in sorted(files_dir.rglob("*")):
        if not af.is_file() or af.name.startswith("."):
            continue
        rel = af.relative_to(root).as_posix()
        if rel in ref_corpus or af.name in ref_corpus:
            continue
        unused.append(af)
    return unused


def _parse_frontmatter_simple(text: str) -> dict[str, str]:
    """Extract simple scalar key: value pairs from YAML frontmatter."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out: dict[str, str] = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            continue
        key = m.group(1).strip()
        val = m.group(2).strip().strip('"').strip("'")
        out[key] = val
    return out


def cmd_clean_files(root: pathlib.Path, archive: bool) -> int:
    unused = find_unreferenced_attachments(root)
    if not unused:
        print("No unreferenced attachments found in Files/.")
        return 0
    total_bytes = sum(p.stat().st_size for p in unused if p.exists())
    if not archive:
        print(f"Found {len(unused)} unreferenced attachment(s) ({total_bytes / (1024 * 1024):.2f} MB total):")
        for af in unused:
            rel = af.relative_to(root).as_posix()
            size_kb = af.stat().st_size / 1024
            mtime = dt.date.fromtimestamp(af.stat().st_mtime).isoformat()
            print(f"  - {rel} ({size_kb:.0f} KB, modified {mtime})")
        print("\nRun with --archive to move them into System/Archive/Unused Files/ (never deleted).")
        return 0

    dest_dir = root / "System" / "Archive" / "Unused Files"
    dest_dir.mkdir(parents=True, exist_ok=True)
    moved = 0
    for af in unused:
        dest = dest_dir / af.name
        idx = 2
        while dest.exists():
            dest = dest_dir / f"{af.stem} ({idx}){af.suffix}"
            idx += 1
        shutil.move(str(af), str(dest))
        print(f"Archived {af.relative_to(root).as_posix()} -> {dest.relative_to(root).as_posix()}")
        moved += 1
    print(f"Archived {moved} attachment(s) ({total_bytes / (1024 * 1024):.2f} MB) to System/Archive/Unused Files/.")
    return 0


def cmd_weekly_review(root: pathlib.Path, write: bool, days: int = 7) -> int:
    tz = ZoneInfo("Europe/Copenhagen")
    today = dt.datetime.now(tz).date()
    start = today - dt.timedelta(days=max(1, days) - 1)
    deadline_horizon = today + dt.timedelta(days=21)
    iso_year, iso_week, _ = today.isocalendar()
    week_id = f"{iso_year}-W{iso_week:02d}"

    # 1. Open tasks & upcoming dated deadlines across active notes and Inbox/
    open_by_note: list[tuple[str, int]] = []
    upcoming_deadlines: list[tuple[str, str, str]] = []
    date_re = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
    for p in iter_task_notes(root):
        rel = p.relative_to(root).as_posix()
        count = 0
        for raw in p.read_text(encoding="utf-8").splitlines():
            if TRIGGER_LINE_RE.match(raw):
                continue
            if re.match(r"^\s*-\s*\[\s\]\s+", raw):
                count += 1
                task_txt = re.sub(r"^\s*-\s*\[\s\]\s+", "", raw).strip()
                dm = date_re.search(task_txt)
                if dm:
                    try:
                        d_obj = dt.date.fromisoformat(dm.group(1))
                    except ValueError:
                        d_obj = None
                    if d_obj and d_obj <= deadline_horizon:
                        upcoming_deadlines.append((dm.group(1), pathlib.Path(rel).stem, task_txt))
        if count:
            open_by_note.append((rel, count))
    upcoming_deadlines.sort(key=lambda item: item[0])
    total_open = sum(c for _, c in open_by_note)

    # 2. Daily notes & completed tasks in the window
    daily_links: list[str] = []
    completed_items: list[str] = []
    daily_dir = root / "Daily"
    if daily_dir.exists():
        for p in sorted(daily_dir.glob("*.md")):
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", p.stem):
                continue
            try:
                p_date = dt.date.fromisoformat(p.stem)
            except ValueError:
                continue
            if start <= p_date <= today:
                daily_links.append(f"[[Daily/{p.stem}|{p.stem}]]")
                for raw in p.read_text(encoding="utf-8").splitlines():
                    if re.match(r"^\s*[-*]\s*\[[xX]\]\s+(?!@agent\b|Triage to Agent\b)", raw):
                        item = re.sub(r"^\s*[-*]\s*\[[xX]\]\s+", "", raw).strip()
                        if item:
                            completed_items.append(f"- `{p.stem}` — {item}")

    # 3. Books & Watchlist stats
    book_counts = {"reading": 0, "to-read": 0, "finished": 0}
    reading_now: list[str] = []
    books_dir = root / "References" / "Books"
    if books_dir.exists():
        for p in sorted(books_dir.glob("*.md")):
            fm = _parse_frontmatter_simple(p.read_text(encoding="utf-8"))
            st = fm.get("status", "").lower()
            if st in book_counts:
                book_counts[st] += 1
            if st == "reading":
                reading_now.append(f"[[References/Books/{p.stem}|{p.stem}]]")

    watch_counts = {"watching": 0, "watchlist": 0, "watched": 0}
    watched_recent: list[str] = []
    watch_dir = root / "References" / "Watchlist"
    if watch_dir.exists():
        for p in sorted(watch_dir.glob("*.md")):
            fm = _parse_frontmatter_simple(p.read_text(encoding="utf-8"))
            st = fm.get("status", "").lower()
            if st == "to-watch":
                st = "watchlist"
            if st in watch_counts:
                watch_counts[st] += 1
            wd = fm.get("watched_date", "")[:10]
            if re.match(r"^\d{4}-\d{2}-\d{2}$", wd):
                try:
                    wd_date = dt.date.fromisoformat(wd)
                except ValueError:
                    wd_date = None
                if wd_date and start <= wd_date <= today:
                    watched_recent.append(f"[[References/Watchlist/{p.stem}|{p.stem}]] (`{wd}`)")

    # 4. Health & Training highlights
    health_bullets: list[str] = []
    health_log = root / "Health Metrics Log.md"
    if health_log.exists():
        htxt = health_log.read_text(encoding="utf-8")
        m_block = re.search(r"<!-- HEALTH-DATA:START -->([\s\S]*?)<!-- HEALTH-DATA:END -->", htxt)
        snippet = m_block.group(1) if m_block else htxt
        for raw in snippet.splitlines():
            if raw.startswith("- **") and len(health_bullets) < 4:
                health_bullets.append(raw.strip())
    hevy_summary = root / "Hevy Workout Summary.md"
    hevy_line = ""
    if hevy_summary.exists():
        for raw in hevy_summary.read_text(encoding="utf-8").splitlines():
            if raw.startswith("- **Total workouts:**"):
                hevy_line = raw.strip()
                break

    # 5. Vault queue status
    active_triggers = len(scan_triggers(root))
    stale_threads = len(scan_completed_agent_threads(root, min_age_minutes=30.0))

    lines = [
        "---",
        "type: weekly-review",
        f"week: {week_id}",
        f"period_start: {start.isoformat()}",
        f"period_end: {today.isoformat()}",
        f"created: {today.isoformat()}",
        "tags:",
        "  - review",
        "---",
        "",
        f"# Weekly Review — {week_id}",
        "",
        f"*{start.isoformat()} – {today.isoformat()} · Europe/Copenhagen*",
        "",
        "## Dated & Upcoming Tasks (≤21 days)",
    ]
    if upcoming_deadlines:
        for due_s, note_stem, task_txt in upcoming_deadlines:
            lines.append(f"- `{due_s}` — **{note_stem}**: {task_txt}")
    else:
        lines.append("- None dated in the next 21 days.")

    lines.extend(["", f"## Open Tasks ({total_open})"])
    if open_by_note:
        for rel, cnt in sorted(open_by_note, key=lambda x: (-x[1], x[0])):
            stem = pathlib.Path(rel).stem
            lines.append(f"- [[{rel[:-3]}|{stem}]] — {cnt} open")
    else:
        lines.append("- Active notes and `Inbox/` have zero open tasks.")

    if completed_items:
        lines.extend(["", f"## Completed in Daily Logs ({len(completed_items)})", *completed_items[:15]])

    lines.extend(["", "## Health & Training"])
    if health_bullets:
        lines.extend(health_bullets)
    if hevy_line:
        lines.append(f"{hevy_line} · [[Hevy Workout Summary]]")
    if not health_bullets and not hevy_line:
        lines.append("- No synced health metrics found yet.")

    lines.extend([
        "",
        "## Books & Watchlist",
        f"- **Books:** {book_counts['reading']} reading · {book_counts['to-read']} to read · {book_counts['finished']} finished"
        + (f" ({', '.join(reading_now)})" if reading_now else ""),
        f"- **Watchlist:** {watch_counts['watching']} watching · {watch_counts['watchlist']} to watch · {watch_counts['watched']} watched",
    ])
    if watched_recent:
        lines.append(f"- **Watched this week:** {', '.join(watched_recent[:8])}")

    lines.extend([
        "",
        "## Daily Notes & Vault Health",
        "- **Daily logs:** " + (" · ".join(daily_links) if daily_links else "none"),
        f"- **Automation:** {active_triggers} active trigger(s) · {stale_threads} note(s) with stale `@agent` threads",
        "",
        "---",
        "[[Home]] · [[INDEX]]",
        "",
    ])

    output = "\n".join(lines)
    if write:
        out_path = root / "Daily" / "Weekly" / f"{week_id}.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Wrote weekly review to {out_path.relative_to(root).as_posix()}")
    else:
        sys.stdout.write(output)
    return 0


def cmd_check(root: pathlib.Path) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Validate JSON files in .obsidian/ if present
    obsidian_dir = root / ".obsidian"
    json_files = sorted(obsidian_dir.rglob("*.json")) if obsidian_dir.exists() else []
    for jf in json_files:
        try:
            json.loads(jf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in {jf.relative_to(root)}: {exc}")

    # 2. Verify any .base files contain views/filters
    base_files = sorted(root.rglob("*.base"))
    for bf in base_files:
        txt = bf.read_text(encoding="utf-8")
        if "views:" not in txt or "filters:" not in txt:
            errors.append(f"Missing views/filters in {bf.relative_to(root)}")

    # 3. Verify zero dataviewjs, dataview, or task-query blocks in active notes (and all Daily/)
    for md in iter_active_notes(root, include_historical_daily=True):
        txt = md.read_text(encoding="utf-8")
        if re.search(r"```(?:dataviewjs|dataview|task-query)\b", txt, re.IGNORECASE):
            errors.append(f"Disallowed query block in {md.relative_to(root)}")

    # 4. Verify all [[wikilinks]] in active notes resolve to existing vault files
    all_files = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    by_stem: dict[str, list[str]] = {}
    for rel in all_files:
        p = pathlib.Path(rel)
        if p.suffix == ".md":
            by_stem.setdefault(p.stem, []).append(rel)

    active_notes = iter_active_notes(root, include_historical_daily=False)
    for md in active_notes:
        cleaned = strip_code(md.read_text(encoding="utf-8"))
        for m in re.finditer(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]", cleaned):
            target = m.group(1).strip()
            if target in all_files or (target + ".md") in all_files or target in by_stem:
                continue
            errors.append(f"Broken wikilink [[{target}]] in {md.relative_to(root)}")

    # 5. Verify .base paths referenced in .scripts/ exist
    scripts_dir = root / ".scripts"
    if scripts_dir.exists():
        base_ref_re = re.compile(r"(?:Templates/Bases|References|Notes)/[A-Za-z0-9_./-]+\.base")
        for sf in sorted(scripts_dir.rglob("*")):
            if not sf.is_file() or "__pycache__" in sf.parts:
                continue
            if sf.suffix not in {".py", ".sh", ".example", ".md"}:
                continue
            try:
                stxt = sf.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for m in base_ref_re.finditer(stxt):
                ref = m.group(0)
                if ref not in all_files:
                    errors.append(f"Missing .base reference {ref} in {sf.relative_to(root)}")

    # 6. Warn on large files (>10 MiB) outside .git/ and .obsidian/
    max_bytes = 10 * 1024 * 1024
    for rel in sorted(all_files):
        if rel.startswith(".obsidian/"):
            continue
        p = root / rel
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > max_bytes:
            warnings.append(f"Large file ({size / (1024 * 1024):.1f} MB): {rel}")

    # 7. Warn on unreferenced attachments in Files/
    for af in find_unreferenced_attachments(root, base_files=base_files):
        warnings.append(f"Unreferenced attachment: {af.relative_to(root).as_posix()}")

    for warn in warnings:
        print(f"[WARN] {warn}", file=sys.stderr)

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    warn_note = f" ({len(warnings)} warning(s))" if warnings else ""
    print(
        f"[PASS] Checked {len(json_files)} .obsidian JSON files, "
        f"{len(base_files)} .base file(s), zero query blocks, active wikilinks, "
        f"script .base refs, file sizes, and attachments{warn_note}."
    )
    return 0


def cmd_news(limit: int = 3) -> int:
    """Fetch top headlines from DR.dk and BBC News RSS feeds."""
    for name, url in NEWS_FEEDS:
        print(f"## {name}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                xml_root = ET.fromstring(resp.read())
            items = xml_root.findall(".//item")[:limit]
            if not items:
                print("- *(no headlines returned)*")
            for item in items:
                raw_title = (item.findtext("title") or "").strip()
                title = html.unescape(re.sub(r"\s+-\s+BBC$", "", raw_title))
                link = (item.findtext("link") or "").strip()
                print(f"- [{title}]({link})" if link else f"- {title}")
        except Exception as exc:
            print(f"- *(feed unavailable: {exc})*")
        print()
    return 0


def fetch_usage_groups() -> tuple[list[dict[str, object]] | None, str | None]:
    """Query agy usage --json and return (groups, error_message)."""
    agy_bin = shutil.which("agy")
    if not agy_bin:
        fallback = pathlib.Path.home() / ".local" / "bin" / "agy"
        if fallback.exists():
            agy_bin = str(fallback)
    if not agy_bin:
        return None, "agy CLI unavailable"

    env = os.environ.copy()
    if sys.platform.startswith("linux") and not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        env.setdefault("SSH_CONNECTION", "127.0.0.1 0 127.0.0.1 22")
        env.pop("DBUS_SESSION_BUS_ADDRESS", None)

    try:
        proc = subprocess.run(
            [agy_bin, "usage", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
            env=env,
            check=False,
        )
    except Exception as exc:
        return None, f"quota unavailable: {exc}"

    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip().splitlines()
        detail = msg[0][:120] if msg else f"exit {proc.returncode}"
        return None, f"quota unavailable: {detail}"

    try:
        payload = json.loads(proc.stdout)
        groups = payload["command"]["data"]["groups"]
    except Exception as exc:
        return None, f"quota parse error: {exc}"

    if not isinstance(groups, list):
        return None, "quota parse error: groups is not a list"

    return groups, None


def parse_threshold(raw: float | str | None, default: float = 0.25) -> float:
    """Parse a quota threshold expressed as 0..1 or 0..100 percentage."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return default
    try:
        val = float(raw)
    except (ValueError, TypeError):
        return default
    if val > 1.0:
        val /= 100.0
    return max(0.0, min(1.0, val))


def select_model(effort: str = "medium", threshold: float | None = None) -> tuple[str | None, str]:
    """Return (override_model_or_None, reason) based on env overrides and Gemini quota."""
    override = os.environ.get("OBSIDIAN_BRAIN_MODEL", "").strip()
    if override:
        return override, f"using OBSIDIAN_BRAIN_MODEL={override}"

    gemini_model = GEMINI_DEFAULT_BY_EFFORT.get(
        (effort or "medium").lower(), "gemini-helium-high"
    )

    eff_threshold = (
        parse_threshold(threshold)
        if threshold is not None
        else parse_threshold(os.environ.get("OBSIDIAN_BRAIN_FALLBACK_THRESHOLD"), default=0.25)
    )

    groups, err = fetch_usage_groups()
    if groups is None:
        return gemini_model, f"usage unavailable ({err}); using {gemini_model}"

    gemini_vals: list[float] = []
    claude_vals: list[float] = []
    for group in groups:
        g_name = str(group.get("name") or "").lower()
        buckets = group.get("buckets") or []
        is_gemini = "gemini" in g_name or any(
            str(b.get("id") or "").startswith("gemini-") for b in buckets
        )
        is_claude = ("claude" in g_name or "gpt" in g_name) or any(
            str(b.get("id") or "").startswith("3p-") for b in buckets
        )
        for b in buckets:
            frac = b.get("remaining_fraction")
            if frac is None:
                continue
            fval = float(frac)
            if is_gemini:
                gemini_vals.append(fval)
            elif is_claude:
                claude_vals.append(fval)

    gemini_min = min(gemini_vals) if gemini_vals else None
    claude_min = min(claude_vals) if claude_vals else None

    if gemini_min is None:
        return gemini_model, f"Gemini quota bucket not found; using {gemini_model}"

    if gemini_min < eff_threshold:
        claude_model = CLAUDE_FALLBACK_BY_EFFORT.get(
            (effort or "medium").lower(), "claude-sonnet-5-5-medium"
        )
        if claude_min is None or (claude_min > gemini_min and claude_min > 0.0):
            return (
                claude_model,
                f"Gemini low ({round(gemini_min * 100)}% < {round(eff_threshold * 100)}%); "
                f"switching to {claude_model} (Claude {round((claude_min or 0.0) * 100)}%)",
            )
        return (
            gemini_model,
            f"Gemini low ({round(gemini_min * 100)}%), but Claude not higher "
            f"({round(claude_min * 100)}%); keeping {gemini_model}",
        )

    return (
        gemini_model,
        f"Gemini healthy ({round(gemini_min * 100)}% >= {round(eff_threshold * 100)}%); "
        f"using {gemini_model}",
    )


def cmd_pick_model(effort: str, threshold_raw: str | None) -> int:
    thr = parse_threshold(threshold_raw) if threshold_raw is not None else None
    model, reason = select_model(effort=effort, threshold=thr)
    print(f"[pick-model] {reason}", file=sys.stderr)
    if model:
        print(model)
    return 0


def cmd_usage() -> int:
    """Print a 1-line Antigravity model quota summary via agy usage --json."""
    groups, err = fetch_usage_groups()
    if groups is None:
        print(f"*({err})*")
        return 1

    tz = ZoneInfo("Europe/Copenhagen")
    today = dt.datetime.now(tz).date()
    group_labels = {
        "Gemini Models": "Gemini",
        "Claude and GPT models": "Claude/GPT",
    }
    window_labels = {"5h": "5h", "weekly": "wk"}
    window_order = {"5h": 0, "weekly": 1}

    parts: list[str] = []
    for group in groups:
        g_name = str(group.get("name") or "").strip()
        label = group_labels.get(g_name, g_name)
        buckets = sorted(
            group.get("buckets") or [],
            key=lambda b: window_order.get(str(b.get("window") or ""), 99),
        )
        b_strs: list[str] = []
        for b in buckets:
            frac = b.get("remaining_fraction")
            if frac is None:
                continue
            pct = round(float(frac) * 100)
            win_key = str(b.get("window") or "")
            win_label = window_labels.get(win_key, win_key or str(b.get("name") or ""))
            reset_raw = str(b.get("reset_time") or "").strip()
            if reset_raw:
                try:
                    reset_dt = dt.datetime.fromisoformat(reset_raw.replace("Z", "+00:00")).astimezone(tz)
                    reset_fmt = reset_dt.strftime("%H:%M") if reset_dt.date() == today else reset_dt.strftime("%d %b %H:%M")
                    b_strs.append(f"`{pct}%` ({win_label}, `{reset_fmt}`)")
                except ValueError:
                    b_strs.append(f"`{pct}%` ({win_label})")
            else:
                b_strs.append(f"`{pct}%` ({win_label})")
        if b_strs:
            parts.append(f"{label} " + " · ".join(b_strs))

    if not parts:
        print("*(no quota data returned)*")
        return 1

    print(" | ".join(parts))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Obsidian vault helper CLI")
    parser.add_argument(
        "--root",
        default=str(DEFAULT_ROOT),
        help="Path to Obsidian vault root (default: repository root)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tasks", help="List open - [ ] tasks across active notes and Inbox/")
    triggers_p = sub.add_parser("triggers", help="List active Triage and @agent trigger checkboxes")
    triggers_p.add_argument("--json", action="store_true", help="Output JSON array")
    bundle_p = sub.add_parser("bundle", help="Bundle vault Markdown into one context file")
    bundle_p.add_argument("--out", default=None, help="Output file path (default: stdout)")
    sub.add_parser("check", help="Validate JSON configs, .base files, syntax, and wikilinks")
    news_p = sub.add_parser("news", help="Fetch top DR.dk and BBC News headlines")
    news_p.add_argument("--limit", type=int, default=3, help="Headlines per feed (default: 3)")
    sub.add_parser("usage", help="Print a 1-line Antigravity model quota summary")
    pick_p = sub.add_parser("pick-model", help="Print fallback model when Gemini quota is low")
    pick_p.add_argument("--effort", default="medium", help="Requested reasoning effort (default: medium)")
    pick_p.add_argument("--threshold", default=None, help="Fallback threshold as 0..1 or 0..100 (default: 0.25)")
    stale_p = sub.add_parser("stale-threads", help="List active notes with completed @agent lines")
    stale_p.add_argument("--min-age", type=float, default=30.0, help="Minimum file age in minutes (default: 30)")
    stale_p.add_argument("--json", action="store_true", help="Output JSON array")
    clean_p = sub.add_parser("clean-files", help="List or archive unreferenced attachments in Files/")
    clean_p.add_argument("--archive", action="store_true", help="Move unused files into System/Archive/Unused Files/")
    weekly_p = sub.add_parser("weekly-review", help="Generate a weekly vault review digest")
    weekly_p.add_argument("--write", action="store_true", help="Write Daily/Weekly/YYYY-Www.md")
    weekly_p.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7)")

    args = parser.parse_args()
    root = pathlib.Path(args.root).resolve()
    if args.cmd == "tasks":
        return cmd_tasks(root)
    if args.cmd == "triggers":
        return cmd_triggers(root, args.json)
    if args.cmd == "bundle":
        return cmd_bundle(root, args.out)
    if args.cmd == "check":
        return cmd_check(root)
    if args.cmd == "news":
        return cmd_news(args.limit)
    if args.cmd == "usage":
        return cmd_usage()
    if args.cmd == "pick-model":
        return cmd_pick_model(args.effort, args.threshold)
    if args.cmd == "stale-threads":
        return cmd_stale_threads(root, args.min_age, args.json)
    if args.cmd == "clean-files":
        return cmd_clean_files(root, args.archive)
    if args.cmd == "weekly-review":
        return cmd_weekly_review(root, args.write, args.days)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
