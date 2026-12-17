---
tags:
  - hub
  - books
created: 2026-12-11
status: active
cssclasses:
  - bookshelf-page
---

# Bookshelf

> [!tip] Add a book in 5 seconds
> Press `Cmd/Ctrl + P`, run **Media DB: Open search modal (Book)**, search any title, and it drops into `03 Resources/Books/` with cover art automatically. Or create a note using [[Templates/Book|Book]].

![[03 Resources/Books.base]]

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
Back to [[Home]] · [[03 Resources/Stoic Quotes|Stoic Quotes]] · [[03 Resources/Cinema|Cinema]] · [[03 Resources/README|03 Resources]]
