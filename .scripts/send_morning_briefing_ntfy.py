#!/usr/bin/env python3
"""Parse an Obsidian Daily Note's Morning Briefing and push it via ntfy."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_NTFY_SERVER = "https://ntfy.sh"
DEFAULT_PRIORITY = 4
DEFAULT_MAX_CHARS = 1000
DAILY_FILE_RE = re.compile(r"^Daily/(\d{4}-\d{2}-\d{2})\.md$")
MORNING_BRIEFING_HEADING_RE = re.compile(r"^##\s+Morning Briefing\b", re.MULTILINE)
TOPIC_RE = re.compile(r"^[-_A-Za-z0-9]{1,64}$")
DATAVIEW_FIELD_RE = re.compile(
    r"\s*\[(?:due|scheduled|completion|repeat|priority|start|created)::[^\]]+\]",
    re.IGNORECASE,
)
WIKILINK_ONLY_PAREN_RE = re.compile(
    r"\(\s*(?:\[\[[^\]]+\]\](?:\s*[·,/&]\s*|\s+)*)+\)"
)
TRAILING_CITATION_PAREN_RE = re.compile(
    r"\s*\((?:carried over from|carry-forward from|from)\s+[^)]+\)\s*$",
    re.IGNORECASE,
)
WIKILINK_ALIAS_RE = re.compile(r"\[\[[^\]|]+\|([^\]]+)\]\]")
WIKILINK_PLAIN_RE = re.compile(r"\[\[([^\]]+)\]\]")
PRIORITY_ALIASES = {
    "min": 1,
    "1": 1,
    "low": 2,
    "2": 2,
    "default": 3,
    "3": 3,
    "high": 4,
    "4": 4,
    "max": 5,
    "urgent": 5,
    "5": 5,
}


def clean_markdown(text: str) -> str:
    """Strip Dataview fields, Obsidian wikilinks, and noisy Markdown syntax."""
    cleaned = DATAVIEW_FIELD_RE.sub("", text)
    cleaned = WIKILINK_ONLY_PAREN_RE.sub("", cleaned)
    cleaned = TRAILING_CITATION_PAREN_RE.sub("", cleaned)
    cleaned = WIKILINK_ALIAS_RE.sub(r"\1", cleaned)
    cleaned = WIKILINK_PLAIN_RE.sub(lambda m: m.group(1).split("/")[-1], cleaned)
    cleaned = cleaned.replace("**", "").replace("*", "").replace("`", "")
    cleaned = re.sub(r"\s*\(\s*\)", "", cleaned)
    cleaned = cleaned.replace("—", "-").replace("–", "-")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    return cleaned.strip()


def truncate(text: str, limit: int) -> str:
    """Truncate text cleanly at a word boundary if it exceeds limit."""
    if len(text) <= limit:
        return text
    if limit <= 3:
        return text[:limit]
    cutoff = text.rfind(" ", 0, limit - 3)
    if cutoff < limit // 2:
        cutoff = limit - 3
    return text[:cutoff].rstrip(" ,;:-") + "..."


def _split_sections(lines: list[str], level: int) -> dict[str, list[str]]:
    """Split markdown lines into {heading: body_lines} for the given heading level."""
    prefix = "#" * level + " "
    sections: dict[str, list[str]] = {}
    current_heading: str | None = None
    for line in lines:
        if line.startswith(prefix) and not line.startswith("#" * (level + 1)):
            current_heading = line[len(prefix) :].strip()
            sections.setdefault(current_heading, [])
        elif current_heading is not None:
            sections[current_heading].append(line)
    return sections


def _extract_open_tasks(lines: list[str]) -> list[str]:
    """Extract unchecked markdown tasks from section lines."""
    tasks: list[str] = []
    for line in lines:
        match = re.match(r"^\s*-\s*\[\s\]\s+(.+)$", line)
        if match:
            cleaned = clean_markdown(match.group(1))
            if cleaned:
                tasks.append(cleaned)
    return tasks


def _extract_calendar_label(raw_header: str) -> str:
    """Extract a concise calendar source label from a top-level Calendar bullet."""
    plain = clean_markdown(raw_header.rstrip(":")).strip()
    paren_match = re.search(r"\(([^)]+)\)", plain)
    if paren_match:
        inner = paren_match.group(1).strip()
        if "@" in inner:
            prefix = plain[: paren_match.start()].strip()
            return prefix or inner
        inner = re.sub(r"^Calendar\s*-\s*", "", inner, flags=re.IGNORECASE)
        first_part = inner.split(",")[0].strip()
        if first_part:
            return truncate(first_part, 25)
    before_colon = plain.split(":")[0].strip()
    return truncate(before_colon or "Calendar", 25)


def _parse_calendar(lines: list[str]) -> tuple[list[str], str | None]:
    """Extract today's calendar events and optional looking-ahead summary."""
    events: list[str] = []
    looking_ahead_parts: list[str] = []
    groups: list[tuple[str, list[str]]] = []
    current_group_raw: str | None = None
    current_children: list[str] = []

    for line in lines:
        if re.match(r"^-\s+", line):
            if current_group_raw is not None:
                groups.append((current_group_raw, current_children))
            current_group_raw = line[2:].strip()
            current_children = []
        elif re.match(r"^  +-\s+", line) and current_group_raw is not None:
            child = clean_markdown(re.sub(r"^  +-\s+", "", line))
            if child:
                current_children.append(child)
        else:
            stripped = line.strip()
            if stripped:
                if current_group_raw is not None:
                    groups.append((current_group_raw, current_children))
                    current_group_raw = None
                    current_children = []
                looking_ahead_parts.append(stripped)

    if current_group_raw is not None:
        groups.append((current_group_raw, current_children))

    for group_raw, children in groups:
        if not children:
            cleaned_group = clean_markdown(group_raw)
            if "no events scheduled today" in cleaned_group.lower():
                continue
            if cleaned_group:
                events.append(truncate(cleaned_group, 110))
            continue

        label = _extract_calendar_label(group_raw)
        for child in children:
            events.append(truncate(f"[{label}] {child}", 110))

    total_events = len(events)
    if total_events > 6:
        events = events[:6] + [f"... (+{total_events - 6} more)"]

    looking_ahead: str | None = None
    if not events:
        events = ["No events today"]
        for part in looking_ahead_parts:
            cleaned_part = clean_markdown(part)
            if cleaned_part.lower().startswith("looking ahead"):
                cleaned_part = re.sub(
                    r"^looking ahead(?:\s+to)?\s*:?\s*",
                    "",
                    cleaned_part,
                    flags=re.IGNORECASE,
                )
                if cleaned_part:
                    looking_ahead = truncate(f"Next: {cleaned_part}", 120)
                break

    return events, looking_ahead


