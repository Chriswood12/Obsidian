#!/usr/bin/env python3
"""Poll Google Tasks 'Obsidian Inbox' list and write captures into Inbox/.

Zero-dependency Python 3 script reusing .scripts/gtasks.py OAuth helpers.
For each open task in the target Google Tasks list:
  1. Writes Inbox/YYYY-MM-DD HHMM - <title>.md (Europe/Copenhagen).
  2. Marks the Google Task completed (unless --dry-run).
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import sys
import urllib.parse
from zoneinfo import ZoneInfo

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
DEFAULT_LIST_NAME = os.environ.get("GTASKS_INBOX_LIST", "Obsidian Inbox")
TZ = ZoneInfo("Europe/Copenhagen")

sys.path.insert(0, str(SCRIPT_DIR))
import gtasks  # noqa: E402


def slugify_filename(text: str, max_len: int = 64) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|#\[\]\n\r\t]+', " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(" .-_")
    return cleaned or "Capture"


def unique_inbox_path(inbox_dir: pathlib.Path, stem: str) -> pathlib.Path:
    candidate = inbox_dir / f"{stem}.md"
    idx = 2
    while candidate.exists():
        candidate = inbox_dir / f"{stem} ({idx}).md"
        idx += 1
    return candidate


def render_capture_md(task: dict[str, object], captured_dt: dt.datetime, list_name: str) -> str:
    title = str(task.get("title") or "Untitled capture").strip()
    notes = str(task.get("notes") or "").strip()
    due_raw = str(task.get("due") or "").strip()
    task_id = str(task.get("id") or "").strip()
    date_str = captured_dt.strftime("%Y-%m-%d")
    time_str = captured_dt.strftime("%H:%M")

    fm = [
        "---",
        "type: capture",
        "source: google-tasks",
        f'source_list: "{list_name.replace(chr(34), chr(39))}"',
        f"captured: {date_str}",
        f'captured_time: "{time_str}"',
    ]
    if due_raw:
        due_short = due_raw[:10]
        fm.append(f"due: {due_short}")
    if task_id:
        fm.append(f'gtask_id: "{task_id}"')
    fm.append("---")

    lines = [*fm, "", f"# {title}", ""]
    if notes:
        lines.extend([notes, ""])
    if due_raw:
        lines.extend([f"- **Due:** `{due_raw[:10]}`", ""])
    return "\n".join(lines)


def find_target_list(access_token: str, list_name: str, create_if_missing: bool) -> dict[str, object] | None:
    target_norm = gtasks.normalize_title(list_name)
    for item in gtasks.fetch_all_lists(access_token):
        if gtasks.normalize_title(str(item.get("title") or "")) == target_norm:
            return item
    if not create_if_missing:
        return None
    return gtasks.api_request(
        "POST",
        "/users/@me/lists",
        access_token=access_token,
        payload={"title": list_name},
    )


def sync_inbox(
    vault_root: pathlib.Path,
    list_name: str,
    dry_run: bool = False,
    create_if_missing: bool = False,
) -> int:
    access_token = gtasks.get_valid_access_token()
    target = find_target_list(access_token, list_name, create_if_missing)
    if target is None:
        print(
            f"[gtasks-inbox] List '{list_name}' not found; skipping "
            f"(create it with: python3 .scripts/gtasks.py create-list \"{list_name}\")."
        )
        return 0

    list_id = str(target.get("id") or "")
    tasks = gtasks.fetch_all_tasks(access_token, list_id, include_completed=False)
    if not tasks:
        print(f"[gtasks-inbox] No open captures in '{list_name}'.")
        return 0

    inbox_dir = vault_root / "Inbox"
    if not dry_run:
        inbox_dir.mkdir(parents=True, exist_ok=True)

    now = dt.datetime.now(TZ)
    prefix = now.strftime("%Y-%m-%d %H%M")
    imported = 0

    for task in tasks:
        title = str(task.get("title") or "").strip()
        task_id = str(task.get("id") or "").strip()
        if not title or not task_id:
            continue
        stem = f"{prefix} - {slugify_filename(title)}"
        dest = unique_inbox_path(inbox_dir, stem)
        content = render_capture_md(task, now, list_name)

        if dry_run:
            print(f"[dry-run] Would write {dest.relative_to(vault_root)} and complete task '{title}' ({task_id})")
            imported += 1
            continue

        dest.write_text(content, encoding="utf-8")
        encoded_list = urllib.parse.quote(list_id, safe="@")
        encoded_task = urllib.parse.quote(task_id, safe="")
        gtasks.api_request(
            "PATCH",
            f"/lists/{encoded_list}/tasks/{encoded_task}",
            access_token=access_token,
            payload={"status": "completed"},
        )
        print(f"[gtasks-inbox] Imported '{title}' -> {dest.relative_to(vault_root)}")
        imported += 1

    print(f"[gtasks-inbox] Processed {imported} capture(s) from '{list_name}'.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync Google Tasks inbox list into Obsidian Inbox/")
    parser.add_argument("--vault", default=str(DEFAULT_ROOT), help="Path to Obsidian vault root")
    parser.add_argument("--list", default=DEFAULT_LIST_NAME, help="Google Tasks list name")
    parser.add_argument("--create-list", action="store_true", help="Create the Google Tasks list if missing")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing files or completing tasks")
    args = parser.parse_args(argv)

    try:
        return sync_inbox(
            vault_root=pathlib.Path(args.vault).resolve(),
            list_name=args.list,
            dry_run=args.dry_run,
            create_if_missing=args.create_list,
        )
    except gtasks.GTasksError as exc:
        print(f"[gtasks-inbox] ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
