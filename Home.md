---
tags:
  - dashboard
created: 2026-12-11
status: active
cssclasses:
  - dashboard-layout
---

```dataviewjs
// ── KOMOREBI STOIC LAUNCHPAD: FIT CSS AUTO-LOADER + HERO + STOIC QUOTE ─────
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

const root = dv.container.createDiv({ cls: "komo-hero-wrap" });
const hero = root.createDiv({ cls: "komo-hero" });

// 1. Brand (left)
const brand = hero.createDiv();
brand.createDiv({ cls: "komo-brand-title", text: "SECOND BRAIN" });
brand.createDiv({
  cls: "komo-brand-sub",
  text: "clarity · discipline · curiosity",
});

// 2. Live Clock (center)
const clockBox = hero.createDiv({ cls: "komo-clock-box" });
const timeEl = clockBox.createDiv({ cls: "komo-time" });
const dateEl = clockBox.createDiv({ cls: "komo-date" });

function updateClock() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  timeEl.textContent = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
  dateEl.textContent = now.toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
if (window.__komoClock) clearInterval(window.__komoClock);
updateClock();
window.__komoClock = setInterval(updateClock, 1000);

// 3. Greeting, Weather & Vault Pills (right)
const rightBox = hero.createDiv({ cls: "komo-hero-right" });
const greetRow = rightBox.createDiv({ cls: "komo-greet-row" });

const hour = new Date().getHours();
const greetingText =
  hour < 5
    ? "Late night focus, Chris"
    : hour < 12
      ? "Good morning, Chris"
      : hour < 18
        ? "Good afternoon, Chris"
        : "Good evening, Chris";
greetRow.createDiv({ cls: "komo-greeting", text: greetingText });

const weatherPill = greetRow.createDiv({
  cls: "komo-weather-pill",
  text: "Aarhus · Loading…",
});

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
    const cachedRaw = localStorage.getItem(CACHE_KEY);
    if (cachedRaw) {
      const cached = JSON.parse(cachedRaw);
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
      localStorage.setItem(
        CACHE_KEY,
        JSON.stringify({ ts: Date.now(), temp, code })
      );
      weatherPill.textContent = `Aarhus · ${weatherLabel(code)} ${Math.round(temp)}°C`;
    } else {
      weatherPill.textContent = "Aarhus · Unavailable";
    }
  } catch (_) {
    weatherPill.textContent = "Aarhus · Offline";
  }
}
void loadWeather();

// Vault Stats
const allPages = dv.pages().where((p) => !p.file.path.startsWith("Templates/"));
const allTasks = allPages.file.tasks;
const openTasksCount = allTasks.where((t) => !t.completed).length;
const doneTasksCount = allTasks.where((t) => t.completed).length;
const booksCount = dv
  .pages('"03 Resources/Books"')
  .where((p) => p.file.name !== "README").length;

const statsRow = rightBox.createDiv({ cls: "komo-stats-row" });
[
  { num: allPages.length, lbl: "notes" },
  { num: openTasksCount, lbl: "open" },
  { num: doneTasksCount, lbl: "done" },
  { num: booksCount, lbl: "books" },
].forEach((item) => {
  const pill = statsRow.createDiv({ cls: "komo-stat-pill" });
  pill.createSpan({ cls: "komo-stat-num", text: String(item.num) });
  pill.createSpan({ cls: "komo-stat-lbl", text: item.lbl });
});

root.createDiv({ cls: "komo-divider" });

// 4. Daily Stoic Quote Card (reads live from 03 Resources/Stoic Quotes.md)
const fallbackQuotes = [
  {
    text: "You have power over your mind — not outside events. Realize this, and you will find strength.",
    author: "Marcus Aurelius",
    linkPath: "03 Resources/Books/Meditations",
    linkLabel: "Meditations",
  },
  {
    text: "We suffer more often in imagination than in reality.",
    author: "Seneca",
    linkPath: "03 Resources/Books/Letters on Ethics",
    linkLabel: "Letters on Ethics",
  },
  {
    text: "Some things are in our control and others not.",
    author: "Epictetus",
    linkPath: "03 Resources/Books/Enchiridion",
    linkLabel: "Enchiridion",
  },
  {
    text: "It's not what happens to you, but how you react to it that matters.",
    author: "Epictetus",
    linkPath: "03 Resources/Books/Discourses",
    linkLabel: "Discourses",
  },
];

let quotes = [];
const quoteFile = app.vault.getAbstractFileByPath("03 Resources/Stoic Quotes.md");
if (quoteFile) {
  try {
    const content = await app.vault.cachedRead(quoteFile);
    const rx = /^-\s+"([^"]+)"\s+[—-]\s+([^(\n]+?)(?:\s+\(\[\[([^|\]]+)(?:\|([^\]]+))?\]\]\))?\s*$/;
    for (const line of content.split(/\r?\n/)) {
      const m = line.trim().match(rx);
      if (m) {
        quotes.push({
          text: m[1].trim(),
          author: m[2].trim(),
          linkPath: m[3] ? m[3].trim() : null,
          linkLabel: m[4] ? m[4].trim() : m[3] ? m[3].split("/").pop() : null,
        });
      }
    }
  } catch (_) {}
}
if (quotes.length === 0) quotes = fallbackQuotes;

const todayKey = new Date().toISOString().slice(0, 10);
let dayHash = 0;
for (let i = 0; i < todayKey.length; i++) {
  dayHash = (dayHash * 31 + todayKey.charCodeAt(i)) >>> 0;
}
let activeQuoteIdx = dayHash % quotes.length;

const quoteCard = root.createDiv({ cls: "komo-quote-card" });
const qLeft = quoteCard.createDiv({ cls: "komo-quote-left" });
qLeft.createDiv({ cls: "komo-quote-mark", text: "“" });
const qBody = qLeft.createDiv();
const qTextEl = qBody.createDiv({ cls: "komo-quote-text" });
const qMetaEl = qBody.createDiv({ cls: "komo-quote-meta" });

function renderQuote(idx) {
  const q = quotes[idx % quotes.length];
  qTextEl.textContent = q.text;
  qMetaEl.empty();
  qMetaEl.createSpan({ text: `— ${q.author}` });
  if (q.linkPath) {
    qMetaEl.createSpan({ text: "·" });
    const srcLink = qMetaEl.createEl("a", {
      cls: "komo-quote-link",
      text: q.linkLabel || q.linkPath,
    });
    srcLink.addEventListener("click", (e) => {
      e.preventDefault();
      app.workspace.openLinkText(q.linkPath, "Home.md", false);
    });
  }
}
renderQuote(activeQuoteIdx);

const qActions = quoteCard.createDiv({ cls: "komo-quote-actions" });
const shuffleBtn = qActions.createEl("button", {
  cls: "komo-btn-pill",
  text: "🎲 Shuffle",
});
shuffleBtn.addEventListener("click", () => {
  if (quotes.length > 1) {
    let next = Math.floor(Math.random() * quotes.length);
    if (next === activeQuoteIdx) next = (activeQuoteIdx + 1) % quotes.length;
    activeQuoteIdx = next;
  }
  renderQuote(activeQuoteIdx);
});

const allQuotesBtn = qActions.createEl("button", {
  cls: "komo-btn-pill",
  text: "📜 All Quotes",
});
allQuotesBtn.addEventListener("click", () => {
  app.workspace.openLinkText("03 Resources/Stoic Quotes", "Home.md", false);
});
```

