# Vault Sync Guide

Simple, conflict-free sync across **Mac**, **Pixel**, **GitHub / Antigravity**, and (later) **Google Gemini Agent**.

> [!important] One Live Sync Engine Rule
> Never run two live sync engines on the same vault folder at the same time (for example, Obsidian Sync + Google Drive Desktop + Git auto-sync). Pick one active sync engine for editing, and keep any secondary backup strictly one-way or manual.

---

## Phase 1: Pull This Clean Rebuild on Mac (Now)

Right now your vault lives safely in GitHub (`Chriswood12/Obsidian`) with full commit history and zero flaky Git plugins inside Obsidian.

1. Close Obsidian on Mac and Pixel.
2. On Mac, pull the latest rebuild in Terminal:
   ```bash
   git pull
   ```
3. Reopen the vault in Obsidian on Mac. It will open directly on [[Home]] using only Core Obsidian + `homepage`.

---

## Phase 2: Recommended Daily Sync — Obsidian Sync (Mac ↔ Pixel)

The old `fit` and `obsidian-git` community plugins have been removed because mobile Git polling is slow and skips `.obsidian/` settings. The built-in core **Sync** plugin is already enabled.

**Why Obsidian Sync:**
- Instant delta sync between Mac and Pixel (typically under 1 second) with automatic conflict merging
- End-to-end encrypted + 1-year version history
- Syncs `.obsidian/` settings, Bookmarks, and `simple-assistant.css` to Pixel automatically
- Cost: ~\$4/month (or ~\$2.40/month with Obsidian's 40% student discount)
- Optional automation later: `obsidian-headless` (`npm install -g obsidian-headless` / `ob sync`) lets a headless machine or workflow sync your vault without keeping the desktop app open

**Switchover steps:**
1. Make sure no cloud folder (iCloud, Google Drive, OneDrive) is syncing your live vault folder, and do not re-enable `fit` or `obsidian-git`.
2. On **Mac**: open **Settings → Sync**, sign in, and create/connect a remote vault. Enable syncing **Appearance**, **CSS snippets**, **Core plugins**, and **Bookmarks** so Pixel matches automatically.
3. On **Pixel**: open Obsidian → **Connect to remote vault** → select the vault. Keep **Home** pinned and open **Bookmarks** for 1-tap access.

---

## Phase 3: When Gemini Agent Launches in Denmark

Google's new consumer **Gemini Agent** (launched Dec 14, 2026 in US/CA/AU/KR) reads Google Drive `.md` files natively (Google Drive & Docs added native Markdown support in Oct 2026).

Once it rolls out to Denmark:
1. Keep **Obsidian Sync** as your sole live Mac ↔ Pixel sync engine.
2. Set up a **one-way read-only mirror** of **only your Markdown folders** (`Home.md`, `Assistant.md`, `Inbox/`, `Daily/`, `Projects/`, `Notes/`) into a Google Drive folder (for example with `rclone sync` on Mac or a scheduled export) — **explicitly excluding `.obsidian/` and `.git/`**.
3. That gives Gemini Agent live read access to your plain Markdown second brain alongside Gmail, Calendar, and `Health data/` with zero risk of Drive sync conflicts or duplicate notes.

---
Back to [[Home]] · [[Assistant]]
