---
tags:
  - dashboard
created: 2026-12-11
status: active
---

# Home

## Navigation

- **Capture & Triage:** [[00 Inbox/README|00 Inbox]] · [[Daily/README|Daily]] · [[Reviews/README|Reviews]]
- **PARA:** [[01 Projects/README|01 Projects]] · [[02 Areas/README|02 Areas]] · [[03 Resources/README|03 Resources]] · [[04 Archive/README|04 Archive]]
- **System:** [[Templates/README|Templates]] · [[SETUP|Vault Setup]] · [[AGENTS|Agent Rules]]

---

## Recent Inbox Items

> Capture notes in [[00 Inbox/README|00 Inbox]]. Triage summaries go to [[Reviews/README|Reviews]].

```dataview
TABLE WITHOUT ID
  file.link AS "Note",
  status AS "Status",
  dateformat(file.mtime, "yyyy-MM-dd") AS "Updated"
FROM "00 Inbox"
WHERE file.name != "README"
SORT file.mtime DESC
LIMIT 10
```

---

## Active Projects

> Browse [[01 Projects/README|01 Projects]] or create one from [[Templates/Project|Project]].

```dataview
TABLE WITHOUT ID
  file.link AS "Project",
  tags AS "Tags",
  dateformat(file.mtime, "yyyy-MM-dd") AS "Updated"
FROM "01 Projects"
WHERE file.name != "README" AND status = "active"
SORT file.mtime DESC
```

---

## Recent Daily Notes

> Open today's note in [[Daily/README|Daily]] (template: [[Templates/Daily Note|Daily Note]]).

```dataview
LIST
FROM "Daily"
WHERE file.name != "README"
SORT file.name DESC
LIMIT 7
```

---

## Recent Reviews

> View AI triage reports and weekly reflections in [[Reviews/README|Reviews]].

```dataview
LIST
FROM "Reviews"
WHERE file.name != "README"
SORT file.mtime DESC
LIMIT 5
```
