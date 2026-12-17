---
tags:
  - index
created: 2026-12-11
status: active
---

# Daily Notes

Daily briefings, priorities, quick capture, and reflections.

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
const todayISO = (() => {
  const d = new Date();
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
})();

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });
const bar = wrap.createDiv({ cls: "calm-hub-bar" });
const actions = bar.createDiv({ cls: "calm-hub-actions" });
const todayBtn = actions.createEl("button", { cls: "calm-hub-btn is-primary", text: "Open Today's Note" });
todayBtn.addEventListener("click", async () => {
  if (app.commands?.commands?.["daily-notes"]) {
    app.commands.executeCommandById("daily-notes");
    return;
  }
  const path = `Daily/${todayISO}.md`;
  if (!app.vault.getAbstractFileByPath(path)) {
    await app.vault.create(
      path,
      `---\ntags:\n  - daily\ncreated: ${todayISO}\nstatus: active\n---\n\n# ${todayISO}\n\n## Top Priorities\n\n- [ ] \n\n## Notes & Quick Capture\n\n- \n\n## End-of-Day Reflection\n\n- **Wins:** \n- **Carry forward:** \n\n---\nBack to [[Home]] · [[Daily/README|Daily]]\n`
    );
  }
  app.workspace.openLinkText(path, "Daily/README.md", false);
});

const dailies = dv.pages('"Daily"').where((p) => p.file.name !== "README").sort((p) => p.file.name, "desc");
if (dailies.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "No daily notes yet." });
} else {
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  dailies.forEach((p) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    const m = p.file.name.match(/^(\d{4})-(\d{2})-(\d{2})$/);
    const label = m
      ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])).toLocaleDateString("en-GB", {
          weekday: "short",
          day: "numeric",
          month: "short",
          year: "numeric",
        })
      : p.file.name;
    main.createDiv({ cls: "calm-hub-list-name", text: `${p.file.name}${p.file.name === todayISO ? " · Today" : ""}` });
    main.createDiv({ cls: "calm-hub-list-sub", text: label });

    const openN = p.file.tasks.where((t) => !t.completed && t.status === " ").length;
    const doneN = p.file.tasks.where((t) => t.completed).length;
    const pills = row.createDiv({ cls: "calm-hub-pills" });
    if (openN > 0) pills.createSpan({ cls: "calm-pill is-due", text: `${openN} open` });
    if (doneN > 0) pills.createSpan({ cls: "calm-pill is-done", text: `${doneN} done` });
    if (openN === 0 && doneN === 0) pills.createSpan({ cls: "calm-pill", text: "log" });

    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Daily/README.md", false)
    );
  });
}
```

- Template: [[Templates/Daily Note|Daily Note]]

---
Back to [[Home]] · [[Reviews/README|Reviews]]
