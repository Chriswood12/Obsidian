---
tags:
  - dashboard
created: 2026-12-11
status: active
cssclasses:
  - dashboard-layout
---

```dataviewjs
// ── MINIMAL CALM DASHBOARD: SYNCED CSS + HELPERS ────────────────────────────
async function ensureSyncedStyle(id, vaultPath) {
  try {
    const f = app.vault.getAbstractFileByPath(vaultPath);
    if (!f) return;
    const css = await app.vault.cachedRead(f);
    let el = document.getElementById(id);
    if (!el) {
      el = document.createElement("style");
      el.id = id;
      document.head.appendChild(el);
    }
    if (el.textContent !== css) el.textContent = css;
  } catch (_) {}
}
await ensureSyncedStyle("komo-launchpad-style", "Templates/Styles/launchpad-komorebi.css");
await ensureSyncedStyle("komo-media-shelves-style", "Templates/Styles/media-shelves.css");
await ensureSyncedStyle("komo-calm-reading-style", "Templates/Styles/calm-reading.css");

if (window.__komoClock) { clearInterval(window.__komoClock); window.__komoClock = null; }
if (window.__komoPomo) { clearInterval(window.__komoPomo); window.__komoPomo = null; }

const pad2 = (n) => String(n).padStart(2, "0");
function localDateISO(d = new Date()) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
function parseLocalISO(iso) {
  const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return null;
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
}
function toISO(val) {
  if (!val) return null;
  if (typeof val === "string") {
    const m = val.match(/^(\d{4}-\d{2}-\d{2})/);
    return m ? m[1] : null;
  }
  if (typeof val.toISODate === "function") return val.toISODate();
  if (val instanceof Date && !isNaN(val.getTime())) return localDateISO(val);
  return null;
}
function safeIcon(el, iconName, fallbackText) {
  try {
    if (typeof setIcon === "function") setIcon(el, iconName);
    else el.textContent = fallbackText;
  } catch (_) {
    el.textContent = fallbackText;
  }
  if (!el.firstChild) el.textContent = fallbackText;
}
function showNotice(msg) {
  try {
    if (typeof Notice === "function") new Notice(msg);
  } catch (_) {}
}
function isOpenTask(t) {
  return Boolean(t) && !t.completed && (t.status === " " || t.status === "/" || t.status === "?");
}
function cleanTaskText(raw) {
  let s = String(raw || "");
  s = s.replace(/\s*\[(?:due|scheduled|completion|repeat|priority|start|created)::[^\]]+\]/gi, "");
  s = s.replace(/\s*\((?:carried over from|carry-forward from|from)\s+[^)]+\)/gi, "");
  s = s.replace(/\s*\(\s*(?:\[\[[^\]]+\]\](?:\s*[·,/&]\s*|\s+)*)+\)/g, "");
  s = s.replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1");
  s = s.replace(/\[\[([^\]]+)\]\]/g, (_, target) => target.split("/").pop());
  s = s.replace(/[`*]+/g, "");
  s = s.replace(/\s*\(\s*\)\s*/g, " ");
  s = s.replace(/\s+/g, " ").trim();
  return s;
}
function extractTaskKeywords(raw) {
  const plain = cleanTaskText(raw).toLowerCase().replace(/[^a-z0-9æøå]+/g, " ");
  return new Set(plain.split(/\s+/).filter((w) => w.length > 3));
}
function extractWikilinkTargets(raw) {
  const targets = new Set();
  const rx = /\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/g;
  let m;
  while ((m = rx.exec(String(raw || ""))) !== null) {
    targets.add(m[1].split("/").pop().trim().toLowerCase());
  }
  return targets;
}
function formatDueBadge(dueISO, todayISO) {
  if (!dueISO) return null;
  if (dueISO < todayISO) return { label: `Overdue · ${dueISO.slice(5)}`, cls: "is-overdue" };
  if (dueISO === todayISO) return { label: "Today", cls: "is-today" };
  const todayD = parseLocalISO(todayISO);
  const dueD = parseLocalISO(dueISO);
  if (todayD && dueD) {
    const diffDays = Math.round((dueD - todayD) / 86400000);
    if (diffDays === 1) return { label: "Tomorrow", cls: "is-soon" };
    const nice = dueD.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
    return { label: nice, cls: diffDays <= 3 ? "is-soon" : "is-later" };
  }
  return { label: dueISO, cls: "is-later" };
}
async function toggleTaskInFile(filePath, lineNum, checkNow) {
  const file = app.vault.getAbstractFileByPath(filePath);
  if (!file) {
    showNotice("Could not find file: " + filePath);
    return false;
  }
  let updated = false;
  const today = localDateISO();
  await app.vault.process(file, (content) => {
    const lines = content.split(/\r?\n/);
    const idx = Number(lineNum);
    if (!Number.isInteger(idx) || idx < 0 || idx >= lines.length) return content;
    const line = lines[idx];
    if (checkNow && /^\s*-\s*\[\s\]\s+/.test(line)) {
      let next = line.replace(/^(\s*-\s*)\[\s\](\s+)/, "$1[x]$2");
      next = next.replace(/\s*\[completion::[^\]]+\]/gi, "").trimEnd();
      next += `  [completion:: ${today}]`;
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
  if (!updated) {
    showNotice("Task moved — opening note instead.");
    app.workspace.openLinkText(filePath, "Home.md", false);
  }
  return updated;
}
async function openOrCreateToday() {
  if (app.commands?.commands?.["daily-notes"]) {
    app.commands.executeCommandById("daily-notes");
    return;
  }
  const iso = localDateISO();
  const path = `Daily/${iso}.md`;
  if (!app.vault.getAbstractFileByPath(path)) {
    await app.vault.create(
      path,
      `---\ntags:\n  - daily\ncreated: ${iso}\nstatus: active\n---\n\n# ${iso}\n\n## Top Priorities\n\n- [ ] \n\n## Notes & Quick Capture\n\n- \n\n## End-of-Day Reflection\n\n- **Wins:** \n- **Carry forward:** \n\n---\nBack to [[Home]] · [[Daily/README|Daily]]\n`
    );
  }
  app.workspace.openLinkText(path, "Home.md", false);
}
async function newQuickCapture() {
  const now = new Date();
  const stamp = `${localDateISO(now)} ${pad2(now.getHours())}${pad2(now.getMinutes())}`;
  let path = `00 Inbox/Capture ${stamp}.md`;
  if (app.vault.getAbstractFileByPath(path)) {
    path = `00 Inbox/Capture ${stamp}${pad2(now.getSeconds())}.md`;
  }
  await app.vault.create(
    path,
    `---\ntags:\n  - inbox\ncreated: ${localDateISO(now)}\nstatus: draft\n---\n\n# Quick Capture\n\n- \n`
  );
  app.workspace.openLinkText(path, "Home.md", false);
}

// ── ROOT CONTAINER & HEADER BAR ─────────────────────────────────────────────
const root = dv.container.createDiv({ cls: "calm-home" });
const now = new Date();
const todayISO = localDateISO(now);
const hour = now.getHours();
const greetingText =
  hour < 5
    ? "Late night focus, Chris"
    : hour < 12
      ? "Good morning, Chris"
      : hour < 18
        ? "Good afternoon, Chris"
        : "Good evening, Chris";

const header = root.createDiv({ cls: "calm-header" });
const hLeft = header.createDiv({ cls: "calm-header-left" });
hLeft.createDiv({ cls: "calm-greeting", text: greetingText });
hLeft.createDiv({
  cls: "calm-date-line",
  text: now.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }),
});

