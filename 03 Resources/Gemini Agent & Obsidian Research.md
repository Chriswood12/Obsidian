---
tags:
  - resources
  - gemini
  - obsidian
created: 2026-12-17
status: draft
---

# Gemini Agent & Obsidian Research

> [!abstract] Layer 4 — Executive Synthesis
> Google's new consumer Gemini agent (launched December 14–17, 2026) is **not yet available in Denmark or the EU** (expansion is slated for early 2027 without a confirmed Danish date). Even when it arrives, it acts as a cloud execution and voice front-end for Google apps rather than a replacement for Obsidian: ==keep Obsidian as your local-first, owned memory and thinking system, and treat Gemini Agent (or Antigravity + Gemini CLI today) as the hands that feed it==.

## Source

- Requested in [[00 Inbox/Capture 2026-12-16 2202|Capture 2026-12-16 2202]] (`@agent figure it out`), researched against Google announcements from December 9–17, 2026.

## Key Takeaways (Layer 2 & 3)

- **What Google Just Launched (Dec 2026):**
  - **Personal Gemini Agent (Dec 14–17, 2026):** A free **Agent** tab in the Gemini app (Android, iOS, web, macOS, Windows) featuring one continuous conversation that remembers context, gives morning rundowns, connects Gmail/Calendar/Drive/Photos/Docs/Sheets via Personal Intelligence, and executes background web errands in isolated Google Cloud virtual machines (Agent Compute Engine).
  - **Agentic Gemini 4 Live:** Upgraded mobile voice mode across 70+ languages where you can talk, share your camera/screen, and hand off multi-app tasks that **keep running after you hang up**.
  - **Workspace Gemini Agent & Minis (Dec 9, 2026):** Phased business rollout adding specialized sub-agents (*minis* with `@agents` email addresses), MCP tool connections, and optional third-party models (Claude Opus 5.5 / Sonnet 5.5, OpenAI preview).
- **Denmark & EU Rollout Status:**
  - **Currently blocked in Denmark:** The free personal Gemini agent launched only in the **United States, Canada, Australia, and South Korea**. ==It explicitly excludes the EU, the European Economic Area (including Denmark), Switzerland, and the UK== — and the new Gemini 4 Live background task features share the same EEA/UK/Switzerland exclusion.
  - **Expected Timing:** Google states wider country availability is planned for **early 2027**, with **no confirmed Denmark release date or Danish language timeline yet** (Business Workspace extra EU data residency and compliance controls also arrive in early 2027).
- **Is Obsidian Still Needed?**
  - **Yes — different jobs, not redundant:** Gemini Agent optimizes for *delegated cloud execution* (answering inbox triggers, booking, calling businesses, fetching web prices). It stores context inside Google's closed chat history and requires Personal Intelligence + Gemini History enabled.
  - **Why Obsidian stays irreplaceable:** Your vault gives you **file-over-app ownership**, offline access across Pixel and Mac, structured study workflows ([[02 Areas/Studie - Teknologi|Studie - Teknologi]]), spaced repetition, media shelves ([[03 Resources/Bookshelf|Bookshelf]], [[03 Resources/Cinema|Cinema]]), [[Categories/Home MOC|3-tier MOCs]], and Git version history. Chat threads cannot replace a curated knowledge graph or calm daily review workspace.

## Raw Notes & Integration Plan (Layer 1)

### 1. What You Already Have Today in Denmark

Your existing stack already delivers most of what the consumer Gemini agent promises for your Second Brain — without regional lockouts:
- **Morning Briefings & Triage:** Automated runs read Google Calendar, Gmail, and Drive, write calm summaries into [[Daily/README|Daily]] and [[Reviews/README|Reviews]], and push a Pixel Pager notification via GitHub Actions + ntfy.
- **Direct Vault Editing:** Agents read and update plain Markdown directly via Git instead of trapping summaries inside proprietary chat threads.
- **Study & Media Workflows:** Native Obsidian Bases, Dataview dashboards in [[Home]], and [[03 Resources/Health Metrics Log|Health Metrics Log]] work offline and cross-device via Fit sync.

### 2. How to Incorporate Gemini Agent With Obsidian

| Layer | Best Tool | Role |
| --- | --- | --- |
| **Memory & Thinking** | Obsidian Vault (local Markdown + Git/Fit) | Canonical tasks, projects, study notes, evergreen thinking, MOCs |
| **Execution & Capture (Now)** | Pixel quick capture + Antigravity + Gemini CLI / NotebookLM | Daily triage, web research, email/calendar checks, study synthesis |
| **Execution & Capture (2027 Denmark)** | Personal Gemini Agent & Gemini 4 Live | Hands-free voice/camera capture, web errands, Gmail/Calendar drafts |

- **Practical Bridge When Denmark Launches (Early 2027):**
  1. **Use Gemini Live / Agent as a Capture Front-End:** Dictate thoughts or research on the go and have Gemini save summaries as Markdown or Google Docs inside a dedicated Drive intake folder (the same pattern used for Health Connect exports in Drive).
  2. **Sync Into `00 Inbox/` Automatically:** Let your scheduled vault agent pull new Drive intake docs into [[00 Inbox/README|00 Inbox]] or [[03 Resources/README|03 Resources]] with clean `[[wikilinks]]` and Dataview metadata.
  3. **Keep Decisions & Tasks in Obsidian:** Never split your task system between Gemini Tasks and Obsidian — keep [[01 Projects/README|01 Projects]], [[Daily/README|Daily]], and [[Reviews/README|Reviews]] as the single source of truth.
- **Immediate Setup Option (Works Today):** On Mac, you can run Gemini CLI directly inside your local Obsidian repo with an MCP/agent rules pointer to [[AGENTS|Agent Rules]] for ad-hoc deep research and note linking, while NotebookLM handles weekly [[02 Areas/Studie - Teknologi|Teknologi]] PDF/note synthesis.

## Related Notes

- [[00 Inbox/Capture 2026-12-16 2202|Capture 2026-12-16 2202]]
- [[01 Projects/Improve Second Brain|Improve Second Brain]]
- [[02 Areas/Second Brain & Systems|Second Brain & Systems]]
- [[03 Resources/Vault Automation Ideas|Vault Automation Ideas]]
- [[AGENTS|Agent Rules]]

---
Back to [[Home]] · [[03 Resources/README|03 Resources]]