def _normalize_for_dedup(text: str) -> str:
    """Normalize text for case- and punctuation-insensitive duplicate detection."""
    return re.sub(r"[^a-z0-9æøå]+", " ", text.lower()).strip()


def _is_duplicate_of_priorities(candidate: str, priorities: list[str]) -> bool:
    """Return True if candidate overlaps substantially with any priority line."""
    norm_cand = _normalize_for_dedup(candidate)
    if not norm_cand:
        return True
    if "added to top priorities" in norm_cand:
        return True
    for prio in priorities:
        norm_prio = _normalize_for_dedup(prio)
        if not norm_prio:
            continue
        if norm_cand in norm_prio or norm_prio in norm_cand:
            return True
        cand_words = {w for w in norm_cand.split() if len(w) > 3}
        prio_words = {w for w in norm_prio.split() if len(w) > 3}
        if cand_words and prio_words:
            overlap = len(cand_words & prio_words) / min(len(cand_words), len(prio_words))
            if overlap >= 0.6:
                return True
    return False


def _parse_deadlines(lines: list[str], priorities: list[str]) -> list[str]:
    """Extract up to 2 upcoming deadlines or non-duplicate due-today items."""
    upcoming: list[str] = []
    due_today: list[str] = []
    current_bucket: str | None = None

    for line in lines:
        if re.match(r"^-\s+", line):
            lower = clean_markdown(line[2:]).lower()
            if "upcoming deadlines" in lower:
                current_bucket = "upcoming"
            elif "due today" in lower:
                current_bucket = "due_today"
            else:
                current_bucket = None
        elif re.match(r"^  +-\s+", line) and current_bucket is not None:
            item = clean_markdown(re.sub(r"^  +-\s+", "", line))
            if not item:
                continue
            if current_bucket == "upcoming":
                upcoming.append(truncate(item, 110))
            elif current_bucket == "due_today" and not _is_duplicate_of_priorities(
                item, priorities
            ):
                due_today.append(truncate(item, 110))

    combined = upcoming + due_today
    return combined[:2]