```dataviewjs
// ── KOMOREBI STOIC LAUNCHPAD: MAIN 3-COLUMN BENTO GRID ──────────────────────
const bento = dv.container.createDiv({ cls: "komo-bento" });
const colLeft = bento.createDiv({ cls: "komo-col komo-col-left" });
const colCenter = bento.createDiv({ cls: "komo-col komo-col-center" });
const colRight = bento.createDiv({ cls: "komo-col komo-col-right" });

const pad2 = (n) => String(n).padStart(2, "0");
function localDateISO(d = new Date()) {
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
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

// ════════════════════════════════════════════════════════════════════════════
// LEFT COLUMN: POMODORO TIMER + QUICK LAUNCH + FOCUS MANTRA
// ════════════════════════════════════════════════════════════════════════════

// 1. Pomodoro Focus Timer
const pomoCard = colLeft.createDiv({ cls: "komo-card" });
const pomoHdr = pomoCard.createDiv({ cls: "komo-card-hdr" });
pomoHdr.createDiv({ cls: "komo-card-title", text: "Pomodoro Focus" });

const MODES = {
  focus: { label: "Focus", secs: 25 * 60, isBreak: false },
  short: { label: "Break", secs: 5 * 60, isBreak: true },
  long: { label: "Long", secs: 15 * 60, isBreak: true },
};
const POMO_KEY = "komo-pomo-v1";
const todayStr = localDateISO();

function loadPomo() {
  let state = {
    mode: "focus",
    remaining: MODES.focus.secs,
    running: false,
    endTime: null,
    date: todayStr,
    sessions: 0,
  };
  try {
    const raw = localStorage.getItem(POMO_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      state = { ...state, ...parsed };
      if (state.date !== todayStr) {
        state.date = todayStr;
        state.sessions = 0;
      }
      if (!MODES[state.mode]) state.mode = "focus";
    }
  } catch (_) {}
  return state;
}

function savePomo(state) {
  try {
    localStorage.setItem(POMO_KEY, JSON.stringify(state));
  } catch (_) {}
}

function playBell() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(528, ctx.currentTime);
    gain.gain.setValueAtTime(0.001, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + 0.04);
    gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 1.1);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 1.15);
  } catch (_) {}
}

let pomo = loadPomo();
const pomoWrap = pomoCard.createDiv({ cls: "komo-pomo" });

const modesRow = pomoWrap.createDiv({ cls: "komo-pomo-modes" });
const modeBtns = {};
Object.entries(MODES).forEach(([key, cfg]) => {
  const btn = modesRow.createDiv({ cls: "komo-pomo-mode", text: cfg.label });
  btn.addEventListener("click", () => {
    pomo.mode = key;
    pomo.running = false;
    pomo.endTime = null;
    pomo.remaining = cfg.secs;
    savePomo(pomo);
    renderPomo();
  });
  modeBtns[key] = btn;
});

const ringWrap = pomoWrap.createDiv({ cls: "komo-pomo-ring-wrap" });
const svgNS = "http://www.w3.org/2000/svg";
const svgEl = document.createElementNS(svgNS, "svg");
svgEl.setAttribute("class", "komo-pomo-svg");
svgEl.setAttribute("width", "148");
svgEl.setAttribute("height", "148");
svgEl.setAttribute("viewBox", "0 0 120 120");
const trackEl = document.createElementNS(svgNS, "circle");
trackEl.setAttribute("class", "komo-pomo-track");
trackEl.setAttribute("fill", "none");
trackEl.setAttribute("cx", "60");
trackEl.setAttribute("cy", "60");
trackEl.setAttribute("r", "52");
const progEl = document.createElementNS(svgNS, "circle");
progEl.setAttribute("class", "komo-pomo-progress");
progEl.setAttribute("fill", "none");
progEl.setAttribute("cx", "60");
progEl.setAttribute("cy", "60");
progEl.setAttribute("r", "52");
const CIRC = 2 * Math.PI * 52;
progEl.setAttribute("stroke-dasharray", CIRC.toFixed(2));
svgEl.appendChild(trackEl);
svgEl.appendChild(progEl);
ringWrap.appendChild(svgEl);

const pomoCenter = ringWrap.createDiv({ cls: "komo-pomo-center" });
const pomoClockEl = pomoCenter.createDiv({ cls: "komo-pomo-clock" });
const pomoStatusEl = pomoCenter.createDiv({ cls: "komo-pomo-status" });

const ctrlRow = pomoWrap.createDiv({ cls: "komo-pomo-controls" });
const startBtn = ctrlRow.createEl("button", {
  cls: "komo-pomo-btn is-primary",
  text: "Start",
});
const resetBtn = ctrlRow.createEl("button", {
  cls: "komo-pomo-btn",
  text: "Reset",
});
const sessionsEl = pomoWrap.createDiv({ cls: "komo-pomo-sessions" });

function finishPomoSession() {
  const wasFocus = pomo.mode === "focus";
  pomo.running = false;
  pomo.endTime = null;
  if (wasFocus) {
    pomo.sessions += 1;
    pomo.mode = "short";
    pomo.remaining = MODES.short.secs;
    showNotice("🍅 Focus block finished! Take a 5-minute break.");
  } else {
    pomo.mode = "focus";
    pomo.remaining = MODES.focus.secs;
    showNotice("⚡ Break complete! Ready for the next focus block.");
  }
  playBell();
  savePomo(pomo);
}

function renderPomo() {
  const cfg = MODES[pomo.mode];
  if (pomo.running && pomo.endTime) {
    const left = Math.ceil((pomo.endTime - Date.now()) / 1000);
    if (left <= 0) {
      finishPomoSession();
    } else {
      pomo.remaining = left;
    }
  }
  const activeCfg = MODES[pomo.mode];
  pomoWrap.classList.toggle("is-break", activeCfg.isBreak);
  Object.entries(modeBtns).forEach(([k, btn]) =>
    btn.classList.toggle("is-active", k === pomo.mode)
  );
  const mins = Math.floor(pomo.remaining / 60);
  const secs = pomo.remaining % 60;
  pomoClockEl.textContent = `${pad2(mins)}:${pad2(secs)}`;
  pomoStatusEl.textContent = pomo.running
    ? activeCfg.isBreak
      ? "Resting"
      : "Focusing"
    : "Ready";
  startBtn.textContent = pomo.running ? "Pause" : "Start";
  const pct = Math.max(0, Math.min(1, pomo.remaining / activeCfg.secs));
  progEl.setAttribute("stroke-dashoffset", String(CIRC * (1 - pct)));
  const dots = pomo.sessions > 0 ? "🍅".repeat(Math.min(pomo.sessions, 8)) : "—";
  sessionsEl.textContent = `Today: ${pomo.sessions} ${pomo.sessions === 1 ? "session" : "sessions"} ${pomo.sessions > 0 ? dots : ""}`;
}

startBtn.addEventListener("click", () => {
  if (pomo.running) {
    if (pomo.endTime) {
      pomo.remaining = Math.max(1, Math.ceil((pomo.endTime - Date.now()) / 1000));
    }
    pomo.running = false;
    pomo.endTime = null;
  } else {
    pomo.running = true;
    pomo.endTime = Date.now() + pomo.remaining * 1000;
  }
  savePomo(pomo);
  renderPomo();
});

resetBtn.addEventListener("click", () => {
  pomo.running = false;
  pomo.endTime = null;
  pomo.remaining = MODES[pomo.mode].secs;
  savePomo(pomo);
  renderPomo();
});

if (window.__komoPomo) clearInterval(window.__komoPomo);
renderPomo();
window.__komoPomo = setInterval(() => {
  if (pomo.running) renderPomo();
}, 500);

// 2. Quick Launch System Bar
const sysCard = colLeft.createDiv({ cls: "komo-card" });
sysCard.createDiv({ cls: "komo-card-hdr" }).createDiv({
  cls: "komo-card-title",
  text: "Quick Launch",
});
const actGrid = sysCard.createDiv({ cls: "komo-actions-grid" });

const QUICK_ACTIONS = [
  {
    icon: "calendar",
    em: "📅",
    lbl: "Today",
    run: async () => {
      if (app.commands.commands["daily-notes"]) {
        app.commands.executeCommandById("daily-notes");
        return;
      }
      const path = `Daily/${localDateISO()}.md`;
      const existing = app.vault.getAbstractFileByPath(path);
      if (!existing) {
        await app.vault.create(
          path,
          `---\ntags:\n  - daily\ncreated: ${localDateISO()}\nstatus: active\n---\n\n# ${localDateISO()}\n\n## Top Priorities\n\n- [ ] \n\n## Notes & Quick Capture\n\n- \n`
        );
      }
      app.workspace.openLinkText(path, "Home.md", false);
    },
  },
  {
    icon: "inbox",
    em: "📥",
    lbl: "Quick Inbox",
    run: async () => {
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
    },
  },
  {
    icon: "film",
    em: "🎬",
    lbl: "Add Media",
    run: () => {
      const cmds = app.commands.commands || {};
      const mediaCmd =
        cmds["obsidian-media-db-plugin:open-media-db-search-modal"]
          ? "obsidian-media-db-plugin:open-media-db-search-modal"
          : Object.keys(cmds).find(
              (id) => id.includes("media-db") && id.includes("search")
            );
      if (mediaCmd) app.commands.executeCommandById(mediaCmd);
      else app.commands.executeCommandById("command-palette:open");
    },
  },
  {
    icon: "search",
    em: "🔍",
    lbl: "Search",
    run: () => app.commands.executeCommandById("global-search:open"),
  },
  {
    icon: "share-2",
    em: "🕸️",
    lbl: "Graph",
    run: () => app.commands.executeCommandById("graph:open"),
  },
  {
    icon: "terminal",
    em: "⌘",
    lbl: "Commands",
    run: () => app.commands.executeCommandById("command-palette:open"),
  },
];

