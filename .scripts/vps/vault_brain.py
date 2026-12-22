#!/usr/bin/env python3
"""Always-on Obsidian Brain daemon: watches for Triage and @agent triggers."""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import importlib.util
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
DEFAULT_VAULT = pathlib.Path(__file__).resolve().parent.parent.parent
DEFAULT_LOCK = pathlib.Path.home() / ".local" / "state" / "obsidian-brain" / "brain.lock"
STATUS_SUFFIX_RE = re.compile(r"\s*·\s*\*[^*\n]+\*\s*$")
TRIAGE_LINE_RE = re.compile(r"^(\s*)[-*]\s*\[[xX]\]\s+Triage to Agent(?:\s*·\s*\*[^*\n]+\*)?")
TRIAGE_ANY_LINE_RE = re.compile(r"^(\s*)[-*]\s*\[[ xX]\]\s+Triage to Agent\b.*$")
INOTIFY_EXCLUDE = r"(^|/)(\.git|\.obsidian|\.scripts|\.agents|\.trash)(/|$)"

TRIAGE_PROMPT = (
    "Run the triage skill in .agents/skills/triage/SKILL.md on this vault. "
    "Process all Inbox/ files and Home.md Scratchpad bullets (if text was accidentally "
    "dictated onto the same line after 'Triage to Agent' or its status tag, triage that "
    "text too), update INDEX.md and Home.md, keep Home.md under 25 lines, leave a blank "
    "line between the empty '-' bullet and '- [ ] Triage to Agent' unchecked at the "
    "bottom of Scratchpad (the daemon stamps the completion timestamp afterward), and "
    "run python3 .scripts/vault_ops.py check. You may create solo Google Calendar events "
    "(no external guests, checking for duplicates first) and save Gmail drafts when "
    "requested by captures, per SKILL.md. Never send emails, trash messages, invite "
    "external guests, or modify/delete existing shared calendar events."
)


def log(msg: str) -> None:
    ts = dt.datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def now_hhmm() -> str:
    return dt.datetime.now(TZ).strftime("%H:%M")


def load_vault_ops(vault_dir: pathlib.Path):
    candidates = [
        pathlib.Path(__file__).resolve().parent.parent / "vault_ops.py",
        vault_dir / ".scripts" / "vault_ops.py",
    ]
    for path in candidates:
        if path.exists():
            spec = importlib.util.spec_from_file_location("vault_ops", path)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    raise FileNotFoundError("Could not locate .scripts/vault_ops.py")


