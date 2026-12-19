---
type: idea
status: done
updated: 2026-12-19
---

# Watchlist

Automated movie & TV watch log syncing Stremio into an Obsidian Base ([[Notes/Watchlist/Watchlist.base|Watchlist]]).

## Implementation
- **Source of truth:** Stremio Direct (`api.strem.io/api/datastoreGet` `libraryItem`) + manual notes for cinema visits (never overwritten on sync).
- **Base views:** [[Notes/Watchlist/Watchlist.base|Watchlist]] (`Watched`, `Movies`, `Series`, `To Watch`, and `Watch Log` views with poster cards and `1–7` ratings, matching [[Notes/Books/Books.base|Books]]).
- **Synced library:** Initial pull imported **119 titles** (`105` watched, `1` watching, `13` to watch) into `Notes/Watchlist/`. Personal ratings and `## Notes` are preserved across syncs.

## Automation & Security
- **VPS sync:** `.scripts/sync_watchlist.py` + `obsidian-watchlist.timer` on [[VPS Obsidian Brain]] runs daily at `06:50` & `20:25` (`Europe/Copenhagen`, zero AI tokens).
- **Credentials:** `STREMIO_AUTH_KEY` stored in `~/.config/obsidian-brain/env` (`chmod 600`, outside Git).

## Done
- [x] Decide whether Trakt, Stremio, or both should be the source of truth for the watchlist.
- [x] Build [[Notes/Watchlist/Watchlist.base|Watchlist]] and automated Stremio VPS sync.

---
[[NOW]] · [[INDEX]]