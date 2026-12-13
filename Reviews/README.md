---
tags:
  - index
created: 2026-12-11
status: active
---

# Reviews

Weekly reviews, inbox triage reports, and pending approvals.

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

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });
const reviews = dv.pages('"Reviews"').where((p) => p.file.name !== "README").sort((p) => p.file.name, "desc");

// 1. Pending Approvals
const pendingApprovals = [];
reviews.forEach((p) => {
  p.file.tasks
    .where((t) => !t.completed && t.status === " " && /approval|housekeeping/i.test(t.section?.subpath || ""))
    .forEach((t) => pendingApprovals.push({ page: p, task: t }));
});

if (pendingApprovals.length > 0) {
  const card = wrap.createDiv({ cls: "calm-hub-card is-warn" });
  const hdr = card.createDiv({ cls: "calm-hub-card-hdr" });
  hdr.createDiv({ cls: "calm-hub-title", text: "Needs Your Approval" });
  hdr.createSpan({ cls: "calm-pill is-warn", text: `${pendingApprovals.length} pending` });

  const tList = card.createDiv({ cls: "calm-hub-tasks" });
  pendingApprovals.forEach(({ page, task }) => {
    const state = { done: false };
    const row = tList.createDiv({ cls: "calm-hub-task-row" });
    const cb = row.createEl("input", { cls: "calm-hub-checkbox", type: "checkbox" });
    cb.addEventListener("click", async () => {
      const next = cb.checked;
      if (await toggleTaskInFile(page.file.path, task.line, next)) {
        state.done = next;
        row.classList.toggle("is-done", next);
      } else {
        cb.checked = state.done;
      }
    });
    const body = row.createDiv({ cls: "calm-hub-task-body" });
    body.createSpan({ cls: "calm-hub-task-text", text: cleanTaskText(task.text) });
    const src = body.createEl("a", { cls: "calm-hub-meta", text: page.file.name });
    src.style.cursor = "pointer";
    src.addEventListener("click", (e) => {
      e.preventDefault();
      app.workspace.openLinkText(page.file.path, "Reviews/README.md", false);
    });
  });
}

// 2. All Reviews
const weekly = reviews.where((p) => /weekly/i.test(p.file.name));
const inbox = reviews.where((p) => /inbox/i.test(p.file.name));
const other = reviews.where((p) => !/weekly|inbox/i.test(p.file.name));

function renderGroup(label, items) {
  if (items.length === 0) return;
  const list = wrap.createDiv({ cls: "calm-hub-list" });
  items.forEach((p) => {
    const row = list.createDiv({ cls: "calm-hub-list-row" });
    const main = row.createDiv({ cls: "calm-hub-list-main" });
    main.createDiv({ cls: "calm-hub-list-name", text: p.file.name });
    main.createDiv({ cls: "calm-hub-list-sub", text: label });
    const openCount = p.file.tasks.where((t) => !t.completed && t.status === " ").length;
    if (openCount > 0) {
      row.createSpan({ cls: "calm-pill is-due", text: `${openCount} open` });
    }
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Reviews/README.md", false)
    );
  });
}

if (reviews.length === 0) {
  wrap.createDiv({ cls: "calm-hub-empty", text: "No reviews yet." });
} else {
  renderGroup("Weekly Review", weekly);
  renderGroup("Inbox Review", inbox);
  renderGroup("Review", other);
}
```

- Template: [[Templates/Weekly Review|Weekly Review]] · Autonomous 5-step Weekly Sweep rules in [[AGENTS]]

---
Back to [[Home]] · [[Categories/Home MOC|Atlas MOC]] · [[00 Inbox/README|Inbox]] · [[Daily/README|Daily]]