def atomic_write_text(path: pathlib.Path, content: str) -> None:
    mode = None
    try:
        mode = path.stat().st_mode
    except OSError:
        pass
    fd, tmp_name = tempfile.mkstemp(prefix=".obsidian-brain-", suffix=".tmp", dir=str(path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        if mode is not None:
            os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def split_preserve_eol(text: str) -> tuple[list[str], bool]:
    has_trailing_nl = text.endswith("\n")
    lines = text.splitlines()
    return lines, has_trailing_nl


def join_preserve_eol(lines: list[str], has_trailing_nl: bool) -> str:
    body = "\n".join(lines)
    return body + "\n" if has_trailing_nl else body


def notify_ntfy(title: str, message: str, priority: str = "default", tags: str = "") -> None:
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        return
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").strip().rstrip("/")
    token = os.environ.get("NTFY_TOKEN", "").strip()
    url = f"{server}/{topic}"
    headers = {
        "Title": title,
        "Priority": priority,
        "Content-Type": "text/plain; charset=utf-8",
    }
    if tags:
        headers["Tags"] = tags
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=message.encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5):
            pass
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log(f"ntfy notification skipped: {exc}")


def timeout_to_seconds(timeout_str: str) -> int:
    m = re.match(r"^(\d+)([smh])$", timeout_str.strip())
    if not m:
        return 660
    val = int(m.group(1))
    unit = m.group(2)
    mult = {"s": 1, "m": 60, "h": 3600}[unit]
    return val * mult + 60


def claim_triage(now_file: pathlib.Path) -> str | None:
    text = now_file.read_text(encoding="utf-8")
    lines, has_nl = split_preserve_eol(text)
    for i, line in enumerate(lines):
        if TRIAGE_LINE_RE.match(line):
            new_line = TRIAGE_LINE_RE.sub(r"\1- [x] Triage to Agent · *Triaging…*", line, count=1)
            lines[i] = new_line
            atomic_write_text(now_file, join_preserve_eol(lines, has_nl))
            return new_line
    return None


def finalize_triage(now_file: pathlib.Path, ok: bool) -> None:
    if not now_file.exists():
        return
    stamp = now_hhmm()
    text = now_file.read_text(encoding="utf-8")
    lines, has_nl = split_preserve_eol(text)
    updated = False
    for i, line in enumerate(lines):
        m = TRIAGE_ANY_LINE_RE.match(line) if ok else TRIAGE_LINE_RE.match(line)
        if m:
            indent = m.group(1)
            lines[i] = (
                f"{indent}- [ ] Triage to Agent · *last: {stamp} ✓*"
                if ok
                else f"{indent}- [ ] Triage to Agent · *failed {stamp}*"
            )
            updated = True
            break
    if updated:
        atomic_write_text(now_file, join_preserve_eol(lines, has_nl))


def strip_status(line: str) -> str:
    return STATUS_SUFFIX_RE.sub("", line).rstrip()


CHECKBOX_PREFIX_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]")
OPTIONAL_PREFIX_RE = re.compile(r"^\s*(?:[-*]\s*(?:\[[ xX]\]\s*)?)?")


def find_line_index(lines: list[str], preferred_idx: int, target_line: str) -> int | None:
    if 0 <= preferred_idx < len(lines) and lines[preferred_idx] == target_line:
        return preferred_idx
    for i, line in enumerate(lines):
        if line == target_line:
            return i
    core = strip_status(target_line)
    core_body = OPTIONAL_PREFIX_RE.sub("", core)
    for i, line in enumerate(lines):
        if "· *Working…*" in line:
            cand_body = OPTIONAL_PREFIX_RE.sub("", strip_status(line))
            if cand_body == core_body:
                return i
    return None


def claim_command(note_path: pathlib.Path, line_no: int, original_line: str) -> str | None:
    text = note_path.read_text(encoding="utf-8")
    lines, has_nl = split_preserve_eol(text)
    idx = find_line_index(lines, line_no - 1, original_line)
    if idx is None:
        return None
    claimed = f"{strip_status(lines[idx])} · *Working…*"
    lines[idx] = claimed
    atomic_write_text(note_path, join_preserve_eol(lines, has_nl))
    return claimed


def finalize_command(note_path: pathlib.Path, line_no: int, claimed_line: str, ok: bool) -> None:
    if not note_path.exists():
        return
    stamp = now_hhmm()
    text = note_path.read_text(encoding="utf-8")
    lines, has_nl = split_preserve_eol(text)
    idx = find_line_index(lines, line_no - 1, claimed_line)
    if idx is None:
        log(f"WARNING: Could not find claimed trigger line in {note_path} to mark final status.")
        return
    base = strip_status(lines[idx])
    is_checkbox = bool(CHECKBOX_PREFIX_RE.match(base))
    if ok:
        if is_checkbox:
            base = re.sub(r"^(\s*)[-*]\s*\[[ xX]\]", r"\1- [x]", base, count=1)
        lines[idx] = f"{base} · *done {stamp} ✓*"
    else:
        if is_checkbox:
            base = re.sub(r"^(\s*)[-*]\s*\[[ xX]\]", r"\1- [ ]", base, count=1)
        lines[idx] = f"{base} · *failed {stamp}*"
    atomic_write_text(note_path, join_preserve_eol(lines, has_nl))