QUICK_ACTIONS.forEach((a) => {
  const btn = actGrid.createDiv({ cls: "komo-act-btn" });
  const ico = btn.createDiv({ cls: "komo-act-icon" });
  safeIcon(ico, a.icon, a.em);
  btn.createDiv({ cls: "komo-act-lbl", text: a.lbl });
  btn.addEventListener("click", () => void a.run());
});

// 3. Daily Focus Mantra
const mantraCard = colLeft.createDiv({ cls: "komo-card" });
mantraCard.createDiv({ cls: "komo-card-hdr" }).createDiv({
  cls: "komo-card-title",
  text: "Today's Focus",
});
const MANTRA_KEY = "komo-focus-mantra";
const mantraEl = mantraCard.createEl("div", {
  cls: "komo-mantra-box",
  attr: { contenteditable: "true", spellcheck: "false" },
});
mantraEl.textContent =
  localStorage.getItem(MANTRA_KEY) || "Control what you can. Let the rest go.";
mantraEl.addEventListener("blur", () => {
  const val = mantraEl.textContent.trim();
  if (val) localStorage.setItem(MANTRA_KEY, val);
});

// ════════════════════════════════════════════════════════════════════════════
// CENTER COLUMN: LAUNCHPAD HUBS + NOW READING/WATCHING + STREAK HEATMAP
// ════════════════════════════════════════════════════════════════════════════

