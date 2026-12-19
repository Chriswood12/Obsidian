---
type: project
status: draft
updated: 2026-12-19
---

# Fujifilm Photo Website

## Goal

Host a personal gallery website for developed Fujifilm photos backed by your 1 TB Google storage (avoiding GitHub's ~2 GB repository limit), with an effortless upload workflow directly from Obsidian.

## Next Actions

- [ ] Choose Google storage and gallery architecture (Google Drive folder, static gallery site, or external CDN)
	develop
- [ ] Design a low-friction upload workflow from Obsidian without bloating vault sync

## Notes
- Keeping photo binaries in Google Drive (like the `Health data/` Drive folder pattern) keeps the Obsidian vault fast and small.

@agent develop on this and get back to me with something · *done 18:41 ✓*

> [!note] Agent — Architecture & Prototype Plan (2026-12-19)
> **Recommended Stack: Google Drive (1 TB masters) + Static Gallery (`GitHub Pages` or `Cloudflare Pages`) + [[VPS Obsidian Brain]]**
>
> | Approach | Image Storage | Pros / Catch | Verdict |
> | :--- | :--- | :--- | :--- |
> | **Hybrid (Drive + WebP)** | Full-res JPEGs in 1 TB Drive; `600px`/`2000px` WebP (~200 KB) in gallery repo | Fast, free, works forever; 1,000 photos ≈ 200 MB | **Best Pick** |
> | **Pure Drive Proxy** | 100% in Google Drive (`lh3.googleusercontent.com/d/<ID>`) | Zero binaries in Git; Google can rate-limit or change URLs | Risky long-term |
> | **Drive + Cloudflare R2** | Masters in Drive; public WebP on R2 (10 GB free, $0 egress) | Scales to 50,000+ photos; needs Cloudflare account | Best if huge |
>
> **Zero-Bloat Upload Workflows (never bloats Obsidian Sync):**
> 1. **Drive-first (easiest for batches):** Drop developed Fujifilm JPEGs into Drive `Fujifilm Gallery/<Album>/` from Pixel Share or Mac → type `@agent publish fujifilm` in Obsidian. The VPS pulls new files via `gdrive`, reads EXIF (camera, lens, aperture, shutter, ISO, Fujifilm Film Simulation), builds WebP thumbnails + `gallery.json`, and deploys the site in ~20s.
> 2. **Obsidian-first (quick singles):** Paste a photo + caption in a staging note and trigger `@agent publish photo`. The VPS uploads the full-res original to Drive, publishes the WebP to the gallery, replaces the note embed with the live URL, and deletes the local image from the vault.
>
> **Minimalist Gallery UI (1-page static site, zero backend):**
> - Clean dark/light masonry grid, filter pills by album & Fujifilm Film Simulation (e.g. *Classic Chrome*, *Acros*), full-screen lightbox with EXIF bar, and optional full-res download link.
>
> **Ready to build a working prototype:** Reply with `@agent build fujifilm prototype` (and say if you prefer **GitHub Pages** or **Cloudflare Pages**, plus your Drive folder name if different from `Fujifilm Gallery/`). I will scaffold the static site, Python EXIF/WebP publisher script, and `gdrive` sync pipeline.

---
[[NOW]] · [[INDEX]]