def build_command_prompt(rel_path: str, claimed_line: str, prompt_text: str) -> str:
    return (
        "Run the agent-command skill in .agents/skills/agent-command/SKILL.md on this vault.\n"
        f"Target note: {rel_path}\n"
        f"Trigger line (DO NOT edit, uncheck, or remove this exact line): {claimed_line}\n"
        f"Command prompt: {prompt_text}\n\n"
        "Follow all vault rules (pure Markdown, single source of truth for open tasks, "
        "Europe/Copenhagen timezone, safe Gmail/Calendar rules). Write your concise response "
        "directly underneath the trigger line (or create a flat linked note at the vault root with categories: and summarize "
        "with a wikilink underneath for substantial research/summaries). Leave the trigger line "
        "itself untouched; vault_brain.py will update its completion status afterward. Run "
        "python3 .scripts/vault_ops.py check before finishing."
    )


def run_agy(vault_dir: pathlib.Path, prompt: str, effort: str, timeout_str: str, vault_ops=None) -> int:
    agy_bin = shutil.which("agy")
    if not agy_bin:
        log("ERROR: 'agy' binary not found on PATH.")
        return 127
    model, reason = (
        vault_ops.select_model(effort=effort)
        if vault_ops is not None and hasattr(vault_ops, "select_model")
        else (None, "default Gemini")
    )
    log(f"Model selection: {reason}")
    cmd = [agy_bin, "-p", prompt]
    if model:
        cmd.extend(["--model", model])
    else:
        cmd.extend(["--effort", effort])
    cmd.extend([
        "--no-server",
        "--dangerously-skip-permissions",
        "--print-timeout",
        timeout_str,
    ])
    hard_timeout = timeout_to_seconds(timeout_str)
    env = os.environ.copy()
    # Force agy to use its file-based token store on headless systemd (no desktop keyring).
    env.setdefault("SSH_CONNECTION", "127.0.0.1 0 127.0.0.1 22")
    env.pop("DBUS_SESSION_BUS_ADDRESS", None)
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(vault_dir),
            env=env,
            stdin=subprocess.DEVNULL,
            timeout=hard_timeout,
            check=False,
        )
        return proc.returncode
    except subprocess.TimeoutExpired:
        log(f"ERROR: agy timed out after {hard_timeout}s.")
        return 124
    except Exception as exc:
        log(f"ERROR: Failed to run agy: {exc}")
        return 1


def is_trigger_settled(vault_dir: pathlib.Path, trigger: dict[str, object], plain_debounce: float) -> tuple[bool, float]:
    if str(trigger.get("trigger_style", "checkbox")) != "plain" or plain_debounce <= 0:
        return True, 0.0
    target = vault_dir / str(trigger["path"])
    try:
        age = time.time() - target.stat().st_mtime
    except OSError:
        return False, plain_debounce
    remaining = plain_debounce - age
    return (remaining <= 0), max(0.0, remaining)


def select_ready_trigger(
    vault_dir: pathlib.Path,
    triggers: list[dict[str, object]],
    plain_debounce: float,
    wait_if_once: bool = False,
) -> dict[str, object] | None:
    if not triggers:
        return None
    for t in triggers:
        settled, _remaining = is_trigger_settled(vault_dir, t, plain_debounce)
        if settled:
            return t
    if wait_if_once:
        t = triggers[0]
        _settled, remaining = is_trigger_settled(vault_dir, t, plain_debounce)
        if remaining > 0:
            threading.Event().wait(remaining)
        return t
    return None


