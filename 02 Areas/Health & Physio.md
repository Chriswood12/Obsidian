---
tags:
  - area
created: 2026-12-11
status: active
---

# Health & Physio

Ongoing physical rehabilitation, physiotherapy sessions, and weekly wearable recovery metrics.

## Focus & Rhythm

- Physiotherapy sessions (`Fys` at ProTreatment Aarhus N with Louise Krog) and follow-up exercises.
- *2026-12-13:* Cancelled Mon 14 Dec 15:30 physio with Louise Krog (confirmed by ProTreatment Aarhus N); rebook online or by email when ready.
- *2026-12-15:* LB Forsikring declined accident claim 200-55929252 (hand and finger pain assessed by GP as overuse rather than a sudden accident); contact Rasmus Andersen (33 48 58 55 or ulykkeskade@lb.dk) with questions or to appeal.
- Weekly Android Health Connect export (`Health data/Health Connect.zip`) synced automatically into [[03 Resources/Health Metrics Log|Health Metrics Log]].

## Next Actions

- [ ] Review LB Forsikring claim 200-55929252 rejection and decide whether to appeal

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

const wrap = dv.container.createDiv({ cls: "calm-hub-wrap" });

// Live 7-Day Health Snapshot pulled from 03 Resources/Health Metrics Log.md
const logFile = app.vault.getAbstractFileByPath("03 Resources/Health Metrics Log.md");
if (logFile) {
  try {
    const text = await app.vault.cachedRead(logFile);
    const snapMatch = text.match(/###\s+Current 7-Day Snapshot[^\n]*\n([\s\S]*?)(?=\n###|$)/i);
    const syncMatch = text.match(/\*Last synced[^*]+\*\*([^*]+)\*\*/i);
    if (snapMatch) {
      const card = wrap.createDiv({ cls: "calm-hub-card" });
      const hdr = card.createDiv({ cls: "calm-hub-card-hdr" });
      const title = hdr.createEl("a", { cls: "calm-hub-title", text: "Latest 7-Day Snapshot" });
      title.addEventListener("click", (e) => {
        e.preventDefault();
        app.workspace.openLinkText("03 Resources/Health Metrics Log", "02 Areas/Health & Physio.md", false);
      });
      if (syncMatch) {
        hdr.createSpan({ cls: "calm-pill", text: `Synced ${syncMatch[1].trim()}` });
      }
      const list = card.createDiv({ cls: "calm-hub-list" });
      const bullets = snapMatch[1]
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter((l) => l.startsWith("- "));
      bullets.slice(0, 6).forEach((b) => {
        const clean = b.slice(2).replace(/\*\*/g, "").replace(/`/g, "");
        const parts = clean.split(":");
        const row = list.createDiv({ cls: "calm-hub-list-row" });
        const main = row.createDiv({ cls: "calm-hub-list-main" });
        main.createDiv({ cls: "calm-hub-list-name", text: parts[0]?.trim() || clean });
        if (parts.length > 1) {
          main.createDiv({ cls: "calm-hub-list-sub", text: parts.slice(1).join(":").trim() });
        }
        row.addEventListener("click", () =>
          app.workspace.openLinkText("03 Resources/Health Metrics Log", "02 Areas/Health & Physio.md", false)
        );
      });
    }
  } catch (_) {}
}
```

## Related

- Metrics Log: [[03 Resources/Health Metrics Log|Health Metrics Log]]
- Reviews: [[Reviews/README|Reviews]]

---
Back to [[Home]] · [[02 Areas/README|Areas]]
