---
tags:
  - dashboards
  - courses
type: university-dashboard
date: 2026-12-13
created: 2026-12-13
status: complete
aliases: []
---

# 🏛️ University Dashboard

> [!tip] Quick Actions
> - Browse native tables in [[Categories/Courses & Tasks.base|Courses & Tasks Base]] or jump to [[Categories/Home MOC|Home MOC]]
> - Active course hub: [[Courses/Year 1/Teknologi/Teknologi Hub|Teknologi Hub]] (`msn26gr2`)

## 🔔 Review Queue
*Study notes due for spaced-repetition review — tackle these before new notes.*
```dataview
TABLE next_review AS "Due", course AS "Course", type AS "Type", last_reviewed AS "Last Reviewed"
FROM "Courses"
WHERE typeof(date(next_review)) = "date" AND date(next_review) <= date(today)
SORT next_review ASC
```

## 📊 Status by Course
```dataviewjs
const allowedTypes = new Set(["lecture", "concept", "general"]);
const statuses = ["raw", "draft", "in progress", "reviewed", "complete"];
const pages = dv
  .pages('"Courses"')
  .where((p) => allowedTypes.has((p.type ?? "").toLowerCase()) && p.course)
  .array();

const courseMap = new Map();
for (const p of pages) {
  const course = p.course;
  if (!courseMap.has(course)) {
    courseMap.set(course, Object.fromEntries(statuses.map((s) => [s, 0])));
  }
  const s = p.status;
  if (s && courseMap.get(course)[s] !== undefined) {
    courseMap.get(course)[s]++;
  }
}

const rows = Array.from(courseMap.entries())
  .sort(([a], [b]) => a.localeCompare(b))
  .map(([course, counts]) => [course, ...statuses.map((s) => counts[s])]);

dv.table(["Course", ...statuses], rows);
```

## ⏳ Open Tasks
```dataview
TASK FROM "Courses"
WHERE !completed
SORT due ASC
```

## 🕳️ Orphaned Concepts
*Concept notes with no incoming links — not yet wired into your knowledge graph.*
```dataview
TABLE course AS "Course", created AS "Created"
FROM "Courses"
WHERE type = "concept" AND length(file.inlinks) = 0
SORT created ASC
```

---
Back to [[Home]] · [[Categories/Home MOC|Home MOC]]