const hRight = header.createDiv({ cls: "calm-header-right" });
const weatherPill = hRight.createDiv({ cls: "calm-weather-pill", text: "Aarhus · …" });

function weatherLabel(code) {
  if (code === 0) return "☀️ Clear";
  if (code <= 2) return "⛅ Partly cloudy";
  if (code === 3) return "☁️ Overcast";
  if (code <= 48) return "🌫️ Fog";
  if (code <= 67) return "🌧️ Rain";
  if (code <= 77) return "❄️ Snow";
  if (code <= 82) return "🌦️ Showers";
  return "⛈️ Storm";
}
async function fetchJsonSafe(url) {
  try {
    const reqFn =
      typeof requestUrl === "function"
        ? requestUrl
        : typeof require === "function"
          ? require("obsidian")?.requestUrl
          : null;
    if (typeof reqFn === "function") {
      const r = await reqFn({ url });
      if (r && r.json) return r.json;
      if (r && r.text) return JSON.parse(r.text);
    }
  } catch (_) {}
  const res = await fetch(url);
  if (!res.ok) throw new Error("Weather HTTP " + res.status);
  return await res.json();
}
async function loadWeather() {
  const CACHE_KEY = "komo-weather-aarhus-v2";
  const TTL = 15 * 60 * 1000;
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (raw) {
      const cached = JSON.parse(raw);
      if (Date.now() - cached.ts < TTL && typeof cached.temp === "number") {
        weatherPill.textContent = `Aarhus · ${weatherLabel(cached.code)} ${Math.round(cached.temp)}°C`;
        return;
      }
    }
    const data = await fetchJsonSafe(
      "https://api.open-meteo.com/v1/forecast?latitude=56.1629&longitude=10.2039&current=temperature_2m,weather_code&timezone=Europe%2FCopenhagen"
    );
    const temp = data?.current?.temperature_2m;
    const code = data?.current?.weather_code ?? 0;
    if (typeof temp === "number") {
      localStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), temp, code }));
      weatherPill.textContent = `Aarhus · ${weatherLabel(code)} ${Math.round(temp)}°C`;
    } else {
      weatherPill.textContent = "Aarhus";
    }
  } catch (_) {
    weatherPill.textContent = "Aarhus · Offline";
  }
}
void loadWeather();

