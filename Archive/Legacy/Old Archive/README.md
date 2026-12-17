---
tags:
  - index
created: 2026-12-11
status: active
---

# 04 Archive

Completed projects, inactive areas, and triaged captures kept for reference.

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
const files = app.vault
  .getFiles()
  .filter((f) => f.path.startsWith("04 Archive/") && f.name !== "README.md")
  .sort((a, b) => (b.stat?.mtime || 0) - (a.stat?.mtime || 0));

if (files.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "Archive is empty." });
} else {
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  files.forEach((f) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    main.createDiv({ cls: "calm-hub-list-name", text: f.extension === "md" ? f.basename : f.name });
    main.createDiv({
      cls: "calm-hub-list-sub",
      text: f.extension === "md" ? "archived note" : `${f.extension.toUpperCase()} attachment`,
    });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(f.path, "04 Archive/README.md", false)
    );
  });
}
```

---
Back to [[Home]]