// 1. Launchpad Hubs (2x4 Grid)
const hubsCard = colCenter.createDiv({ cls: "komo-card" });
hubsCard.createDiv({ cls: "komo-card-hdr" }).createDiv({
  cls: "komo-card-title",
  text: "Launchpad",
});
const hubsGrid = hubsCard.createDiv({ cls: "komo-hubs-grid" });

const booksAll = dv.pages('"03 Resources/Books"').where((p) => p.file.name !== "README");
const mediaAll = dv
  .pages('"03 Resources/Shows & Movies"')
  .where((p) => p.file.name !== "README");
const activeProjectsAll = dv
  .pages('"01 Projects"')
  .where((p) => p.file.name !== "README" && p.status === "active");
const inboxAll = dv.pages('"00 Inbox"').where((p) => p.file.name !== "README");
const dailyAll = dv.pages('"Daily"').where((p) => p.file.name !== "README");
const reviewsAll = dv.pages('"Reviews"').where((p) => p.file.name !== "README");
const areasAll = dv.pages('"02 Areas"').where((p) => p.file.name !== "README");

let stoicQuoteCount = 33;
try {
  const qFile = app.vault.getAbstractFileByPath("03 Resources/Stoic Quotes.md");
  if (qFile) {
    const qText = await app.vault.cachedRead(qFile);
    const matches = qText.match(/^-\s+"[^"]+"/gm);
    if (matches && matches.length > 0) stoicQuoteCount = matches.length;
  }
} catch (_) {}