[
  { label: "Today", icon: "calendar", em: "📅", primary: true, run: openOrCreateToday },
  { label: "Capture", icon: "plus", em: "＋", primary: false, run: newQuickCapture },
  {
    label: "Search",
    icon: "search",
    em: "🔍",
    primary: false,
    run: () => app.commands.executeCommandById("global-search:open"),
  },
].forEach((act) => {
  const btn = hRight.createDiv({
    cls: `calm-action-btn${act.primary ? " is-primary" : ""}`,
  });
  const ico = btn.createDiv({ cls: "calm-action-ico" });
  safeIcon(ico, act.icon, act.em);
  btn.createSpan({ text: act.label });
  btn.addEventListener("click", () => void act.run());
});

// ── CONDITIONAL NEEDS ATTENTION STRIP ───────────────────────────────────────
const inboxAllFiles = app.vault
  .getFiles()
  .filter((f) => f.path.startsWith("00 Inbox/") && f.name !== "README.md");
const inboxNotes = inboxAllFiles.filter((f) => f.extension === "md");
const inboxCount = inboxNotes.length > 0 ? inboxNotes.length : inboxAllFiles.length;

const reviewsPages = dv.pages('"Reviews"').where((p) => p.file.name !== "README");
const approvalItems = [];
reviewsPages.forEach((p) => {
  const pending = p.file.tasks.where(
    (t) => isOpenTask(t) && /approval|housekeeping/i.test(t.section?.subpath || "")
  );
  if (pending.length > 0) {
    approvalItems.push({ page: p, count: pending.length });
  }
});

