---
tags:
  - index
created: 2026-12-11
status: active
---

# 01 Projects

Active efforts with a clear outcome and finish line.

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
  s = s.replace(/\s*\((?:carried over from|carry-forward from|from)\s+[^)]+\)/gi, "");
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
async function extractGoal(filePath) {
  try {
    const f = app.vault.getAbstractFileByPath(filePath);
    if (!f) return "";
    const text = await app.vault.cachedRead(f);
    const m = text.match(/##\s+Goal[^\n]*\n+([^\n#][\s\S]*?)(?=\n##|$)/i);
    if (!m) return "";
    const line = cleanTaskText(m[1].split(/\r?\n/).find((l) => l.trim()) || "");
    if (/what does "finished" look like/i.test(line)) return "";
    return line;
  } catch (_) {
    return "";
  }
}

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });
const ACTIVE_STATUSES = new Set(["active", "in progress", "to do", "waiting"]);
const isProjActive = (p) => ACTIVE_STATUSES.has(String(p.status ?? "").trim().toLowerCase());
const allProj = dv.pages('"01 Projects"').where((p) => p.file.name !== "README");
const active = allProj.where(isProjActive).sort((p) => p.file.mtime, "desc");
const inactive = allProj.where((p) => !isProjActive(p)).sort((p) => p.file.mtime, "desc");

if (active.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "No active projects right now." });
} else {
  const grid = wrap.createDiv({ cls: "calm-hub-grid is-single" });
  for (const p of active) {
    const card = grid.createDiv({ cls: "calm-hub-card" });
    const hdr = card.createDiv({ cls: "calm-hub-card-hdr" });
    const title = hdr.createEl("a", { cls: "calm-hub-title", text: p.file.name });
    title.addEventListener("click", (e) => {
      e.preventDefault();
      app.workspace.openLinkText(p.file.path, "01 Projects/README.md", false);
    });
    const openTasks = p.file.tasks.where((t) => !t.completed && (t.status === " " || t.status === "/" || t.status === "?")).array();
    hdr.createSpan({
      cls: `calm-pill${openTasks.length === 0 ? " is-done" : ""}`,
      text: openTasks.length > 0 ? `${openTasks.length} open` : "No open tasks",
    });

    const goal = await extractGoal(p.file.path);
    if (goal) card.createDiv({ cls: "calm-hub-desc", text: goal });

    if (openTasks.length > 0) {
      const tList = card.createDiv({ cls: "calm-hub-tasks" });
      openTasks.slice(0, 4).forEach((t) => {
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
      });
      if (openTasks.length > 4) {
        const more = card.createEl("a", {
          cls: "calm-hub-meta",
          text: `+ ${openTasks.length - 4} more in project note →`,
        });
        more.style.cursor = "pointer";
        more.addEventListener("click", (e) => {
          e.preventDefault();
          app.workspace.openLinkText(p.file.path, "01 Projects/README.md", false);
        });
      }
    }
  }
}

if (inactive.length > 0) {
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  inactive.forEach((p) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    main.createDiv({ cls: "calm-hub-list-name", text: p.file.name });
    main.createDiv({ cls: "calm-hub-list-sub", text: `status: ${p.status || "paused"}` });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "01 Projects/README.md", false)
    );
  });
}
```

## Conventions

- Create new project notes using [[Templates/Project|Project]] (`tags: [project]` powers **Integrated Task Manager** project hubs whose H2 headings define sections).
- Keep `status: active` or `"In progress"` while underway; browse [[Categories/Active Efforts.base|Active Efforts.base]], and archive completed projects to [[04 Archive/README|04 Archive]] during Weekly Sweep per [[AGENTS]].

---
Back to [[Home]] · [[Categories/Home MOC|Atlas MOC]] · [[02 Areas/README|Areas]] · [[04 Archive/README|Archive]]
