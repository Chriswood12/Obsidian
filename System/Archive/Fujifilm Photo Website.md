---
type: project
status: archived
archived: 2026-12-20
updated: 2026-12-20
---

# Fujifilm Photo Website

## Goal

Host a personal gallery website for developed Fujifilm photos backed by your 1 TB Google storage (avoiding GitHub's ~2 GB repository limit), with an effortless upload workflow directly from Obsidian.

## Next Actions

- ~~Choose Google storage and gallery architecture (`GitHub Pages` vs `Cloudflare Pages`, and Drive folder name)~~ *(squashed `2026-12-20`)*
- ~~Design a low-friction upload workflow from Obsidian without bloating vault sync~~ *(squashed `2026-12-20`)*

## Architecture

Recommended stack: **Google Drive (1 TB masters) + Static Gallery (`GitHub Pages` or `Cloudflare Pages`) + [[VPS Obsidian Brain]]**.

| Approach | Image Storage | Pros / Catch | Verdict |
| :--- | :--- | :--- | :--- |
| **Hybrid (Drive + WebP)** | Full-res JPEGs in 1 TB Drive; `600px`/`2000px` WebP (~200 KB) in gallery repo | Fast, free, works forever; 1,000 photos ≈ 200 MB | **Best Pick** |
| **Pure Drive Proxy** | 100% in Google Drive (`lh3.googleusercontent.com/d/<ID>`) | Zero binaries in Git; Google can rate-limit or change URLs | Risky long-term |
| **Drive + Cloudflare R2** | Masters in Drive; public WebP on R2 (10 GB free, $0 egress) | Scales to 50,000+ photos; needs Cloudflare account | Best if huge |

## Upload Workflows

Keeping full-res photo binaries in Google Drive (like the `Health data/` Drive folder pattern) keeps the Obsidian vault fast and small:

1. **Drive-first (batches):** Drop developed Fujifilm JPEGs into Drive `Fujifilm Gallery/<Album>/` from Pixel Share or Mac → trigger `@agent publish fujifilm`. The VPS pulls new files via `gdrive`, reads EXIF (camera, lens, aperture, shutter, ISO, Film Simulation), builds WebP thumbnails + `gallery.json`, and deploys in ~20s.
2. **Obsidian-first (singles):** Paste a photo + caption in a staging note and trigger `@agent publish photo`. The VPS uploads the full-res original to Drive, publishes the WebP to the gallery, replaces the embed with the live URL, and deletes the local image from the vault.

## Gallery UI

- 1-page static site (zero backend): dark/light masonry grid, filter pills by album & Fujifilm Film Simulation (e.g., *Classic Chrome*, *Acros*), full-screen lightbox with EXIF bar, and optional full-res download link.
- **To scaffold prototype:** Reply with `@agent build fujifilm prototype` (specifying **GitHub Pages** or **Cloudflare Pages** and Drive folder name if different from `Fujifilm Gallery/`).

---
[[Home]] · [[INDEX]]