if (inboxCount > 0 || approvalItems.length > 0) {
  const strip = root.createDiv({ cls: "calm-alert-strip" });
  strip.createDiv({ cls: "calm-alert-label", text: "Needs Attention" });
  const pills = strip.createDiv({ cls: "calm-alert-pills" });

  if (inboxCount > 0) {
    const label =
      inboxNotes.length === 1
        ? `1 inbox note (${inboxNotes[0].basename})`
        : inboxNotes.length > 1
          ? `${inboxNotes.length} inbox notes`
          : `${inboxAllFiles.length} inbox file${inboxAllFiles.length === 1 ? "" : "s"}`;
    const pill = pills.createDiv({ cls: "calm-alert-pill", text: `${label} →` });
    pill.addEventListener("click", () => {
      app.workspace.openLinkText("00 Inbox/README", "Home.md", false);
    });
  }

  approvalItems.forEach(({ page, count }) => {
    const pill = pills.createDiv({
      cls: "calm-alert-pill",
      text: `${count} approval${count === 1 ? "" : "s"} in ${page.file.name} →`,
    });
    pill.addEventListener("click", () => {
      app.workspace.openLinkText(page.file.path, "Home.md", false);
    });
  });
}

// ── MAIN 2-COLUMN LAYOUT ────────────────────────────────────────────────────
const grid = root.createDiv({ cls: "calm-home-grid" });
const colMain = grid.createDiv({ cls: "calm-col" });
const colSide = grid.createDiv({ cls: "calm-col" });

// Helper to render interactive task rows cleanly
function renderTaskRow(listEl, item) {
  const row = listEl.createDiv({ cls: `calm-task-row${item.done ? " is-done" : ""}` });
  const cb = row.createEl("input", { cls: "calm-checkbox", type: "checkbox" });
  cb.checked = item.done;
  cb.addEventListener("click", async (e) => {
    e.stopPropagation();
    const nextState = cb.checked;
    const ok = await toggleTaskInFile(item.path, item.line, nextState);
    if (ok) {
      item.done = nextState;
      row.classList.toggle("is-done", nextState);
    } else {
      cb.checked = item.done;
    }
  });

  const body = row.createDiv({ cls: "calm-task-body" });
  body.createDiv({ cls: "calm-task-text", text: item.text });

  if (item.badge || item.sourceName) {
    const meta = body.createDiv({ cls: "calm-task-meta" });
    if (item.badge) {
      meta.createSpan({ cls: `calm-badge ${item.badge.cls}`, text: item.badge.label });
    }
    if (item.sourceName) {
      const src = meta.createSpan({ cls: "calm-source-chip", text: item.sourceName });
      src.addEventListener("click", (e) => {
        e.stopPropagation();
        app.workspace.openLinkText(item.sourcePath, "Home.md", false);
      });
    }
  }
}

// ── CARD 1: TODAY ───────────────────────────────────────────────────────────
const todayCard = colMain.createDiv({ cls: "calm-card" });
const todayHdr = todayCard.createDiv({ cls: "calm-card-hdr" });
todayHdr.createDiv({ cls: "calm-card-title", text: "Today" });
const todayPath = `Daily/${todayISO}.md`;
const todayPage = dv.page(todayPath);

const openTodayLink = todayHdr.createDiv({
  cls: "calm-card-link",
  text: todayPage ? "Open note →" : "Create today →",
});
openTodayLink.addEventListener("click", () => void openOrCreateToday());

