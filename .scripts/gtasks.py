#!/usr/bin/env python3
"""Zero-dependency Google Tasks CLI with OAuth 2.0 PKCE and auto-refresh."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import html
import http.server
import json
import os
import pathlib
import re
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from typing import Any
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
SCOPE = "https://www.googleapis.com/auth/tasks"
API_BASE = "https://tasks.googleapis.com/tasks/v1"
DEFAULT_CREDENTIALS = pathlib.Path.home() / ".config" / "obsidian-brain" / "gtasks_credentials.json"
DEFAULT_TOKEN = pathlib.Path.home() / ".config" / "obsidian-brain" / "gtasks_token.json"
AUTH_TIMEOUT_SECONDS = 300
HTTP_TIMEOUT_SECONDS = 20
RFC3339_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class GTasksError(RuntimeError):
    """User-facing error without leaking secrets."""


def credentials_path() -> pathlib.Path:
    raw = os.environ.get("GTASKS_CREDENTIALS", "").strip()
    return pathlib.Path(raw).expanduser() if raw else DEFAULT_CREDENTIALS


def token_path() -> pathlib.Path:
    raw = os.environ.get("GTASKS_TOKEN", "").strip()
    return pathlib.Path(raw).expanduser() if raw else DEFAULT_TOKEN


def atomic_write_json_0600(path: pathlib.Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    payload = json.dumps(data, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".gtasks-", suffix=".tmp", dir=str(path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def load_client_config(path: pathlib.Path) -> dict[str, str]:
    if not path.exists():
        raise GTasksError(
            f"OAuth credentials file not found at {path}. "
            "Place your Desktop app OAuth JSON there or set GTASKS_CREDENTIALS."
        )
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GTasksError(f"Could not read OAuth credentials JSON at {path}: {exc}") from exc

    cfg = raw.get("installed") or raw.get("web")
    if not isinstance(cfg, dict):
        raise GTasksError(f"OAuth credentials JSON at {path} must contain 'installed' or 'web'.")

    required = ("client_id", "client_secret", "auth_uri", "token_uri")
    missing = [k for k in required if not isinstance(cfg.get(k), str) or not cfg[k].strip()]
    if missing:
        raise GTasksError(f"OAuth credentials JSON missing required fields: {', '.join(missing)}")
    return {k: cfg[k].strip() for k in required}


def load_token(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        raise GTasksError(
            f"OAuth token file not found at {path}. Run 'python3 .scripts/gtasks.py auth' first."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise GTasksError(f"Could not read token file at {path}: {exc}") from exc
    if not isinstance(data, dict) or not data.get("access_token"):
        raise GTasksError(
            f"Invalid token file at {path}. Re-run 'python3 .scripts/gtasks.py auth'."
        )
    return data


def _extract_error_message(body_bytes: bytes) -> str:
    text = body_bytes.decode("utf-8", errors="replace").strip()
    if not text:
        return "Empty error response"
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return text[:300]
    err = data.get("error")
    if isinstance(err, dict):
        msg = err.get("message") or err.get("status")
        if isinstance(msg, str) and msg.strip():
            return msg.strip()
    if isinstance(err, str):
        desc = data.get("error_description")
        if isinstance(desc, str) and desc.strip():
            return f"{err}: {desc.strip()}"
        return err
    return text[:300]


def post_form(url: str, fields: dict[str, str]) -> dict[str, Any]:
    body = urllib.parse.urlencode(fields).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = _extract_error_message(exc.read())
        raise GTasksError(f"OAuth token request failed (HTTP {exc.code}): {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GTasksError(f"Network error during OAuth token request: {exc}") from exc


def get_valid_access_token() -> str:
    cred_path = credentials_path()
    tok_path = token_path()
    token = load_token(tok_path)
    expires_at = float(token.get("expires_at") or 0)

    if time.time() < expires_at - 60:
        return str(token["access_token"])

    refresh_tok = token.get("refresh_token")
    if not isinstance(refresh_tok, str) or not refresh_tok.strip():
        raise GTasksError(
            "Access token expired and no refresh_token is stored. "
            "Re-run 'python3 .scripts/gtasks.py auth'."
        )

    client = load_client_config(cred_path)
    refreshed = post_form(
        client["token_uri"],
        {
            "client_id": client["client_id"],
            "client_secret": client["client_secret"],
            "refresh_token": refresh_tok,
            "grant_type": "refresh_token",
        },
    )
    new_access = refreshed.get("access_token")
    if not isinstance(new_access, str) or not new_access.strip():
        raise GTasksError("Token refresh response did not contain an access_token.")

    updated: dict[str, Any] = {
        "access_token": new_access,
        "refresh_token": refreshed.get("refresh_token") or refresh_tok,
        "token_type": refreshed.get("token_type") or token.get("token_type") or "Bearer",
        "scope": refreshed.get("scope") or token.get("scope") or SCOPE,
        "expires_at": int(time.time() + int(refreshed.get("expires_in", 3600))),
    }
    atomic_write_json_0600(tok_path, updated)
    return new_access


def api_request(
    method: str,
    path: str,
    *,
    access_token: str,
    params: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = f"{API_BASE}{path}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    headers = {"Authorization": f"Bearer {access_token}"}
    data: bytes | None = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as resp:
            raw = resp.read()
            if not raw:
                return {}
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = _extract_error_message(exc.read())
        raise GTasksError(f"Google Tasks API error (HTTP {exc.code}): {detail}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GTasksError(f"Network error calling Google Tasks API: {exc}") from exc


def fetch_all_lists(access_token: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token: str | None = None
    while True:
        params: dict[str, str] = {"maxResults": "100"}
        if page_token:
            params["pageToken"] = page_token
        resp = api_request("GET", "/users/@me/lists", access_token=access_token, params=params)
        batch = resp.get("items")
        if isinstance(batch, list):
            items.extend(batch)
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return items


def resolve_list_id(access_token: str, list_spec: str | None) -> str:
    if not list_spec or list_spec.strip() == "@default":
        return "@default"
    target = list_spec.strip()
    lists = fetch_all_lists(access_token)
    for item in lists:
        if item.get("id") == target:
            return str(item["id"])
    target_lower = target.casefold()
    for item in lists:
        title = item.get("title")
        if isinstance(title, str) and title.strip().casefold() == target_lower:
            return str(item["id"])
    return target


def fetch_all_tasks(
    access_token: str,
    list_id: str,
    *,
    include_completed: bool = False,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token: str | None = None
    encoded_list = urllib.parse.quote(list_id, safe="@")
    while True:
        params: dict[str, str] = {
            "maxResults": "100",
            "showCompleted": "true" if include_completed else "false",
            "showHidden": "true" if include_completed else "false",
        }
        if page_token:
            params["pageToken"] = page_token
        resp = api_request("GET", f"/lists/{encoded_list}/tasks", access_token=access_token, params=params)
        batch = resp.get("items")
        if isinstance(batch, list):
            items.extend(batch)
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return items


def normalize_title(text: str) -> str:
    return " ".join(text.split()).casefold()


def normalize_due(raw: str) -> str:
    val = raw.strip()
    if DATE_ONLY_RE.match(val):
        try:
            dt.date.fromisoformat(val)
        except ValueError as exc:
            raise GTasksError(f"Invalid due date '{raw}': {exc}") from exc
        return f"{val}T00:00:00.000Z"
    if RFC3339_RE.match(val):
        return val
    raise GTasksError(
        f"Invalid --due value '{raw}'. Use YYYY-MM-DD (e.g. 2026-12-23) or an RFC 3339 timestamp."
    )


def format_due_short(due: str | None) -> str:
    if not due:
        return ""
    if "T" in due:
        return due.split("T", 1)[0]
    return due


def emit_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def cmd_auth(args: argparse.Namespace) -> int:
    cred_path = credentials_path()
    tok_path = token_path()
    client = load_client_config(cred_path)

    code_verifier = secrets.token_urlsafe(64)
    challenge_digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    code_challenge = base64.urlsafe_b64encode(challenge_digest).rstrip(b"=").decode("ascii")
    expected_state = secrets.token_urlsafe(24)

    result: dict[str, str | None] = {"code": None, "error": None, "error_description": None}
    done = False

    class CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            nonlocal done
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path not in ("/", ""):
                self.send_response(404)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"Not found")
                return

            qs = urllib.parse.parse_qs(parsed.query)
            got_state = (qs.get("state") or [None])[0]
            if got_state != expected_state:
                result["error"] = "state_mismatch"
                result["error_description"] = "OAuth state check failed."
                done = True
                self._send_html(
                    400,
                    "Authorization failed",
                    "OAuth state check failed. Close this tab and re-run auth.",
                )
                return

            err = (qs.get("error") or [None])[0]
            if err:
                result["error"] = err
                result["error_description"] = (qs.get("error_description") or [None])[0]
                done = True
                msg = result["error_description"] or err
                self._send_html(400, "Authorization declined", html.escape(msg))
                return

            code = (qs.get("code") or [None])[0]
            if not code:
                self.send_response(400)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"Missing authorization code.")
                return

            result["code"] = code
            done = True
            self._send_html(
                200,
                "Google Tasks connected",
                "Authorization complete. You can close this browser tab and return to your terminal.",
            )

        def _send_html(self, status: int, title: str, message: str) -> None:
            body = (
                "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                f"<title>{html.escape(title)}</title>"
                "<style>body{font-family:system-ui,sans-serif;max-width:480px;"
                "margin:12vh auto;padding:0 20px;line-height:1.5;color:#222}</style>"
                f"</head><body><h2>{html.escape(title)}</h2><p>{message}</p></body></html>"
            ).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = http.server.HTTPServer(("127.0.0.1", args.port), CallbackHandler)
    actual_port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{actual_port}"

    params = {
        "response_type": "code",
        "client_id": client["client_id"],
        "redirect_uri": redirect_uri,
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": expected_state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    auth_url = f"{client['auth_uri']}?{urllib.parse.urlencode(params)}"

    print("Authorize Google Tasks in your browser:\n" + auth_url, flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(auth_url)
        except Exception:
            pass

    deadline = time.monotonic() + AUTH_TIMEOUT_SECONDS
    try:
        while not done:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise GTasksError(f"Timed out waiting for OAuth callback after {AUTH_TIMEOUT_SECONDS}s.")
            server.timeout = min(remaining, 10.0)
            server.handle_request()
    finally:
        server.server_close()

    if result["error"]:
        detail = result["error_description"] or result["error"]
        raise GTasksError(f"Google OAuth authorization failed: {detail}")

    code = result["code"]
    if not code:
        raise GTasksError("No authorization code received.")

    tok_resp = post_form(
        client["token_uri"],
        {
            "client_id": client["client_id"],
            "client_secret": client["client_secret"],
            "code": code,
            "code_verifier": code_verifier,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        },
    )
    access_tok = tok_resp.get("access_token")
    if not isinstance(access_tok, str) or not access_tok.strip():
        raise GTasksError("OAuth token exchange response did not include an access_token.")

    token_data: dict[str, Any] = {
        "access_token": access_tok,
        "refresh_token": tok_resp.get("refresh_token"),
        "token_type": tok_resp.get("token_type") or "Bearer",
        "scope": tok_resp.get("scope") or SCOPE,
        "expires_at": int(time.time() + int(tok_resp.get("expires_in", 3600))),
    }
    if not token_data["refresh_token"]:
        print(
            "WARNING: No refresh_token returned. If tokens expire, re-run 'auth'.",
            file=sys.stderr,
        )
    atomic_write_json_0600(tok_path, token_data)
    if args.json:
        emit_json({"ok": True, "token_path": str(tok_path), "has_refresh_token": bool(token_data["refresh_token"])})
    else:
        print(f"OK: Saved Google Tasks OAuth token to {tok_path} (mode 0600).")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    cred_path = credentials_path()
    tok_path = token_path()
    creds_ok = cred_path.exists()
    tok_ok = tok_path.exists()
    if not creds_ok or not tok_ok:
        payload = {
            "ok": False,
            "credentials_exists": creds_ok,
            "credentials_path": str(cred_path),
            "token_exists": tok_ok,
            "token_path": str(tok_path),
        }
        if args.json:
            emit_json(payload)
        else:
            print(f"Not ready: credentials={'ok' if creds_ok else 'missing'}, token={'ok' if tok_ok else 'missing'}")
        return 1

    access_token = get_valid_access_token()
    lists = fetch_all_lists(access_token)
    names = [str(item.get("title") or "") for item in lists]
    if args.json:
        emit_json(
            {
                "ok": True,
                "credentials_path": str(cred_path),
                "token_path": str(tok_path),
                "list_count": len(lists),
                "lists": names,
            }
        )
    else:
        joined = ", ".join(names) if names else "(none)"
        print(f"OK: Connected to Google Tasks ({len(lists)} list(s): {joined})")
    return 0


def cmd_lists(args: argparse.Namespace) -> int:
    access_token = get_valid_access_token()
    lists = fetch_all_lists(access_token)
    if args.json:
        emit_json(lists)
        return 0
    if not lists:
        print("No task lists found.")
        return 0
    for item in lists:
        print(f"- {item.get('title', '(untitled)')}  [{item.get('id', '')}]")
    return 0


def cmd_create_list(args: argparse.Namespace) -> int:
    access_token = get_valid_access_token()
    title = args.title.strip()
    if not title:
        raise GTasksError("List title cannot be empty.")
    existing = fetch_all_lists(access_token)
    norm_target = normalize_title(title)
    for item in existing:
        if normalize_title(str(item.get("title") or "")) == norm_target:
            if args.json:
                emit_json({"created": False, "duplicate": True, "list": item})
            else:
                print(f"Already exists: {item.get('title')}  [{item.get('id', '')}]")
            return 0
    created = api_request(
        "POST",
        "/users/@me/lists",
        access_token=access_token,
        payload={"title": title},
    )
    if args.json:
        emit_json({"created": True, "list": created})
    else:
        print(f"Created list: {created.get('title')}  [{created.get('id', '')}]")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    access_token = get_valid_access_token()
    list_id = resolve_list_id(access_token, args.list)
    tasks = fetch_all_tasks(access_token, list_id, include_completed=args.include_completed)
    if args.json:
        emit_json(tasks)
        return 0
    if not tasks:
        print("No tasks found.")
        return 0
    for t in tasks:
        mark = "x" if t.get("status") == "completed" else " "
        title = t.get("title") or "(untitled)"
        due = format_due_short(t.get("due"))
        due_str = f" (due {due})" if due else ""
        print(f"- [{mark}] {title}{due_str}  [{t.get('id', '')}]")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    title = args.title.strip()
    if not title:
        raise GTasksError("Task title cannot be empty.")

    access_token = get_valid_access_token()
    list_id = resolve_list_id(access_token, args.list)

    if not args.allow_duplicate:
        existing_tasks = fetch_all_tasks(access_token, list_id, include_completed=False)
        target_norm = normalize_title(title)
        for item in existing_tasks:
            existing_title = item.get("title")
            if isinstance(existing_title, str) and normalize_title(existing_title) == target_norm:
                if args.json:
                    emit_json({"skipped": "duplicate", "task": item})
                else:
                    due = format_due_short(item.get("due"))
                    due_str = f" (due {due})" if due else ""
                    print(f"Skipped duplicate: {existing_title}{due_str}  [{item.get('id', '')}]")
                return 0

    body: dict[str, Any] = {"title": title}
    if args.notes is not None:
        body["notes"] = args.notes
    if args.due:
        body["due"] = normalize_due(args.due)

    encoded_list = urllib.parse.quote(list_id, safe="@")
    created = api_request("POST", f"/lists/{encoded_list}/tasks", access_token=access_token, body=body)
    if args.json:
        emit_json(created)
    else:
        due = format_due_short(created.get("due"))
        due_str = f" (due {due})" if due else ""
        print(f"Added: {created.get('title', title)}{due_str}  [{created.get('id', '')}]")
    return 0


def cmd_complete(args: argparse.Namespace) -> int:
    access_token = get_valid_access_token()
    list_id = resolve_list_id(access_token, args.list)
    encoded_list = urllib.parse.quote(list_id, safe="@")
    encoded_task = urllib.parse.quote(args.task_id, safe="")
    updated = api_request(
        "PATCH",
        f"/lists/{encoded_list}/tasks/{encoded_task}",
        access_token=access_token,
        body={"status": "completed"},
    )
    if args.json:
        emit_json(updated)
    else:
        print(f"Completed: {updated.get('title', args.task_id)}  [{updated.get('id', args.task_id)}]")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    body: dict[str, Any] = {}
    if args.title is not None:
        stripped = args.title.strip()
        if not stripped:
            raise GTasksError("--title cannot be empty.")
        body["title"] = stripped
    if args.notes is not None:
        body["notes"] = args.notes
    if args.clear_due:
        body["due"] = None
    elif args.due is not None:
        body["due"] = normalize_due(args.due)
    if args.status is not None:
        body["status"] = args.status

    if not body:
        raise GTasksError("Provide at least one field to update (--title, --notes, --due, --clear-due, --status).")

    access_token = get_valid_access_token()
    list_id = resolve_list_id(access_token, args.list)
    encoded_list = urllib.parse.quote(list_id, safe="@")
    encoded_task = urllib.parse.quote(args.task_id, safe="")
    updated = api_request(
        "PATCH",
        f"/lists/{encoded_list}/tasks/{encoded_task}",
        access_token=access_token,
        body=body,
    )
    if args.json:
        emit_json(updated)
    else:
        due = format_due_short(updated.get("due"))
        due_str = f" (due {due})" if due else ""
        print(f"Updated: {updated.get('title', args.task_id)}{due_str}  [{updated.get('id', args.task_id)}]")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    access_token = get_valid_access_token()
    list_id = resolve_list_id(access_token, args.list)
    encoded_list = urllib.parse.quote(list_id, safe="@")
    encoded_task = urllib.parse.quote(args.task_id, safe="")
    api_request(
        "DELETE",
        f"/lists/{encoded_list}/tasks/{encoded_task}",
        access_token=access_token,
    )
    if args.json:
        emit_json({"ok": True, "deleted": args.task_id})
    else:
        print(f"Deleted: {args.task_id}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Zero-dependency Google Tasks CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_auth = sub.add_parser("auth", help="Run OAuth 2.0 Installed App flow (PKCE)")
    p_auth.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically")
    p_auth.add_argument("--port", type=int, default=0, help="Localhost callback port (default: ephemeral)")
    p_auth.add_argument("--json", action="store_true", help="Output JSON")
    p_auth.set_defaults(func=cmd_auth)

    p_status = sub.add_parser("status", help="Verify credentials, token, and live Google Tasks access")
    p_status.add_argument("--json", action="store_true", help="Output JSON")
    p_status.set_defaults(func=cmd_status)

    p_lists = sub.add_parser("lists", help="List all Google Tasks lists")
    p_lists.add_argument("--json", action="store_true", help="Output JSON")
    p_lists.set_defaults(func=cmd_lists)

    p_create_list = sub.add_parser("create-list", help="Create a Google Tasks list (if missing)")
    p_create_list.add_argument("title", help="Task list title")
    p_create_list.add_argument("--json", action="store_true", help="Output JSON")
    p_create_list.set_defaults(func=cmd_create_list)

    p_list = sub.add_parser("list", help="List tasks in a task list")
    p_list.add_argument("--list", default=None, help="Task list ID or name (default: @default)")
    p_list.add_argument("--include-completed", action="store_true", help="Include completed/hidden tasks")
    p_list.add_argument("--json", action="store_true", help="Output JSON")
    p_list.set_defaults(func=cmd_list)

    p_add = sub.add_parser("add", help="Add a task (with duplicate check by default)")
    p_add.add_argument("title", help="Task title")
    p_add.add_argument("--notes", default=None, help="Task notes/details")
    p_add.add_argument("--due", default=None, help="Due date YYYY-MM-DD or RFC 3339 timestamp")
    p_add.add_argument("--list", default=None, help="Task list ID or name (default: @default)")
    p_add.add_argument("--allow-duplicate", action="store_true", help="Create even if an open task has the same title")
    p_add.add_argument("--json", action="store_true", help="Output JSON")
    p_add.set_defaults(func=cmd_add)

    p_done = sub.add_parser("complete", help="Mark a task completed")
    p_done.add_argument("task_id", help="Task ID")
    p_done.add_argument("--list", default=None, help="Task list ID or name (default: @default)")
    p_done.add_argument("--json", action="store_true", help="Output JSON")
    p_done.set_defaults(func=cmd_complete)

    p_upd = sub.add_parser("update", help="Update fields on a task")
    p_upd.add_argument("task_id", help="Task ID")
    p_upd.add_argument("--title", default=None, help="New title")
    p_upd.add_argument("--notes", default=None, help="New notes")
    due_group = p_upd.add_mutually_exclusive_group()
    due_group.add_argument("--due", default=None, help="New due date YYYY-MM-DD or RFC 3339 timestamp")
    due_group.add_argument("--clear-due", action="store_true", help="Clear due date")
    p_upd.add_argument("--status", choices=("needsAction", "completed"), default=None, help="New task status")
    p_upd.add_argument("--list", default=None, help="Task list ID or name (default: @default)")
    p_upd.add_argument("--json", action="store_true", help="Output JSON")
    p_upd.set_defaults(func=cmd_update)

    p_del = sub.add_parser("delete", help="Delete a task (use only with explicit approval)")
    p_del.add_argument("task_id", help="Task ID")
    p_del.add_argument("--list", default=None, help="Task list ID or name (default: @default)")
    p_del.add_argument("--json", action="store_true", help="Output JSON")
    p_del.set_defaults(func=cmd_delete)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except GTasksError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Aborted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
