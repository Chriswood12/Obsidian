---
type: project
status: active
updated: 2026-12-20
---

# Audiobook Cloud & Streaming

How to use your **1 TB Google Drive** + **1 TB TorBox Airlock** to offload audiobooks from your Pixel without losing a great listening experience.

## The Key Constraint
- **Smart AudioBook Player** is **local-only** — it cannot natively stream from Google Drive or WebDAV (it reads local device folders and saves progress in `position.sabp.dat` inside each book folder).

## Best Workflows

### Option 1: Keep Smart AudioBook Player (Archive in Drive, 1–2 Books on Pixel)
Best if you love Smart AudioBook Player and want zero app switching.
1. **TorBox → Google Drive archive:** In TorBox Settings, link Google Drive and point it at a dedicated `Audiobooks/` Folder ID. Export finished audiobooks from TorBox straight to Drive (1 click, server-to-server — doesn't touch your phone).
2. **TorBox Airlock as staging:** Let [[TorBox Audiobook Scraper]] cache upcoming `To Read` books in TorBox Airlock, export keepers to Google Drive, and clear Airlock whenever needed.
3. **Pixel holds only active books:** Keep only your current 1–2 books locally in Smart AudioBook Player. When finished, delete the local folder from your Pixel (archive stays in Drive) and download the next book from Drive — or auto-sync a small `Audiobooks/Active` Drive folder with **FolderSync** or **Autosync for Google Drive**.

### Option 2: Direct Cloud Streaming (Zero Phone Storage)
Best if you want your whole 1 TB library browsable and streamable on Pixel.
- **TorBox WebDAV** (`https://webdav.torbox.app`, read-only, refreshes ~every 15 min): Tag audiobook torrents `Audiobooks` in TorBox so WebDAV groups them cleanly.
- **Google Drive** (1 TB permanent library): Connect via read-only OAuth.
- **Android players with native Drive + WebDAV streaming:**
  - **Symfonium** (paid, very polished, connects directly to Google Drive & WebDAV, supports offline caching + playback speed/chapters)
  - **Smarter Audio Player** or **CloudBeats** (native Google Drive + WebDAV streaming with bookmark/position tracking)

### Option 3: Self-Hosted Audiobookshelf (Future Upgrade)
- Mount Google Drive with `rclone` behind **Audiobookshelf** for a Spotify-like audiobook server + Android app with synced progress.
- **Bindery** (`github.com/vavallee/bindery`, modern Go Readarr alternative) pairs cleanly with Audiobookshelf for automated author/series monitoring, M4B/narrator/edition filtering, and embedded metadata verification — though it has no built-in player, no Audible review lookup, and needs Prowlarr + a qBit bridge (e.g. Decypharr/rdt-client) to use TorBox.
- Note: [[VPS Obsidian Brain]] is a 1 GB `e2-micro` (tight for Docker + Audiobookshelf + Bindery + Prowlarr), so this full stack fits better on a home Raspberry Pi or an upgraded VPS.

## Upgraded Scraper Rules (Live)
- `.scripts/torbox_audiobooks.py` now checks Audible's public catalog for the **best-reviewed English unabridged narrator**, strongly prefers **`.m4b` over `.mp3`**, and **hard-rejects GraphicAudio / dramatized / full-cast / TTS** releases — see [[TorBox Audiobook Scraper]].

@agent idea build audiobook listener phsycial · *Working…*

---
[[INDEX]] · [[TorBox Audiobook Scraper]] · [[Books]] · [[VPS Obsidian Brain]]