// Extract today's schedule summary from ### Calendar (Today)
async function extractScheduleSummary(filePath) {
  try {
    const f = app.vault.getAbstractFileByPath(filePath);
    if (!f) return null;
    const content = await app.vault.cachedRead(f);
    const calMatch = content.match(/###\s+Calendar\s*\(Today\)\s*\n([\s\S]*?)(?=\n###|\n##|$)/i);
    if (!calMatch) return null;
    const rawLines = calMatch[1].split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const events = [];
    let lookingAhead = "";
    for (const line of rawLines) {
      if (/^looking ahead/i.test(line.replace(/^[*_]+|[*_]+$/g, ""))) {
        lookingAhead = cleanTaskText(line.replace(/^[*_]+|[*_]+$/g, ""));
      } else if (line.startsWith("-")) {
        const cleaned = cleanTaskText(line.slice(1));
        if (!cleaned) continue;
        if (/no events scheduled today/i.test(cleaned)) continue;
        events.push(cleaned);
      }
    }
    return { events, lookingAhead };
  } catch (_) {
    return null;
  }
}

const sched = todayPage ? await extractScheduleSummary(todayPath) : null;
if (sched) {
  const sBox = todayCard.createDiv({ cls: "calm-schedule-box" });
  if (sched.events.length === 0) {
    sBox.createDiv({ cls: "calm-schedule-main", text: "Free day today" });
  } else {
    sBox.createDiv({ cls: "calm-schedule-main", text: sched.events.slice(0, 3).join(" · ") });
  }
  if (sched.lookingAhead) {
    sBox.createDiv({ cls: "calm-schedule-sub", text: sched.lookingAhead });
  }
}

// Collect Today's tasks and detect matching same-day deadlines across vault for dedup
const allActivePages = dv
  .pages()
  .where((p) => !p.file.path.startsWith("Templates/") && !p.file.path.startsWith("04 Archive/"));

const allOpenDueTasks = [];
allActivePages.forEach((p) => {
  if (p.file.folder === "Daily" && /^\d{4}-\d{2}-\d{2}$/.test(p.file.name) && p.file.name < todayISO) {
    return;
  }
  p.file.tasks.where(isOpenTask).forEach((t) => {
    const subpath = t.section?.subpath || "";
    if (p.file.folder === "Reviews" && /approval|housekeeping/i.test(subpath)) return;
    const dueISO = toISO(t.due);
    if (dueISO) allOpenDueTasks.push({ page: p, task: t, dueISO });
  });
});

const todayItems = [];
if (todayPage) {
  const rawTodayTasks = todayPage.file.tasks.where(isOpenTask).array();
  rawTodayTasks.sort((a, b) => {
    const aPrio = /top priorities/i.test(a.section?.subpath || "") ? 0 : 1;
    const bPrio = /top priorities/i.test(b.section?.subpath || "") ? 0 : 1;
    if (aPrio !== bPrio) return aPrio - bPrio;
    return (a.line || 0) - (b.line || 0);
  });
  rawTodayTasks.forEach((t) => {
    let dueISO = toISO(t.due);
    if (!dueISO) {
      const kws = extractTaskKeywords(t.text);
      const links = extractWikilinkTargets(t.text);
      const matchDue = allOpenDueTasks.find((d) => {
        if (d.dueISO !== todayISO) return false;
        const dLinks = extractWikilinkTargets(d.task.text);
        if ([...links].some((l) => dLinks.has(l) || d.page.file.name.toLowerCase() === l)) return true;
        const dKws = extractTaskKeywords(d.task.text);
        const overlap = [...kws].filter((w) => dKws.has(w)).length;
        return overlap >= 2;
      });
      if (matchDue) dueISO = matchDue.dueISO;
    }
    todayItems.push({
      path: todayPage.file.path,
      line: t.line,
      raw: t.text,
      text: cleanTaskText(t.text),
      done: false,
      dueISO,
      badge: dueISO ? formatDueBadge(dueISO, todayISO) : null,
      keywords: extractTaskKeywords(t.text),
      links: extractWikilinkTargets(t.text),
    });
  });
}

if (!todayPage) {
  todayCard.createDiv({
    cls: "calm-empty",
    text: "No daily note yet for today — tap Create today above when ready.",
  });
} else if (todayItems.length === 0) {
  todayCard.createDiv({ cls: "calm-empty", text: "All clear for today ✓" });
} else {
  const tList = todayCard.createDiv({ cls: "calm-task-list" });
  todayItems.forEach((item) => renderTaskRow(tList, item));
}

// ── CARD 2: UPCOMING DEADLINES (DEDUPLICATED) ───────────────────────────────
const dueCard = colMain.createDiv({ cls: "calm-card" });
const dueHdr = dueCard.createDiv({ cls: "calm-card-hdr" });
dueHdr.createDiv({ cls: "calm-card-title", text: "Upcoming Deadlines" });

const upcomingItems = [];
const seenKey = new Set();

allOpenDueTasks
  .sort((a, b) => a.dueISO.localeCompare(b.dueISO))
  .forEach(({ page, task, dueISO }) => {
    if (page.file.path === todayPath) return;

    const candText = cleanTaskText(task.text);
    const candKws = extractTaskKeywords(task.text);
    const candLinks = extractWikilinkTargets(task.text);
    const pageStem = page.file.name.toLowerCase();

    // Skip if already represented on Today's list
    const overlapsToday = todayItems.some((ti) => {
      if (dueISO !== todayISO && ti.dueISO !== dueISO) return false;
      if ([...ti.links].some((l) => l === pageStem || candLinks.has(l))) return true;
      const shared = [...candKws].filter((w) => ti.keywords.has(w)).length;
      return shared >= 2;
    });
    if (overlapsToday) return;

    const dedupKey = `${dueISO}::${candText.toLowerCase()}`;
    if (seenKey.has(dedupKey)) return;
    seenKey.add(dedupKey);

    upcomingItems.push({
      path: page.file.path,
      line: task.line,
      text: candText,
      done: false,
      badge: formatDueBadge(dueISO, todayISO),
      sourceName: page.file.name,
      sourcePath: page.file.path,
    });
  });

if (upcomingItems.length === 0) {
  dueCard.createDiv({ cls: "calm-empty", text: "No upcoming deadlines." });
} else {
  const dList = dueCard.createDiv({ cls: "calm-task-list" });
  upcomingItems.slice(0, 10).forEach((item) => renderTaskRow(dList, item));
}

// ── CARD 3 (RIGHT TOP): ACTIVE PROJECTS ─────────────────────────────────────
const projCard = colSide.createDiv({ cls: "calm-card" });
const projHdr = projCard.createDiv({ cls: "calm-card-hdr" });
projHdr.createDiv({ cls: "calm-card-title", text: "Active Projects" });
const projAll = projHdr.createDiv({ cls: "calm-card-link", text: "All →" });
projAll.addEventListener("click", () =>
  app.workspace.openLinkText("01 Projects/README", "Home.md", false)
);

const ACTIVE_PROJ_STATUSES = new Set(["active", "in progress", "to do", "waiting"]);
const activeProjects = dv
  .pages('"01 Projects"')
  .where(
    (p) =>
      p.file.name !== "README" &&
      ACTIVE_PROJ_STATUSES.has(String(p.status ?? "").trim().toLowerCase())
  )
  .sort((p) => p.file.mtime, "desc");

if (activeProjects.length === 0) {
  projCard.createDiv({ cls: "calm-empty", text: "No active projects." });
} else {
  const pList = projCard.createDiv({ cls: "calm-proj-list" });
  activeProjects.forEach((p) => {
    const openTasks = p.file.tasks.where(isOpenTask).array();
    const item = pList.createDiv({ cls: "calm-proj-item" });
    const top = item.createDiv({ cls: "calm-proj-top" });
    const title = top.createDiv({ cls: "calm-proj-title" });
    title.createDiv({ cls: "calm-dot" });
    title.createSpan({ text: p.file.name });
    top.createDiv({
      cls: "calm-count-pill",
      text: openTasks.length > 0 ? `${openTasks.length} open` : "active",
    });
    if (openTasks.length > 0) {
      item.createDiv({
        cls: "calm-proj-next",
        text: `Next: ${cleanTaskText(openTasks[0].text)}`,
      });
    }
    item.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Home.md", false)
    );
  });
}