const HUBS = [
  {
    name: "Bookshelf",
    sub: "3D hardcover shelf",
    path: "03 Resources/Bookshelf",
    icon: "book-open",
    em: "📚",
    color: "var(--komo-gold)",
    count: booksAll.length,
  },
  {
    name: "Cinema",
    sub: "35mm film strip wall",
    path: "03 Resources/Cinema",
    icon: "clapperboard",
    em: "🎬",
    color: "var(--komo-pink)",
    count: mediaAll.length,
  },
  {
    name: "Stoic Quotes",
    sub: "commonplace wisdom",
    path: "03 Resources/Stoic Quotes",
    icon: "scroll-text",
    em: "🏛️",
    color: "var(--komo-mauve)",
    count: stoicQuoteCount,
  },
  {
    name: "Projects",
    sub: "active efforts",
    path: "01 Projects/README",
    icon: "rocket",
    em: "🚀",
    color: "var(--komo-green)",
    count: activeProjectsAll.length,
  },
  {
    name: "Inbox",
    sub: "quick capture triage",
    path: "00 Inbox/README",
    icon: "inbox",
    em: "📥",
    color: "var(--komo-peach)",
    count: inboxAll.length,
  },
  {
    name: "Daily Notes",
    sub: "briefings & logs",
    path: "Daily/README",
    icon: "calendar-days",
    em: "📅",
    color: "var(--komo-blue)",
    count: dailyAll.length,
  },
  {
    name: "Reviews",
    sub: "AI triage & weekly",
    path: "Reviews/README",
    icon: "wand-sparkles",
    em: "✨",
    color: "var(--komo-teal)",
    count: reviewsAll.length,
  },
  {
    name: "Areas",
    sub: "ongoing routines",
    path: "02 Areas/README",
    icon: "compass",
    em: "🧭",
    color: "var(--komo-blue)",
    count: areasAll.length,
  },
];

