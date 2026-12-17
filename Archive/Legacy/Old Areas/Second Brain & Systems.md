---
tags:
  - area
created: 2026-12-11
status: active
---

# Second Brain & Systems

Ongoing maintenance of this Obsidian vault, Git/Fit sync across Mac and Pixel, capture habits, and automated reviews.

## Active Dashboard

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
function cleanTaskText(raw) {
  let s = String(raw || "");
  s = s.replace(/\s*\[(?:due|scheduled|completion|repeat|priority|start|created)::[^\]]+\]/gi, "");
  s = s.replace(/\s*\(\s*(?:\[\[[^\]]+\]\](?:\s*[·,/&]\s*|\s+)*)+\)/g, "");
  s = s.replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1");
  s = s.replace(/\[\[([^\]]+)\]\]/g, (_, t) => t.split("/").pop());
  return s.replace(/[`*]+/g, "").replace(/\s+/g, " ").trim();
}
async function toggleTaskInFile(filePath, lineNum, checkNow) {
  const file = app.vault.getAbstractFileByPath(filePath);
  if (!file) return false;
  let updated = false;
  await app.vault.process(file, (content) => {
    const lines = content.split(/\r?\n/);
    const idx = Number(lineNum);
    if (!Number.isInteger(idx) || idx < 0 || idx >= lines.length) return content;
    const line = lines[idx];
    if (checkNow && /^\s*-\s*\[\s\]\s+/.test(line)) {
      let next = line.replace(/^(\s*-\s*)\[\s\](\s+)/, "$1[x]$2");
      next = next.replace(/\s*\[completion::[^\]]+\]/gi, "").trimEnd() + `  [completion:: ${todayISO}]`;
      lines[idx] = next;
      updated = true;
    } else if (!checkNow && /^\s*-\s*\[[xX]\]\s+/.test(line)) {
      let next = line.replace(/^(\s*-\s*)\[[xX]\](\s+)/, "$1[ ]$2");
      next = next.replace(/\s*\[completion::[^\]]+\]/gi, "").trimEnd();
      lines[idx] = next;
      updated = true;
    }
    return updated ? lines.join("\n") : content;
  });
  return updated;
}

const cur = dv.current();
const linkedPaths = new Set([
  ...cur.file.inlinks.array().map((l) => l.path),
  ...cur.file.outlinks.array().map((l) => l.path),
]);
const linkedPages = [...linkedPaths]
  .map((p) => dv.page(p))
  .filter(Boolean)
  .filter((p) => !p.file.name.includes("README") && !p.file.path.startsWith("04 Archive/"));

const projects = linkedPages.filter((p) => p.file.folder === "01 Projects" && p.status === "active");
const resources = linkedPages.filter((p) => p.file.folder === "03 Resources");

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });

if (projects.length > 0) {
  const card = wrap.createDiv({ cls: "calm-hub-card" });
  card.createDiv({ cls: "calm-hub-card-hdr" }).createDiv({ cls: "calm-hub-title", text: "Active Projects & Next Actions" });
  const tList = card.createDiv({ cls: "calm-hub-tasks" });
  projects.forEach((p) => {
    p.file.tasks
      .where((t) => !t.completed && t.status === " ")
      .forEach((t) => {
        const state = { done: false };
        const row = tList.createDiv({ cls: "calm-hub-task-row" });
        const cb = row.createEl("input", { cls: "calm-hub-checkbox", type: "checkbox" });
        cb.addEventListener("click", async () => {
          const next = cb.checked;
          if (await toggleTaskInFile(p.file.path, t.line, next)) {
            state.done = next;
            row.classList.toggle("is-done", next);
          } else {
            cb.checked = state.done;
          }
        });
        const body = row.createDiv({ cls: "calm-hub-task-body" });
        body.createSpan({ cls: "calm-hub-task-text", text: cleanTaskText(t.text) });
        const src = body.createEl("a", { cls: "calm-hub-meta", text: p.file.name });
        src.style.cursor = "pointer";
        src.addEventListener("click", (e) => {
          e.preventDefault();
          app.workspace.openLinkText(p.file.path, cur.file.path, false);
        });
      });
  });
}

if (resources.length > 0) {
  const card = wrap.createDiv({ cls: "calm-hub-card" });
  card.createDiv({ cls: "calm-hub-card-hdr" }).createDiv({ cls: "calm-hub-title", text: "Linked Research & Guides" });
  const list = card.createDiv({ cls: "calm-hub-list" });
  resources.forEach((p) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    row.createDiv({ cls: "calm-hub-list-main" }).createDiv({ cls: "calm-hub-list-name", text: p.file.name });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, cur.file.path, false)
    );
  });
}
```

## Core References

- Dashboard: [[Home]]
- Setup & Rules: [[SETUP|Vault Setup]] · [[AGENTS|Agent Rules]]
- Research: [[03 Resources/Obsidian UI Improvements Research|Obsidian UI Improvements Research]] · [[03 Resources/Vault Automation Ideas|Vault Automation Ideas]]
- Projects: [[Improve Second Brain]] · [[01 Projects/Fujifilm Photo Website|Fujifilm Photo Website]] *(draft)* · [[04 Archive/Voice Notes Workflow|Voice Notes Workflow]] *(archived)*

---
Back to [[Home]] · [[02 Areas/README|Areas]]