// ── CARD 4 (RIGHT BOTTOM): SPACES ───────────────────────────────────────────
const spacesCard = colSide.createDiv({ cls: "calm-card" });
spacesCard.createDiv({ cls: "calm-card-hdr" }).createDiv({
  cls: "calm-card-title",
  text: "Spaces",
});
const spacesGrid = spacesCard.createDiv({ cls: "calm-spaces-grid" });

const areasCount = dv.pages('"02 Areas"').where((p) => p.file.name !== "README").length;
const dailyCount = dv.pages('"Daily"').where((p) => p.file.name !== "README").length;
const reviewsCount = reviewsPages.length;
const categoriesCount = dv.pages('"Categories"').where((p) => p.file.name !== "README").length;
const coursesCount = dv.pages('"Courses"').where((p) => p.file.name !== "README").length;
const resCount = dv
  .pages('"03 Resources"')
  .where(
    (p) =>
      p.file.name !== "README" &&
      !p.file.path.startsWith("03 Resources/Books/") &&
      !p.file.path.startsWith("03 Resources/Shows & Movies/")
  ).length;

const SPACES = [
  { name: "Projects", path: "01 Projects/README", icon: "rocket", em: "🚀", count: activeProjects.length, color: "var(--komo-green)" },
  { name: "Areas", path: "02 Areas/README", icon: "compass", em: "🧭", count: areasCount, color: "var(--komo-blue)" },
  { name: "Daily Notes", path: "Daily/README", icon: "calendar-days", em: "📅", count: dailyCount, color: "var(--komo-teal)" },
  { name: "Reviews", path: "Reviews/README", icon: "wand-sparkles", em: "✨", count: reviewsCount, color: "var(--komo-mauve)" },
  { name: "Resources", path: "03 Resources/README", icon: "library", em: "📚", count: resCount, color: "var(--komo-gold)" },
  { name: "Inbox", path: "00 Inbox/README", icon: "inbox", em: "📥", count: inboxCount, color: "var(--komo-peach)" },
  { name: "Atlas MOC", path: "Categories/Home MOC", icon: "map", em: "🗺️", count: categoriesCount, color: "var(--komo-mauve)" },
  { name: "Courses", path: "Courses/University Dashboard", icon: "graduation-cap", em: "🎓", count: coursesCount, color: "var(--komo-blue)" },
];