def _parse_inbox_alerts(lines: list[str]) -> list[str]:
    """Extract actionable Inbox or Gmail alerts, skipping empty-status lines."""
    skip_phrases = (
        "inbox zero",
        "no new unsummarized notes",
        "no new actionable items",
    )
    alerts: list[str] = []
    for line in lines:
        if re.match(r"^-\s+", line):
            cleaned = clean_markdown(line[2:]).rstrip(":").strip()
            lower = cleaned.lower()
            if not cleaned or any(phrase in lower for phrase in skip_phrases):
                continue
            alerts.append(truncate(cleaned, 110))
            if len(alerts) >= 2:
                break
    return alerts


def parse_daily_note(content: str, note_date: str) -> dict:
    """Parse a Daily Note markdown document into structured briefing data."""
    try:
        dt = datetime.strptime(note_date, "%Y-%m-%d")
        title = f"Morning Briefing - {dt.strftime('%a')} {dt.day} {dt.strftime('%b')}"
    except ValueError:
        title = f"Morning Briefing - {note_date}"

    h2_sections = _split_sections(content.splitlines(), level=2)

    priorities = [truncate(t, 110) for t in _extract_open_tasks(h2_sections.get("Top Priorities", []))][:4]
    if not priorities:
        priorities = [truncate(t, 110) for t in _extract_open_tasks(h2_sections.get("Tasks", []))][:3]

    briefing_lines = h2_sections.get("Morning Briefing", [])
    h3_sections = _split_sections(briefing_lines, level=3)

    calendar_lines = h3_sections.get("Calendar (Today)", [])
    calendar, looking_ahead = _parse_calendar(calendar_lines)

    open_tasks_lines = h3_sections.get("Open Tasks & Carry-Over", [])
    deadlines = _parse_deadlines(open_tasks_lines, priorities)

    inbox_lines = (
        h3_sections.get("Inbox & Gmail Triage")
        or h3_sections.get("Inbox Triage")
        or []
    )
    alerts = _parse_inbox_alerts(inbox_lines)

    return {
        "date": note_date,
        "title": title,
        "priorities": priorities,
        "calendar": calendar,
        "looking_ahead": looking_ahead,
        "deadlines": deadlines,
        "alerts": alerts,
    }


def format_pager_message(parsed: dict, max_chars: int = DEFAULT_MAX_CHARS) -> tuple[str, str]:
    """Render parsed briefing data into a concise plain-text notification."""
    blocks: list[str] = []

    priorities = parsed.get("priorities") or ["No open priorities"]
    blocks.append("TOP PRIORITIES\n" + "\n".join(f"- {item}" for item in priorities))

    cal_lines = [f"- {item}" for item in (parsed.get("calendar") or ["No events today"])]
    if parsed.get("looking_ahead"):
        cal_lines.append(f"- {parsed['looking_ahead']}")
    blocks.append("CALENDAR\n" + "\n".join(cal_lines))

    if parsed.get("deadlines"):
        blocks.append(
            "DEADLINES\n" + "\n".join(f"- {item}" for item in parsed["deadlines"])
        )

    if parsed.get("alerts"):
        blocks.append(
            "INBOX / GMAIL\n" + "\n".join(f"- {item}" for item in parsed["alerts"])
        )

    message = "\n\n".join(blocks)
    if len(message) > max_chars:
        lines = message.splitlines()
        kept: list[str] = []
        total = 0
        reserve = 4  # "\n..."
        for line in lines:
            added_len = len(line) + (1 if kept else 0)
            if total + added_len + reserve > max_chars:
                break
            kept.append(line)
            total += added_len
        if kept:
            message = "\n".join(kept).rstrip() + "\n..."
        else:
            message = truncate(message, max_chars)

    return parsed["title"], message


def _run_git(args: list[str], cwd: Path) -> str:
    """Run a git command and return stdout, raising RuntimeError on failure."""
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed (exit {proc.returncode}): {proc.stderr.strip()}"
        )
    return proc.stdout


