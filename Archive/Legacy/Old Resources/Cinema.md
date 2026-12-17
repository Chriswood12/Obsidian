---
tags:
  - hub
  - media
created: 2026-12-11
status: active
cssclasses:
  - cinema-page
---

# Cinema & Watchlist

> [!tip] Add a show or movie in 5 seconds
> Press `Cmd/Ctrl + P`, run **Media DB: Open search modal**, or create a note inside `03 Resources/Shows & Movies/` using [[Templates/Show or Movie|Show or Movie]]. Set `cover` to a poster URL or `[[03 Resources/Covers/...]]` and it renders in a 35mm film strip below.

![[03 Resources/Shows & Movies.base]]

```dataviewjs
dv.container.style.display = "none";
try {
  const f = app.vault.getAbstractFileByPath("Templates/Styles/media-shelves.css");
  if (f) {
    const css = await app.vault.cachedRead(f);
    let el = document.getElementById("komo-media-shelves-style");
    if (!el) {
      el = document.createElement("style");
      el.id = "komo-media-shelves-style";
      document.head.appendChild(el);
    }
    if (el.textContent !== css) el.textContent = css;
  }
} catch (_) {}
```

---
Back to [[Home]] · [[03 Resources/Bookshelf|Bookshelf]] · [[03 Resources/Stoic Quotes|Stoic Quotes]] · [[03 Resources/README|03 Resources]]