HUBS.forEach((h) => {
  const tile = hubsGrid.createDiv({ cls: "komo-hub-tile" });
  tile.style.setProperty("--hub-color", h.color);
  const top = tile.createDiv({ cls: "komo-hub-top" });
  const ico = top.createDiv({ cls: "komo-hub-icon" });
  safeIcon(ico, h.icon, h.em);
  top.createDiv({ cls: "komo-hub-count", text: String(h.count) });
  const textBox = tile.createDiv();
  textBox.createDiv({ cls: "komo-hub-name", text: h.name });
  textBox.createDiv({ cls: "komo-hub-sub", text: h.sub });
  tile.addEventListener("click", () => {
    app.workspace.openLinkText(h.path, "Home.md", false);
  });
});

// 2. Now Reading & Watching Cover Strip
const shelfCard = colCenter.createDiv({ cls: "komo-card" });
const shelfHdr = shelfCard.createDiv({ cls: "komo-card-hdr" });
shelfHdr.createDiv({ cls: "komo-card-title", text: "Now Reading & Watching" });
const shelfLink = shelfHdr.createDiv({
  cls: "komo-card-sublink",
  text: "Open Bookshelf →",
});
shelfLink.addEventListener("click", () => {
  app.workspace.openLinkText("03 Resources/Bookshelf", "Home.md", false);
});

