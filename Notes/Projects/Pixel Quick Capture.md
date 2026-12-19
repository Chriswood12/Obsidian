---
type: note
status: active
updated: 2026-12-18
---

# Pixel Quick Capture

Goal: Make Pixel automatically open directly into a **new note inside `Inbox/`** (while keeping [[NOW]] as default startup on Mac).

## Why it needs a Pixel-side shortcut

- `.obsidian/app.json` is synced between Mac and Pixel via Obsidian Sync and has no "auto-create new note on startup" setting (`openBehavior` only opens an existing file, currently `NOW.md`).
- `newFileFolderPath` is already set to `Inbox/`, so any new note created on Pixel automatically lands in `Inbox/`.

## Fastest setup on Pixel (10 seconds, no Sync changes)

1. Long-press the **Obsidian** app icon on your Pixel home screen.
2. Drag the **New note** shortcut onto your home screen (or use URI `obsidian://new?vault=Obsidian`).
3. Use that icon to open Obsidian on Pixel — it launches straight into a fresh note in `Inbox/`.

*(Optional alternative: if you want different in-app settings on Pixel, go to **Settings → Sync** on Pixel and turn off **Main settings** sync or use a separate `.obsidian-mobile` config folder.)*

## Tasks

- [x] Add Obsidian **New note** shortcut to Pixel home screen so taps open a new note in `Inbox/`

this is sorted and can be removed 