---
tags:
  - index
created: 2026-12-11
status: active
---

# 03 Resources

Reference material, media shelves, and reusable knowledge.

```dataviewjs
try {
  const f = app.vault.getAbstractFileByPath("Templates/Styles/calm-reading.css");
  if (f) {
    const css = await app.vault.cachedRead(f);
    let el = document.getElementById("komo-calm-reading-style");
    if (!el) {
      el = document.createElement("style");
      el.id = "komo-calm-reading-style";
      document.head.appendChild(el);
    }
    if (el.textContent !== css) el.textContent = css;
  }
} catch (_) {}

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });

const featured = [
  { name: "Bookshelf", desc: "3D hardcover gallery", path: "03 Resources/Bookshelf" },
  { name: "Cinema", desc: "35mm watchlist & log", path: "03 Resources/Cinema" },
  { name: "Stoic Quotes", desc: "Commonplace wisdom", path: "03 Resources/Stoic Quotes" },
  { name: "Health Metrics Log", desc: "Weekly Fitbit & Hevy trends", path: "03 Resources/Health Metrics Log" },
];

const featGrid = wrap.createDiv({ cls: "calm-hub-grid" });
featured.forEach((item) => {
  const card = featGrid.createDiv({ cls: "calm-hub-card" });
  const hdr = card.createDiv({ cls: "calm-hub-card-hdr" });
  const title = hdr.createEl("a", { cls: "calm-hub-title", text: item.name });
  title.addEventListener("click", (e) => {
    e.preventDefault();
    app.workspace.openLinkText(item.path, "03 Resources/README.md", false);
  });
  card.createDiv({ cls: "calm-hub-desc", text: item.desc });
});

const featuredPaths = new Set(featured.map((f) => `${f.path}.md`));
const notes = dv
  .pages('"03 Resources"')
  .where(
    (p) =>
      p.file.name !== "README" &&
      !featuredPaths.has(p.file.path) &&
      !p.file.path.startsWith("03 Resources/Books/") &&
      !p.file.path.startsWith("03 Resources/Shows & Movies/")
  )
  .sort((p) => p.file.mtime, "desc");

if (notes.length > 0) {
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  notes.forEach((p) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    main.createDiv({ cls: "calm-hub-list-name", text: p.file.name });
    const tags = (p.file.tags || []).filter((t) => t !== "#resource").join(" ");
    const dateStr = p.file.mtime?.toFormat ? p.file.mtime.toFormat("yyyy-MM-dd") : "";
    main.createDiv({
      cls: "calm-hub-list-sub",
      text: [dateStr, tags].filter(Boolean).join(" · "),
    });
    const openCount = p.file.tasks.where((t) => !t.completed && t.status === " ").length;
    if (openCount > 0) {
      row.createSpan({ cls: "calm-pill is-due", text: `${openCount} open` });
    }
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "03 Resources/README.md", false)
    );
  });
}
```

## Conventions

- Use [[Templates/Resource|Resource]] for general notes, [[Templates/Book|Book]] for books, [[Templates/Show or Movie|Show or Movie]] for cinema entries, and [[Templates/Reference|Reference]] for entries in [[References/README|References/]].
- Rate books, media, and references on Steph Ango's **1–7 scale** (`1=Evil` … `7=Perfect`), browse [[Categories/References.base|References.base]], and file external web articles in [[Clippings/README|Clippings/]].

---
Back to [[Home]] · [[Categories/Home MOC|Atlas MOC]] · [[01 Projects/README|Projects]] · [[02 Areas/README|Areas]]