function resolveCoverUrl(rawCover) {
  if (!rawCover) return null;
  let val = String(rawCover).trim();
  if (val.startsWith("[[") && val.endsWith("]]")) {
    val = val.slice(2, -2).split("|")[0].trim();
  }
  if (/^https?:\/\//i.test(val)) return val;
  const tfile = app.metadataCache.getFirstLinkpathDest(val, "Home.md");
  if (tfile) return app.vault.getResourcePath(tfile);
  return null;
}

const combinedMedia = [...booksAll.array(), ...mediaAll.array()];
const activeMedia = combinedMedia.filter(
  (p) => p.status === "reading" || p.status === "watching"
);
const remainingMedia = combinedMedia.filter(
  (p) => p.status !== "reading" && p.status !== "watching"
);
const shelfItems = [...activeMedia, ...remainingMedia].slice(0, 4);

if (shelfItems.length === 0) {
  shelfCard.createDiv({
    cls: "komo-empty",
    text: "Add books or shows in 03 Resources to see covers here.",
  });
} else {
  const shelfRow = shelfCard.createDiv({ cls: "komo-shelf-row" });
  shelfItems.forEach((item) => {
    const card = shelfRow.createDiv({ cls: "komo-shelf-item" });
    const coverBox = card.createDiv({ cls: "komo-book-cover" });
    const badgeTxt = item.status || (item.media_type === "book" ? "book" : "media");
    coverBox.createDiv({ cls: "komo-shelf-badge", text: String(badgeTxt) });
    const coverSrc = resolveCoverUrl(item.cover || item.image);
    if (coverSrc) {
      coverBox.createEl("img", {
        attr: { src: coverSrc, alt: item.file.name, loading: "lazy" },
      });
    } else {
      coverBox.createDiv({ cls: "komo-book-fallback", text: item.file.name });
    }
    card.createDiv({ cls: "komo-shelf-title", text: item.file.name });
    const sub = item.author || item.creator || item.director || item.media_type || "";
    card.createDiv({ cls: "komo-shelf-author", text: String(sub) });
    card.addEventListener("click", () => {
      app.workspace.openLinkText(item.file.path, "Home.md", false);
    });
  });
}

// 3. 16-Week Activity & Task Streak Heatmap
const hmCard = colCenter.createDiv({ cls: "komo-card" });
const hmHdr = hmCard.createDiv({ cls: "komo-card-hdr" });
hmHdr.createDiv({ cls: "komo-card-title", text: "16-Week Activity & Streak" });
const streakBadge = hmHdr.createDiv({ cls: "komo-card-sublink" });

const activityMap = Object.create(null);
const addAct = (iso, pts) => {
  if (!iso || typeof iso !== "string") return;
  const key = iso.slice(0, 10);
  if (/^\d{4}-\d{2}-\d{2}$/.test(key)) {
    activityMap[key] = (activityMap[key] || 0) + pts;
  }
};

dailyAll.forEach((p) => {
  if (/^\d{4}-\d{2}-\d{2}$/.test(p.file.name)) {
    addAct(p.file.name, 2);
    const doneToday = p.file.tasks.where((t) => t.completed).length;
    if (doneToday > 0) addAct(p.file.name, doneToday);
  }
});

const allPages = dv.pages().where((p) => !p.file.path.startsWith("Templates/"));
allPages.forEach((p) => {
  if (p.file.folder !== "Daily" && p.created) {
    const cStr =
      typeof p.created === "string"
        ? p.created
        : p.created?.toISODate
          ? p.created.toISODate()
          : "";
    addAct(cStr, 1);
  }
  p.file.tasks.where((t) => t.completed && t.completion).forEach((t) => {
    const dStr = t.completion?.toISODate ? t.completion.toISODate() : String(t.completion);
    addAct(dStr, 1);
  });
});

// Align 16-week grid to Monday -> Sunday ending on current week
const nowDate = new Date();
nowDate.setHours(0, 0, 0, 0);
const jsDay = (nowDate.getDay() + 6) % 7; // Mon=0..Sun=6
const endSunday = new Date(nowDate);
endSunday.setDate(nowDate.getDate() + (6 - jsDay));
const totalDays = 16 * 7;
const startMonday = new Date(endSunday);
startMonday.setDate(endSunday.getDate() - totalDays + 1);

const hmWrap = hmCard.createDiv({ cls: "komo-heatmap-wrap" });
const hmGrid = hmWrap.createDiv({ cls: "komo-heatmap-grid" });

for (let i = 0; i < totalDays; i++) {
  const d = new Date(startMonday);
  d.setDate(startMonday.getDate() + i);
  const iso = localDateISO(d);
  const isFuture = d > nowDate;
  const pts = isFuture ? 0 : activityMap[iso] || 0;
  const lvl =
    pts === 0 ? 0 : pts === 1 ? 1 : pts <= 3 ? 2 : pts <= 5 ? 3 : 4;
  const cell = hmGrid.createDiv({
    cls: `komo-hm-cell lvl-${lvl}${iso === todayStr ? " is-today" : ""}`,
    attr: {
      title: isFuture
        ? iso
        : `${iso} · ${pts} ${pts === 1 ? "activity point" : "activity points"}`,
    },
  });
  if (!isFuture) {
    cell.addEventListener("click", () => {
      const target = `Daily/${iso}.md`;
      if (app.vault.getAbstractFileByPath(target)) {
        app.workspace.openLinkText(target, "Home.md", false);
      } else {
        showNotice(`No daily note yet for ${iso}`);
      }
    });
  }
}

// Calculate current streak backwards from today (or yesterday if today is empty)
let streak = 0;
const cursor = new Date(nowDate);
if (!(activityMap[localDateISO(cursor)] > 0)) {
  cursor.setDate(cursor.getDate() - 1);
}
while (activityMap[localDateISO(cursor)] > 0) {
  streak += 1;
  cursor.setDate(cursor.getDate() - 1);
}
streakBadge.textContent = `🔥 ${streak}-day streak`;

const hmFooter = hmWrap.createDiv({ cls: "komo-hm-footer" });
hmFooter.createSpan({ text: "Click any active square to open that day's note" });
const legend = hmFooter.createDiv({ cls: "komo-hm-legend" });
legend.createSpan({ text: "Less" });
[0, 1, 2, 3, 4].forEach((lvl) =>
  legend.createDiv({ cls: `komo-hm-cell lvl-${lvl}` })
);
legend.createSpan({ text: "More" });

// ════════════════════════════════════════════════════════════════════════════
// RIGHT COLUMN: ACTIVE PROJECTS + RECENT INBOX + DAILY & REVIEWS
// ════════════════════════════════════════════════════════════════════════════

// 1. Active Projects
const projCard = colRight.createDiv({ cls: "komo-card" });
const projHdr = projCard.createDiv({ cls: "komo-card-hdr" });
projHdr.createDiv({ cls: "komo-card-title", text: "Active Projects" });
const projAllLink = projHdr.createDiv({ cls: "komo-card-sublink", text: "All →" });
projAllLink.addEventListener("click", () =>
  app.workspace.openLinkText("01 Projects/README", "Home.md", false)
);

const projects = activeProjectsAll.sort((p) => p.file.mtime, "desc");
if (projects.length === 0) {
  projCard.createDiv({ cls: "komo-empty", text: "No active projects." });
} else {
  const list = projCard.createDiv({ cls: "komo-list" });
  projects.forEach((p) => {
    const row = list.createDiv({ cls: "komo-list-row" });
    const main = row.createDiv({ cls: "komo-list-main" });
    const dot = main.createDiv({ cls: "komo-dot" });
    dot.style.background = "var(--komo-green)";
    main.createDiv({ cls: "komo-list-name", text: p.file.name });
    const openN = p.file.tasks.where((t) => !t.completed).length;
    row.createDiv({
      cls: "komo-list-meta",
      text: openN > 0 ? `${openN} open` : "active",
    });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Home.md", false)
    );
  });
}

