---
name: vault-sync-gemini
description: Export a clean one-way read-only Markdown copy or single context bundle of the vault for Google Gemini Agent, NotebookLM, or Google Colab.
---

# Vault Sync to Gemini / Colab Skill

Keep Obsidian Sync (or GitHub) as the sole live editor sync, and export a **one-way read-only** plain-Markdown snapshot for Google Gemini Agent, NotebookLM, or Google Colab.

## Rules

- **Never** set up two-way live sync between Google Drive Desktop / Android DriveSync and an active Obsidian Sync folder.
- **Never** upload `.obsidian/`, `.git/`, or `.agents/` to a consumer Drive folder.

## Workflows

### Option A: Single Context File (Best for Google Colab & NotebookLM)

```bash
python3 .scripts/vault_ops.py bundle --out /tmp/vault-context.md
```

Upload `/tmp/vault-context.md` to Google Drive or attach it directly to a Gemini / NotebookLM session, or open `.scripts/colab_vault.ipynb` in Google Colab.

### Option B: One-Way Markdown Mirror (Best for Gemini Agent in Google Drive)

Mirror only root `.md` notes, `Categories/`, `Inbox/`, `Daily/`, and `References/` one-way into a dedicated read-only Drive folder (for example `Obsidian-ReadOnly/`) so Gemini Agent reads clean `.md` files natively once available in Denmark without touching `.obsidian/` configs.
