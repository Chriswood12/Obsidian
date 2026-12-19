---
type: project
status: active
updated: 2026-12-19
---

# TorBox Audiobook Scraper

Automated zero-dependency Python pipeline (`.scripts/torbox_audiobooks.py`) running on [[VPS Obsidian Brain]] that watches your `To Read` queue in [[Notes/Books/Books.base|Books.base]] and sends the best matching audiobook magnet to TorBox for caching.

## How It Works
- **Queue:** Watches `Notes/Books/` for notes with `status: to-read` lacking `torbox: sent` or `cached`.
- **Sources:** Searches **Knaben API** (`api.knaben.org/v1`, audiobook category `1003000`) with **AudioBookBay** (`audiobookbay.lu`) HTML fallback.
- **Matching & caching:** Checks TorBox instant-cache (`/torrents/checkcached`) and submits the best magnet via `/torrents/createtorrent`. Prefers TorBox-cached, `.m4b` / unabridged, strict title + author match, and highest seeders; skips ebooks, partial splits, commentaries/summaries, and unrelated titles; stamps `torbox: cached` or `sent` (plus `torbox_match`) on the book note.
- **Schedule:** `obsidian-audiobooks.timer` runs every **15 minutes** on [[VPS Obsidian Brain]] (zero AI tokens; zero API calls when no pending `to-read` books exist; optional `ntfy` alert).
- **Security:** `TORBOX_API_KEY` is stored in `~/.config/obsidian-brain/env` (`chmod 600`, outside Git). Plaintext key removed from this note.

## Usage
- Add a note in `Notes/Books/` using `Templates/Book.md` with `status: to-read` and `author`, or ask `@agent add <Title> by <Author> to my to-read list`.
- One-off manual search: `.scripts/torbox_audiobooks.py search "<title>" --send`.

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
[[INDEX]] · [[Notes/Books/Books.base|Books]] · [[Watchlist]] · [[VPS Obsidian Brain]]
