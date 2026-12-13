---
type: subject-hub
course: "Teknologi"
year: "Year 1"
date: 2026-12-13
created: 2026-12-13
status: active
aliases:
  - msn26gr2
tags:
  - courses
  - course/teknologi
  - subject-hub
updated: 2026-12-13
---

# 🧭 Teknologi Hub

Course hub for **Teknologi** (`msn26gr2`, Lokale 22.15 - Teori/IT).

## ✅ Overview & Related Notes
- Area: [[Studie - Teknologi]]
- Topic MOC: [[Categories/Teknologi MOC|Teknologi MOC]]
- Project: [[Søg læreplads]]
- Corrections & Deviations: [[03 Resources/Teknologi Rettelser og Afvigelser|Teknologi Rettelser og Afvigelser]]
- Global Study Dashboard: [[Courses/University Dashboard|University Dashboard]]

## 🔔 Due for Review
```dataview
TABLE next_review AS "Due", last_reviewed AS "Last Reviewed"
FROM "Courses"
WHERE course = this.course AND typeof(date(next_review)) = "date" AND date(next_review) <= date(today)
SORT next_review ASC
```

## 📊 Note Health
```dataviewjs
const course = dv.current().course ?? "General";
const statuses = ["raw", "draft", "in progress", "reviewed", "complete"];
const pages = dv
  .pages('"Courses"')
  .where((p) => (p.course ?? "General") === course && p.status)
  .array();
const counts = Object.fromEntries(statuses.map((s) => [s, 0]));
for (const p of pages) {
  if (p.status in counts) counts[p.status]++;
}
dv.paragraph(statuses.map((s) => "**" + s + ":** " + counts[s]).join("  ·  "));
```

## 📘 Lectures
```dataview
TABLE default(created, default(date, file.ctime)) AS "Created", default(tema, "General") AS "Topic", status AS "Status"
FROM "Courses"
WHERE course = this.course AND type = "lecture"
SORT default(created, default(date, file.ctime)) DESC
```

## 💡 Concepts
```dataview
TABLE default(created, default(date, file.ctime)) AS "Created", default(tema, "General") AS "Topic", next_review AS "Next Review"
FROM "Courses"
WHERE course = this.course AND type = "concept"
SORT default(created, default(date, file.ctime)) DESC
```

## 📋 Terms & Exam Prep Guides
```dataview
TABLE default(parcial, "General") AS "Term", status AS "Status", next_review AS "Next Review"
FROM "Courses"
WHERE course = this.course AND type = "parcial-prep"
SORT default(created, default(date, file.ctime)) DESC
```

## 🧭 Year → Topics
```dataviewjs
const current = dv.current();
const targetCourse = current.course ?? "General";
const allowedTypes = new Set(["lecture", "concept", "general"]);
const getSortValue = (page) => page.created ?? page.date ?? page.file?.ctime;

const pages = dv
  .pages('"Courses"')
  .where((page) => (page.course ?? "General") === targetCourse)
  .where((page) => allowedTypes.has((page.type ?? "").toLowerCase()))
  .array();

if (pages.length === 0) {
  dv.paragraph("No course notes yet.");
} else {
  const groupMap = new Map();
  for (const page of pages) {
    const yearKey = (page.year ?? "General") || "General";
    const temaKey = (page.tema ?? "General") || "General";
    const entry = { page, yearKey, temaKey };
    if (!groupMap.has(yearKey)) groupMap.set(yearKey, []);
    groupMap.get(yearKey).push(entry);
  }
  const yearKeys = Array.from(groupMap.keys()).sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: "base" })
  );
  for (const yearKey of yearKeys) {
    dv.header(3, "Year: " + yearKey);
    const entries = groupMap.get(yearKey) ?? [];
    const temaMap = new Map();
    for (const entry of entries) {
      if (!temaMap.has(entry.temaKey)) temaMap.set(entry.temaKey, []);
      temaMap.get(entry.temaKey).push(entry);
    }
    const temaKeys = Array.from(temaMap.keys()).sort((a, b) =>
      a.localeCompare(b, undefined, { sensitivity: "base" })
    );
    for (const temaKey of temaKeys) {
      const temaEntries = (temaMap.get(temaKey) ?? []).slice().sort((a, b) =>
        dv.compare(getSortValue(a.page), getSortValue(b.page))
      );
      dv.paragraph("**" + temaKey + "**");
      dv.list(temaEntries.map((item) => item.page.file.link));
    }
  }
}
```

## ⏳ Open Tasks
```dataview
TASK FROM "Courses"
WHERE !completed AND course = this.course
SORT due ASC
```

---
Back to [[Courses/University Dashboard|University Dashboard]] · [[Categories/Teknologi MOC|Teknologi MOC]] · [[Home]]