def process_one_trigger(
    vault_dir: pathlib.Path,
    vault_ops,
    dry_run: bool,
    plain_debounce: float = 8.0,
    wait_if_once: bool = False,
) -> bool:
    """Process a single active trigger. Returns True if one was found/handled."""
    triggers = vault_ops.scan_triggers(vault_dir)
    t = select_ready_trigger(vault_dir, triggers, plain_debounce, wait_if_once=wait_if_once)
    if t is None:
        return False

    kind = str(t["kind"])
    style = str(t.get("trigger_style", "checkbox"))
    rel_path = str(t["path"])
    line_no = int(t["line_no"])
    line = str(t["line"])
    prompt_text = str(t["prompt"])
    effort = str(t["effort"])
    timeout_str = str(t["timeout"])
    target = vault_dir / rel_path

    if dry_run:
        log(f"[DRY-RUN] Would run {kind}/{style} (effort={effort}, timeout={timeout_str}) on {rel_path}:{line_no} -> {prompt_text or '(triage)'}")
        return True

    if kind == "triage":
        claimed = claim_triage(target)
        if not claimed:
            return False
        log(f"Starting triage ({rel_path}:{line_no})...")
        rc = run_agy(vault_dir, TRIAGE_PROMPT, effort, timeout_str, vault_ops=vault_ops)
        ok = rc == 0
        finalize_triage(target, ok)
        if ok:
            log("Triage completed successfully.")
            notify_ntfy("Obsidian Triage", "Inbox & Scratchpad triaged.", tags="white_check_mark")
        else:
            log(f"Triage failed (exit {rc}).")
            notify_ntfy("Obsidian Triage Failed", f"Exit code {rc}. Check VPS logs.", priority="high", tags="warning")
        return True

    if kind == "command":
        if not prompt_text:
            log(f"Skipping empty @agent command at {rel_path}:{line_no}")
            claimed = claim_command(target, line_no, line)
            if claimed:
                finalize_command(target, line_no, claimed, False)
            return True
        claimed = claim_command(target, line_no, line)
        if not claimed:
            return False
        log(f"Starting @agent command ({effort}, {timeout_str}) on {rel_path}:{line_no}: {prompt_text}")
        full_prompt = build_command_prompt(rel_path, claimed, prompt_text)
        rc = run_agy(vault_dir, full_prompt, effort, timeout_str, vault_ops=vault_ops)
        ok = rc == 0
        finalize_command(target, line_no, claimed, ok)
        short = prompt_text[:80] + ("…" if len(prompt_text) > 80 else "")
        if ok:
            log(f"@agent command finished on {rel_path}:{line_no}.")
            notify_ntfy(f"Agent Done · {pathlib.Path(rel_path).stem}", short, tags="white_check_mark")
        else:
            log(f"@agent command failed (exit {rc}) on {rel_path}:{line_no}.")
            notify_ntfy(f"Agent Failed · {pathlib.Path(rel_path).stem}", f"Exit {rc}: {short}", priority="high", tags="warning")
        return True

    return False


def acquire_and_drain(
    vault_dir: pathlib.Path,
    vault_ops,
    lock_file: pathlib.Path,
    debounce: float,
    dry_run: bool,
    once: bool,
    plain_debounce: float = 8.0,
) -> int:
    if dry_run:
        triggers = vault_ops.scan_triggers(vault_dir)
        if not triggers:
            log("[DRY-RUN] No active triggers found.")
            return 0
        for t in triggers:
            style = t.get("trigger_style", "checkbox")
            log(
                f"[DRY-RUN] Detected {t['kind']}/{style} (effort={t['effort']}, timeout={t['timeout']}) "
                f"at {t['path']}:{t['line_no']} -> {t['prompt'] or '(triage)'}"
            )
        return 0

    triggers = vault_ops.scan_triggers(vault_dir)
    if not triggers:
        return 0

    ready = select_ready_trigger(vault_dir, triggers, plain_debounce, wait_if_once=once)
    if ready is None:
        return 0

    if debounce > 0 and str(ready.get("trigger_style", "checkbox")) == "checkbox":
        threading.Event().wait(debounce)

    lock_file.parent.mkdir(parents=True, exist_ok=True)
    handled = 0
    with lock_file.open("a+", encoding="utf-8") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            while True:
                if not process_one_trigger(
                    vault_dir,
                    vault_ops,
                    dry_run=False,
                    plain_debounce=plain_debounce,
                    wait_if_once=once,
                ):
                    break
                handled += 1
                if once:
                    break
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
    return handled


