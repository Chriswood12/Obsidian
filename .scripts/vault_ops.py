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
    for name in ("NOW.md", "INDEX.md", "AGENTS.md"):
        p = root / name
        if p.exists():
            notes.append(p)
    for folder in ("Inbox", "Notes"):
        d = root / folder
        if d.exists():
            notes.extend(sorted(d.rglob("*.md")))
    daily = root / "Daily"
    if daily.exists():
        for p in sorted(daily.glob("*.md")):
            if include_historical_daily or p.stem >= "2026-12-17":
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
STALE_THREAD_EXCLUDED_FILES = frozenset({"Notes/Reference/VPS Obsidian Brain.md"})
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
    now_file = root / "NOW.md"
    if now_file.exists():
        notes.append(now_file)
    for p in sorted(root.rglob("*.md")):
        rel_parts = p.relative_to(root).parts
        if any(part.startswith(".") or part == "Templates" for part in rel_parts):
            continue
        rel = p.relative_to(root).as_posix()
        if rel == "NOW.md" or rel in SKIP_ROOT_DOCS:
            continue
        notes.append(p)
    return notes


def scan_triggers(root: pathlib.Path) -> list[dict[str, object]]:
    """Return active, unprocessed Triage and @agent trigger lines across the vault."""
    found: list[dict[str, object]] = []
    for path in iter_trigger_notes(root):
        rel = path.relative_to(root).as_posix()
        is_now = rel == "NOW.md"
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
    targets: list[pathlib.Path] = []
    for folder in ("Notes", "Inbox"):
        d = root / folder
        if d.exists():
            targets.extend(sorted(d.rglob("*.md")))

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
        print("No open tasks found in Notes/ or Inbox/.")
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
    """Find notes in Notes/ containing completed '@agent ... · *done HH:MM ✓*' lines."""
    notes_dir = root / "Notes"
    if not notes_dir.exists():
        return []
    now_ts = time.time()
    min_age_seconds = max(0.0, float(min_age_minutes)) * 60.0
    items: list[dict[str, object]] = []
    for path in sorted(notes_dir.rglob("*.md")):
        rel_parts = path.relative_to(root).parts
        if any(part.startswith(".") for part in rel_parts):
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
    for name in ("NOW.md", "INDEX.md", "AGENTS.md"):
        p = root / name
        if p.exists():
            sections.append(f"<!-- FILE: {name} -->\n\n{p.read_text(encoding='utf-8').strip()}")

    notes_dir = root / "Notes"
    if notes_dir.exists():
        for p in sorted(notes_dir.rglob("*.md")):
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


def cmd_check(root: pathlib.Path) -> int:
    errors: list[str] = []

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

    for md in iter_active_notes(root, include_historical_daily=False):
        cleaned = strip_code(md.read_text(encoding="utf-8"))
        for m in re.finditer(r"\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]", cleaned):
            target = m.group(1).strip()
            if target in all_files or (target + ".md") in all_files or target in by_stem:
                continue
            errors.append(f"Broken wikilink [[{target}]] in {md.relative_to(root)}")

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print(
        f"[PASS] Checked {len(json_files)} .obsidian JSON files, "
        f"{len(base_files)} .base file(s), zero query blocks, and all active wikilinks."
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
    if sys.platform.startswith("linux") and not env.get("DBUS_SESSION_BUS_ADDRESS"):
        env.setdefault("SSH_CONNECTION", "127.0.0.1 0 127.0.0.1 22")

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

    eff_threshold = (
        parse_threshold(threshold)
        if threshold is not None
        else parse_threshold(os.environ.get("OBSIDIAN_BRAIN_FALLBACK_THRESHOLD"), default=0.25)
    )

    groups, err = fetch_usage_groups()
    if groups is None:
        return None, f"usage unavailable ({err}); using default Gemini"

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
        return None, "Gemini quota bucket not found; using default Gemini"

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
            None,
            f"Gemini low ({round(gemini_min * 100)}%), but Claude not higher "
            f"({round(claude_min * 100)}%); keeping default Gemini",
        )

    return (
        None,
        f"Gemini healthy ({round(gemini_min * 100)}% >= {round(eff_threshold * 100)}%); "
        f"using default Gemini",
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
    sub.add_parser("tasks", help="List open - [ ] tasks across Notes/ and Inbox/")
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
    stale_p = sub.add_parser("stale-threads", help="List Notes/ files with completed @agent lines")
    stale_p.add_argument("--min-age", type=float, default=30.0, help="Minimum file age in minutes (default: 30)")
    stale_p.add_argument("--json", action="store_true", help="Output JSON array")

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
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