SPACES.forEach((sp) => {
  const tile = spacesGrid.createDiv({ cls: "calm-space-pill" });
  tile.style.setProperty("--space-color", sp.color);
  const left = tile.createDiv({ cls: "calm-space-left" });
  const ico = left.createDiv({ cls: "calm-space-ico" });
  safeIcon(ico, sp.icon, sp.em);
  left.createDiv({ cls: "calm-space-name", text: sp.name });
  tile.createDiv({ cls: "calm-space-count", text: String(sp.count) });
  tile.addEventListener("click", () =>
    app.workspace.openLinkText(sp.path, "Home.md", false)
  );
});

// ── QUIET FOOTER LINKS ──────────────────────────────────────────────────────
const footer = root.createDiv({ cls: "calm-footer-strip" });
[
  { label: "Bookshelf", path: "03 Resources/Bookshelf" },
  { label: "Cinema", path: "03 Resources/Cinema" },
  { label: "Stoic Quotes", path: "03 Resources/Stoic Quotes" },
  { label: "Health Log", path: "03 Resources/Health Metrics Log" },
  { label: "References", path: "References/README" },
  { label: "Clippings", path: "Clippings/README" },
  { label: "Bases", path: "Categories/README" },
  { label: "Archive", path: "04 Archive/README" },
  { label: "Vault Setup", path: "SETUP" },
].forEach((lnk) => {
  const el = footer.createEl("a", { cls: "calm-footer-link", text: lnk.label });
  el.addEventListener("click", (e) => {
    e.preventDefault();
    app.workspace.openLinkText(lnk.path, "Home.md", false);
  });
});
```