def find_new_briefings_in_diff(
    before_sha: str, after_sha: str, repo_root: Path
) -> list[Path]:
    """Return Daily note paths where '## Morning Briefing' was newly added in the diff."""
    if not before_sha or set(before_sha) == {"0"}:
        return []

    diff_out = _run_git(
        ["diff", "--name-status", before_sha, after_sha, "--", "Daily/"],
        cwd=repo_root,
    )

    candidates: list[Path] = []
    for raw_line in diff_out.splitlines():
        parts = raw_line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0].strip()
        rel_path = parts[-1].strip()
        if not DAILY_FILE_RE.match(rel_path):
            continue
        if not (status.startswith("A") or status.startswith("M")):
            continue

        after_text = _run_git(["show", f"{after_sha}:{rel_path}"], cwd=repo_root)
        if not MORNING_BRIEFING_HEADING_RE.search(after_text):
            continue

        if status.startswith("M"):
            before_text = _run_git(["show", f"{before_sha}:{rel_path}"], cwd=repo_root)
            if MORNING_BRIEFING_HEADING_RE.search(before_text):
                continue

        candidates.append(repo_root / rel_path)

    return sorted(candidates, key=lambda p: p.name)


def build_click_url(
    note_rel_path: str, repo: str | None, obsidian_vault: str | None
) -> str | None:
    """Build an Obsidian URI or GitHub file URL for notification click actions."""
    vault = (obsidian_vault or "").strip()
    if vault:
        note_target = note_rel_path[:-3] if note_rel_path.endswith(".md") else note_rel_path
        return (
            "obsidian://open?vault="
            + urllib.parse.quote(vault, safe="")
            + "&file="
            + urllib.parse.quote(note_target, safe="")
        )
    repo_slug = (repo or "").strip()
    if repo_slug:
        quoted_path = "/".join(
            urllib.parse.quote(segment, safe="") for segment in note_rel_path.split("/")
        )
        return f"https://github.com/{repo_slug}/blob/main/{quoted_path}"
    return None


def parse_priority(raw_priority: str | None) -> int:
    """Parse numeric or named ntfy priority, defaulting to 4 (high)."""
    if not raw_priority or not raw_priority.strip():
        return DEFAULT_PRIORITY
    key = raw_priority.strip().lower()
    if key not in PRIORITY_ALIASES:
        raise ValueError(
            f"Invalid NTFY_PRIORITY value {raw_priority!r}; expected 1-5 or min/low/default/high/urgent."
        )
    return PRIORITY_ALIASES[key]


def build_ntfy_payload(
    topic: str,
    title: str,
    message: str,
    priority: int,
    click_url: str | None,
) -> dict:
    """Construct the JSON payload for ntfy root-URL publishing."""
    payload: dict = {
        "topic": topic,
        "title": title,
        "message": message,
        "priority": priority,
    }
    if click_url:
        payload["click"] = click_url
    return payload


def publish_ntfy(
    server: str,
    topic: str,
    title: str,
    message: str,
    priority: int,
    token: str | None,
    click_url: str | None,
) -> dict:
    """Publish a UTF-8 JSON notification to ntfy without logging sensitive secrets."""
    if not TOPIC_RE.match(topic):
        raise ValueError(
            "Invalid NTFY_TOPIC format (expected 1-64 chars matching [-_A-Za-z0-9])."
        )

    endpoint = server.strip().rstrip("/") or DEFAULT_NTFY_SERVER
    payload = build_ntfy_payload(topic, title, message, priority, click_url)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": "obsidian-morning-briefing-ntfy/1.0",
    }
    clean_token = (token or "").strip()
    if clean_token:
        headers["Authorization"] = f"Bearer {clean_token}"

    req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw_resp = resp.read().decode("utf-8", errors="replace")
            try:
                return json.loads(raw_resp) if raw_resp.strip() else {"status": resp.status}
            except json.JSONDecodeError:
                return {"status": resp.status, "raw": raw_resp}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"ntfy server returned HTTP {exc.code}: {err_body or exc.reason}"
        ) from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to reach ntfy server ({endpoint}): {exc.reason}") from None


