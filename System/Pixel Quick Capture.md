---
type: note
status: active
updated: 2026-12-20
---

# Pixel Quick Capture

Goal: One-stop, power-button-fast note capture into Obsidian `Inbox/` on Pixel (as effortless as long-pressing the power button for Gemini).

## Active Setup (Done)

- [x] **Home-screen shortcut:** Obsidian **New note** (`obsidian://new?vault=Obsidian`) opens a new note in `Inbox/`.
- [x] **Pixel Quick Tap (Option 3):** Double-tap back of phone (*Settings → System → Gestures → Quick Tap*) opens `obsidian://new?vault=Obsidian` for silent capture.
- [x] **Gemini → Google Tasks → VPS `Inbox/` (Option 1 — Live):**
  - Google Tasks list **`Obsidian Inbox`** created.
  - Long-press power button → *"Add to Obsidian Inbox: [thought]"*.
  - [[VPS Obsidian Brain]] polls every 2 min (`obsidian-gtasks-inbox.timer` → `.scripts/gtasks_inbox_sync.py`, zero AI tokens), writes `Inbox/YYYY-MM-DD HHMM - <title>.md`, and checks the task off automatically.

## Other Options (Not Needed Now)

- **Gemini → Gmail self-note → VPS `Inbox/` (Option 2):** Watch `from:me subject:Obsidian is:unread` and archive (Gemini may prompt before sending).
- **Share Gemini answers directly (Option 4 — built-in):** After any Gemini chat, tap **Share → Obsidian** on Android to drop the response into `Inbox/`.


## Option 1 Details
- Implemented via `.scripts/gtasks_inbox_sync.py` (+ `create-list` in `.scripts/gtasks.py`), `gtasks-inbox` in `.scripts/vps/run_job.sh`, and `obsidian-gtasks-inbox.timer` (every 2 min, zero AI tokens). Long-press power → *"Add to Obsidian Inbox: [thought]"*. See [[VPS Obsidian Brain]].

---
[[INDEX]] · [[VPS Obsidian Brain]] · [[Home]]
