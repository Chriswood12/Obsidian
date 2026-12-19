---
type: idea
status: done
updated: 2026-12-19
---

# Watchlist

Ideas for syncing a personal movie/TV watchlist into the vault.

## Integrations to Explore
- **Trakt integration** — Sync watchlist and watch history via Trakt API (similar to [[Health Metrics Log]] / [[Daily News Briefing Idea]]).
- **Stremio watchlist integration** — Explore pulling Stremio library/watchlist items automatically.

## Next Steps
- [x] Decide whether Trakt, Stremio, or both should be the source of truth for the watchlist.


@agent work on this idea · *done 18:43 ✓*

> [!note] Agent — Architecture & Options (2026-12-19)
>
> ### Source-of-Truth Options
> | Option | How it works | Pros | Catch |
> |---|---|---|---|
> | **A. Stremio Direct** *(recommended for free tier)* | Python script calls `api.strem.io/api/datastoreGet` (`libraryItem`) with your `authKey` | Pulls Stremio watchlist, progress, IMDb IDs & posters; no Trakt limits | Unofficial API; doesn't auto-track cinema visits |
> | **B. Trakt Hub** | Stremio native Trakt Scrobbling + script calls Trakt OAuth Device Flow (`/sync/watchlist`, `/sync/history`) | Clean official API; tracks cinema + any player | Trakt free tier caps **1 third-party OAuth app** (Stremio uses that slot) & caps watchlist size |
> | **C. Hybrid** | Option A for Stremio + manual/cinema picks via `NOW.md` Scratchpad or `@agent` | Free, covers Stremio + cinema | Two input paths (still 1 vault output) |
>
> ### Vault Format Choices
> - **Compact single note** (like [[Health Metrics Log]]): Auto-updated `To Watch` + `Watched` tables in one note — zero file clutter, fastest on Pixel.
> - **Visual shelf** (like [[Notes/Books/Books.base|Books]]): Folder `Notes/Watchlist/` (1 note per title with `status`, `rating`, `poster`) + `Watchlist.base` card view — matches your Books setup.
>
> ### VPS Automation Fit
> - Add `.scripts/sync_watchlist.py` + a daily `systemd` timer on [[VPS Obsidian Brain]] (e.g., `20:25` before Evening Triage).
> - Store `STREMIO_AUTH_KEY` (or Trakt tokens) in VPS `/etc/default/` or `~/.config/` — never in the vault/Git.
> - **Next:** Pick an option & format (e.g., reply `@agent build option A with Books.base shelf` or `@agent build option A single table`).


@agent i think it should function as a base, its just to remember what ive watched: · *done 19:12 ✓*

> [!note] Agent — Watchlist Base Built & Syncing (2026-12-19)
> - **Base live:** [[Notes/Watchlist/Watchlist.base|Watchlist]] (`Watched`, `Movies`, `Series`, `To Watch`, and `Watch Log` views with poster cards and `1–7` ratings, matching [[Notes/Books/Books.base|Books]]).
> - **Initial sync:** Pulled **119 titles** from Stremio (`105` watched, `1` watching, `13` to watch) into `Notes/Watchlist/`. Personal ratings and `## Notes` are preserved on future syncs, and manual notes (e.g., cinema visits) are never overwritten.
> - **Auto-sync active:** Installed `.scripts/sync_watchlist.py` + `obsidian-watchlist.timer` on the VPS (runs at `06:50` & `20:25` `Europe/Copenhagen`, zero AI tokens).
> - **Security:** Moved your Stremio auth key to `~/.config/obsidian-brain/env` (`chmod 600`, outside Git) and removed the plaintext key from this note.
> - **Navigation:** Linked [[Notes/Watchlist/Watchlist.base|Watchlist]] from [[NOW]] and [[INDEX]].