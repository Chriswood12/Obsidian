#!/usr/bin/env python3
"""Zero-dependency vault helper for tasks, Colab/Gemini bundling, news, and integrity checks."""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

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
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