// 2. Recent Inbox
const inboxCard = colRight.createDiv({ cls: "komo-card" });
const inboxHdr = inboxCard.createDiv({ cls: "komo-card-hdr" });
inboxHdr.createDiv({ cls: "komo-card-title", text: "Recent Inbox" });
const inboxAllLink = inboxHdr.createDiv({ cls: "komo-card-sublink", text: "Open →" });
inboxAllLink.addEventListener("click", () =>
  app.workspace.openLinkText("00 Inbox/README", "Home.md", false)
);

const inboxNotes = inboxAll.sort((p) => p.file.mtime, "desc").slice(0, 5);
if (inboxNotes.length === 0) {
  inboxCard.createDiv({ cls: "komo-empty", text: "Inbox zero." });
} else {
  const list = inboxCard.createDiv({ cls: "komo-list" });
  inboxNotes.forEach((p) => {
    const row = list.createDiv({ cls: "komo-list-row" });
    const main = row.createDiv({ cls: "komo-list-main" });
    const dot = main.createDiv({ cls: "komo-dot" });
    dot.style.background = "var(--komo-peach)";
    main.createDiv({ cls: "komo-list-name", text: p.file.name });
    row.createDiv({
      cls: "komo-list-meta",
      text: p.file.mtime?.toFormat ? p.file.mtime.toFormat("MM-dd") : "",
    });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Home.md", false)
    );
  });
}

// 3. Recent Daily & Reviews
const logCard = colRight.createDiv({ cls: "komo-card" });
const logHdr = logCard.createDiv({ cls: "komo-card-hdr" });
logHdr.createDiv({ cls: "komo-card-title", text: "Daily & Reviews" });
const revLink = logHdr.createDiv({ cls: "komo-card-sublink", text: "Reviews →" });
revLink.addEventListener("click", () =>
  app.workspace.openLinkText("Reviews/README", "Home.md", false)
);

const recentDaily = dailyAll.sort((p) => p.file.name, "desc").slice(0, 4).array();
const recentReviews = reviewsAll.sort((p) => p.file.mtime, "desc").slice(0, 3).array();
const logItems = [
  ...recentDaily.map((p) => ({ p, color: "var(--komo-blue)", tag: "daily" })),
  ...recentReviews.map((p) => ({ p, color: "var(--komo-mauve)", tag: "review" })),
];

if (logItems.length === 0) {
  logCard.createDiv({ cls: "komo-empty", text: "No daily notes or reviews yet." });
} else {
  const list = logCard.createDiv({ cls: "komo-list" });
  logItems.forEach(({ p, color, tag }) => {
    const row = list.createDiv({ cls: "komo-list-row" });
    const main = row.createDiv({ cls: "komo-list-main" });
    const dot = main.createDiv({ cls: "komo-dot" });
    dot.style.background = color;
    main.createDiv({ cls: "komo-list-name", text: p.file.name });
    row.createDiv({ cls: "komo-list-meta", text: tag });
    row.addEventListener("click", () =>
      app.workspace.openLinkText(p.file.path, "Home.md", false)
    );
  });
}
```

<div class="komo-section-heading">Upcoming &amp; Due Tasks</div>

```tasks
not done
has due date
path does not include Templates
path does not include 04 Archive
sort by due
limit 20
```

<div class="komo-section-heading">Other Open Tasks Across Your Vault</div>

```tasks
not done
no due date
path does not include Templates
path does not include 04 Archive
group by filename
hide backlink
limit 15
```

<div class="komo-footer-links">

[[00 Inbox/README|Inbox]] · [[01 Projects/README|Projects]] · [[02 Areas/README|Areas]] · [[03 Resources/Bookshelf|Bookshelf]] · [[03 Resources/Cinema|Cinema]] · [[03 Resources/Stoic Quotes|Stoic Quotes]] · [[Daily/README|Daily]] · [[Reviews/README|Reviews]] · [[SETUP|Vault Setup]]

</div>
