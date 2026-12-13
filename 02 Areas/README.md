---
tags:
  - index
created: 2026-12-11
status: active
---

# 02 Areas

Ongoing responsibilities, roles, and routines without a fixed end date.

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

function cleanText(raw) {
  let s = String(raw || "");
  s = s.replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1");
  s = s.replace(/\[\[([^\]]+)\]\]/g, (_, t) => t.split("/").pop());
  return s.replace(/[`*]+/g, "").replace(/\s+/g, " ").trim();
}
async function extractSummary(filePath) {
  try {
    const f = app.vault.getAbstractFileByPath(filePath);
    if (!f) return "";
    const text = await app.vault.cachedRead(f);
    const body = text.replace(/^---[\s\S]*?---\s*/, "");
    const lines = body.split(/\r?\n/);
    for (const line of lines) {
      const t = line.trim();
      if (!t || t.startsWith("#") || t.startsWith("-") || t.startsWith("`" + "``") || t.startsWith(">")) continue;
      return cleanText(t);
    }
    return "";
  } catch (_) {
    return "";
  }
}

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });
const areas = dv.pages('"02 Areas"').where((p) => p.file.name !== "README").sort((p) => p.file.name, "asc");

if (areas.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "No area notes yet." });
} else {
  const grid = wrap.createDiv({ cls: "calm-hub-grid" });
  for (const area of areas) {
    const card = grid.createDiv({ cls: "calm-hub-card" });
    const hdr = card.createDiv({ cls: "calm-hub-card-hdr" });
    const title = hdr.createEl("a", { cls: "calm-hub-title", text: area.file.name });
    title.addEventListener("click", (e) => {
      e.preventDefault();
      app.workspace.openLinkText(area.file.path, "02 Areas/README.md", false);
    });

    const linkedSet = new Set([
      ...area.file.inlinks.array().map((l) => l.path),
      ...area.file.outlinks.array().map((l) => l.path),
    ]);
    const projCount = [...linkedSet].filter((p) => {
      if (!p.startsWith("01 Projects/") || p.endsWith("README.md")) return false;
      const page = dv.page(p);
      return page && page.status === "active";
    }).length;
    const resCount = [...linkedSet].filter(
      (p) => p.startsWith("03 Resources/") && !p.endsWith("README.md")
    ).length;

    const pills = card.createDiv({ cls: "calm-hub-pills" });
    pills.createSpan({ cls: "calm-pill", text: `${projCount} active project${projCount === 1 ? "" : "s"}` });
    pills.createSpan({ cls: "calm-pill", text: `${resCount} resource${resCount === 1 ? "" : "s"}` });

    const desc = await extractSummary(area.file.path);
    if (desc) card.createDiv({ cls: "calm-hub-desc", text: desc });
  }
}
```

---
Back to [[Home]] · [[01 Projects/README|Projects]] · [[03 Resources/README|Resources]]