def start_inotify_thread(
    vault_dir: pathlib.Path,
    wake_event: threading.Event,
    stop_event: threading.Event,
) -> tuple[subprocess.Popen[str] | None, threading.Thread | None]:
    inotify_bin = shutil.which("inotifywait")
    if not inotify_bin:
        log("inotifywait not found; using polling fallback.")
        return None, None

    cmd = [
        inotify_bin,
        "-m",
        "-r",
        "-e",
        "close_write,moved_to",
        "--exclude",
        INOTIFY_EXCLUDE,
        "--format",
        "%w%f",
        str(vault_dir),
    ]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
    except OSError as exc:
        log(f"Failed to start inotifywait ({exc}); using polling fallback.")
        return None, None

    def reader() -> None:
        assert proc.stdout is not None
        for raw_line in proc.stdout:
            if stop_event.is_set():
                break
            path_str = raw_line.strip()
            if path_str.endswith(".md"):
                wake_event.set()

    thread = threading.Thread(target=reader, name="inotify-reader", daemon=True)
    thread.start()
    log(f"Watching {vault_dir} with inotifywait.")
    return proc, thread


def parse_args() -> argparse.Namespace:
    env_lock = os.environ.get("OBSIDIAN_BRAIN_LOCK", "").strip()
    default_lock = pathlib.Path(env_lock) if env_lock else DEFAULT_LOCK
    p = argparse.ArgumentParser(description="Always-on Obsidian Brain trigger daemon")
    p.add_argument("--vault", type=pathlib.Path, default=DEFAULT_VAULT, help="Vault root directory")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--watch", action="store_true", help="Run continuous watch daemon (default)")
    mode.add_argument("--once", action="store_true", help="Scan once, process pending triggers, exit")
    p.add_argument("--dry-run", action="store_true", help="Log detected triggers without editing or running agy")
    p.add_argument("--poll-interval", type=float, default=3.0, help="Fallback poll interval in seconds")
    p.add_argument("--debounce", type=float, default=2.5, help="Wait seconds after checkbox trigger detection for sync flush")
    p.add_argument("--plain-debounce", type=float, default=8.0, help="Idle seconds before firing plain @agent lines")
    p.add_argument("--lock-file", type=pathlib.Path, default=default_lock, help="Shared flock file path")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    vault_dir = args.vault.resolve()
    if not vault_dir.exists():
        log(f"ERROR: Vault directory does not exist: {vault_dir}")
        return 1

    vault_ops = load_vault_ops(vault_dir)

    if args.once:
        acquire_and_drain(
            vault_dir,
            vault_ops,
            args.lock_file,
            args.debounce,
            args.dry_run,
            once=True,
            plain_debounce=args.plain_debounce,
        )
        return 0

    stop_event = threading.Event()
    wake_event = threading.Event()

    def handle_signal(signum: int, _frame) -> None:
        log(f"Received signal {signum}; shutting down...")
        stop_event.set()
        wake_event.set()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    proc, _thread = start_inotify_thread(vault_dir, wake_event, stop_event)
    log(
        f"Obsidian Brain started (vault={vault_dir}, poll={args.poll_interval}s, "
        f"debounce={args.debounce}s, plain_debounce={args.plain_debounce}s)."
    )

    try:
        # Initial scan on startup
        acquire_and_drain(
            vault_dir,
            vault_ops,
            args.lock_file,
            args.debounce,
            args.dry_run,
            once=False,
            plain_debounce=args.plain_debounce,
        )
        while not stop_event.is_set():
            wake_event.wait(timeout=args.poll_interval)
            wake_event.clear()
            if stop_event.is_set():
                break
            acquire_and_drain(
                vault_dir,
                vault_ops,
                args.lock_file,
                args.debounce,
                args.dry_run,
                once=False,
                plain_debounce=args.plain_debounce,
            )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        log("Obsidian Brain stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
