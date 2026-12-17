---
tags:
  - index
created: 2026-12-11
status: active
---

# 00 Inbox

Quick capture landing zone for unstructured thoughts, photos, and mobile notes.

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

const pad2 = (n) => String(n).padStart(2, "0");
const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });
const bar = wrap.createDiv({ cls: "calm-hub-bar" });
const actions = bar.createDiv({ cls: "calm-hub-actions" });
const capBtn = actions.createEl("button", { cls: "calm-hub-btn is-primary", text: "New Quick Capture" });
capBtn.addEventListener("click", async () => {
  const now = new Date();
  const iso = `${now.getFullYear()}-${pad2(now.getMonth() + 1)}-${pad2(now.getDate())}`;
  const stamp = `${iso} ${pad2(now.getHours())}${pad2(now.getMinutes())}`;
  let path = `00 Inbox/Capture ${stamp}.md`;
  if (app.vault.getAbstractFileByPath(path)) {
    path = `00 Inbox/Capture ${stamp}${pad2(now.getSeconds())}.md`;
  }
  await app.vault.create(
    path,
    `---\ntags:\n  - inbox\ncreated: ${iso}\nstatus: draft\n---\n\n# Quick Capture\n\n- \n`
  );
  app.workspace.openLinkText(path, "00 Inbox/README.md", false);
});

const files = app.vault
  .getFiles()
  .filter((f) => f.path.startsWith("00 Inbox/") && f.name !== "README.md")
  .sort((a, b) => (b.stat?.mtime || 0) - (a.stat?.mtime || 0));

if (files.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "Inbox Zero ✓ — drop new thoughts here anytime." });
} else {
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  files.forEach((f) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    main.createDiv({ cls: "calm-hub-list-name", text: f.extension === "md" ? f.basename : f.name });
    main.createDiv({
      cls: "calm-hub-list-sub",
      text: f.extension === "md" ? "note" : `${f.extension.toUpperCase()} attachment`,
    });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(f.path, "00 Inbox/README.md", false)
    );
  });
}
```

## Workflow

- Drop raw notes here without worrying about structure; quick-captured tasks from Integrated Task Manager land in [[00 Inbox/Tasks Inbox|Tasks Inbox]].
- Hourly triage summaries appear in [[Reviews/README|Reviews]] so captures stay untouched; Weekly Sweeps file processed inbox notes per [[AGENTS]].

---
Back to [[Home]] · [[Categories/Home MOC|Atlas MOC]] · [[Reviews/README|Reviews]]