def _resolve_latest_daily(repo_root: Path) -> Path:
    """Return the newest Daily/YYYY-MM-DD.md file containing a Morning Briefing."""
    daily_dir = repo_root / "Daily"
    candidates = sorted(
        (
            p
            for p in daily_dir.glob("*.md")
            if re.match(r"^\d{4}-\d{2}-\d{2}\.md$", p.name)
        ),
        key=lambda p: p.name,
        reverse=True,
    )
    for path in candidates:
        text = path.read_text(encoding="utf-8")
        if MORNING_BRIEFING_HEADING_RE.search(text):
            return path
    if candidates:
        return candidates[0]
    raise FileNotFoundError(f"No Daily/YYYY-MM-DD.md notes found in {daily_dir}")


def _extract_note_date(path: Path) -> str:
    match = re.match(r"^(\d{4}-\d{2}-\d{2})\.md$", path.name)
    return match.group(1) if match else path.stem


def _relative_posix_path(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return f"Daily/{path.name}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Format Obsidian Daily Morning Briefing and send to ntfy for Pixel Pager."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--daily-file", type=Path, help="Path to a Daily/YYYY-MM-DD.md file.")
    mode.add_argument("--date", help="Specific daily note date (YYYY-MM-DD).")
    mode.add_argument(
        "--latest",
        action="store_true",
        help="Use the latest Daily/YYYY-MM-DD.md containing a Morning Briefing.",
    )
    mode.add_argument(
        "--from-git-diff",
        nargs=2,
        metavar=("BEFORE", "AFTER"),
        help="Detect newly added Morning Briefing sections between two git commits.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print redacted JSON payload preview without sending to ntfy.",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_CHARS,
        help=f"Maximum message character count (default: {DEFAULT_MAX_CHARS}).",
    )

    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent

    if args.from_git_diff:
        before_sha, after_sha = args.from_git_diff
        target_files = find_new_briefings_in_diff(before_sha, after_sha, repo_root)
        if not target_files:
            print("No new Morning Briefing detected in diff; nothing to send.")
            return 0
    elif args.daily_file:
        target_path = (
            args.daily_file
            if args.daily_file.is_absolute()
            else (repo_root / args.daily_file)
        )
        if not target_path.exists():
            print(f"Error: daily note not found: {target_path}", file=sys.stderr)
            return 1
        target_files = [target_path]
    elif args.date:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
            print(
                f"Error: invalid date {args.date!r}; expected YYYY-MM-DD.",
                file=sys.stderr,
            )
            return 1
        target_path = repo_root / "Daily" / f"{args.date}.md"
        if not target_path.exists():
            print(f"Error: daily note not found: {target_path}", file=sys.stderr)
            return 1
        target_files = [target_path]
    else:
        target_files = [_resolve_latest_daily(repo_root)]

    server = os.environ.get("NTFY_SERVER", "").strip() or DEFAULT_NTFY_SERVER
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    token = os.environ.get("NTFY_TOKEN", "").strip() or None
    priority = parse_priority(os.environ.get("NTFY_PRIORITY"))
    repo_slug = os.environ.get("GITHUB_REPOSITORY", "").strip() or None
    obsidian_vault = os.environ.get("OBSIDIAN_VAULT_NAME", "").strip() or None

    if not args.dry_run and not topic:
        print("Error: NTFY_TOPIC environment variable is required.", file=sys.stderr)
        return 1

    for path in target_files:
        content = path.read_text(encoding="utf-8")
        if not MORNING_BRIEFING_HEADING_RE.search(content):
            print(
                f"Skipping {path.name}: no '## Morning Briefing' heading found."
            )
            continue

        note_date = _extract_note_date(path)
        parsed = parse_daily_note(content, note_date)
        title, message = format_pager_message(parsed, max_chars=args.max_chars)
        rel_path = _relative_posix_path(path, repo_root)
        click_url = build_click_url(rel_path, repo_slug, obsidian_vault)

        if args.dry_run:
            redacted_topic = "<redacted>" if topic else "<not-set>"
            preview = build_ntfy_payload(
                topic=redacted_topic,
                title=title,
                message=message,
                priority=priority,
                click_url=click_url,
            )
            print(json.dumps(preview, indent=2, ensure_ascii=False))
            continue

        resp = publish_ntfy(
            server=server,
            topic=topic,
            title=title,
            message=message,
            priority=priority,
            token=token,
            click_url=click_url,
        )
        msg_id = resp.get("id", "unknown")
        print(f"Sent Morning Briefing for {note_date} (id={msg_id})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
