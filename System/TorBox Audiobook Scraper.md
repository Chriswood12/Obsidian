---
type: project
status: active
updated: 2026-12-20
---

# TorBox Audiobook Scraper

Automated zero-dependency Python pipeline (`.scripts/torbox_audiobooks.py`) running on [[VPS Obsidian Brain]] that watches your `To Read` queue in [[Books]] and sends the best matching audiobook magnet to TorBox for caching.

## How It Works
- **Queue:** Watches `Notes/Books/` for notes with `status: to-read` lacking `torbox: sent` or `cached`. Supports optional `narrator:` frontmatter override.
- **Best-reviewed edition lookup:** Queries Audible's public catalog API (zero auth) to find the highest-reviewed English unabridged, non-GraphicAudio edition (weighted by rating + review count) and extracts its narrator(s).
- **Sources:** Searches **Knaben API** (`api.knaben.org/v1`, audiobook category `1003000`) and **Torrents-CSV** (DHT index — catches modern sci-fi/fantasy M4B & audiobooks that Knaben misses), with **SolidTorrents** and **AudioBookBay** (with fast-fail circuit breaker when blocked on VPS IPs) as fallbacks. Also tolerates minor title variants (e.g. *The Tower of the Swallow* ↔ *The Tower of Swallows*) and sanitizes punctuation (`&`, `:`, `,`).
- **Critical matching & caching:** Checks TorBox instant-cache (`/torrents/checkcached`) and submits the best magnet via `/torrents/createtorrent`.
  - **Strongly prefers `.m4b` over `.mp3`** (`+45` M4B bonus vs `-20` MP3 penalty — enough for an M4B to beat a cached MP3 when available).
  - **Boosts best-reviewed narrator** (`+35` bonus when torrent matches Audible's top-reviewed narrator).
  - **Hard-rejects GraphicAudio / dramatized / full-cast / radio play** and **TTS / AI-voice / ebook** releases; heavily penalizes abridged and LibriVox when a commercial edition exists.
  - Stamps `torbox`, `torbox_id`, `torbox_airlocked`, `torbox_match`, `torbox_format`, and `torbox_narrator` on the book note.
- **Auto-Airlock & Tagging:** Calls `PUT /v1/api/torrents/edittorrent` to set `airlocked: true` and tag `Audiobooks` immediately for cached torrents (or automatically on the next 15-min `sync` once an uncached torrent finishes), so audiobooks never expire after 30 days and stay grouped cleanly in TorBox WebDAV.
- **Schedule:** `obsidian-audiobooks.timer` runs every **15 minutes** on [[VPS Obsidian Brain]] (zero AI tokens; zero API calls when no pending `to-read` books exist; optional `ntfy` alert).
- **Security:** `TORBOX_API_KEY` is stored in `~/.config/obsidian-brain/env` (`chmod 600`, outside Git). Plaintext key removed from this note.

## Usage
- Add a note in `Notes/Books/` using `Templates/Book.md` with `status: to-read` and `author` (optional `narrator:`), or ask `@agent add <Title> by <Author> to my to-read list`.
- One-off manual search: `.scripts/torbox_audiobooks.py search "<title>" --author "<author>" [--narrator "<name>"] [--send]`.
- Backfill Airlock on existing audiobooks: `.scripts/torbox_audiobooks.py airlock --all-audiobooks [--dry-run]`.

## Current Status (2026-12-19)
- Live and verified against TorBox account. Matching rules tightened so *The Prince* and *The Republic* don't false-match unrelated titles.
- **Current `To Read` queue:**
  - [[The Prince]] — `sent` (`The Prince by Niccolo Machiavelli BBC audio and more`)
  - [[The Republic]] — `sent` (`Plato - The Republic`)
  - [[Anger, Mercy, Revenge]] — `not-found`
  - [[Hardship & Happiness]] — `not-found`
- **Optional TorBox cleanup:** Delete the two earlier mismatched torrents (*03 - Republic of Thieves* and *Harry Potter and the Half-Blood Prince*) from TorBox.

## Future Ideas
- Optional private tracker fallback (e.g., MyAnonamouse / MAM) if public sources miss niche titles.

---
[[INDEX]] · [[Audiobook Cloud & Streaming]] · [[Books]] · [[Watchlist]] · [[VPS Obsidian Brain]]
