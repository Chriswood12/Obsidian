---
name: health
description: Sync Android Health Connect export from Google Drive Health data/ into Notes/Health/Health Metrics Log.md.
---

# Health Sync Skill

Refresh Chris's wearable sleep, steps, resting HR, HRV, and workout history without storing large `.zip`/SQLite binaries inside the Obsidian vault.

## Workflow

1. List Google Drive folder `11lWVpDCi94Srbtz2wHJtBEWy5VEst9EP` (`Health data/`):
   ```bash
   gdrive readonly ls 11lWVpDCi94Srbtz2wHJtBEWy5VEst9EP
   ```
2. Download `Health Connect.zip` to `/tmp/Health Connect.zip`:
   ```bash
   gdrive readonly download <FILE_ID> --out "/tmp/Health Connect.zip"
   ```
3. Run the stdlib parser to update the managed block inside `Notes/Health/Health Metrics Log.md`:
   ```bash
   python3 .scripts/parse_health_connect.py "/tmp/Health Connect.zip" --update-log "Notes/Health/Health Metrics Log.md"
   ```
4. Update `updated:` in `Notes/Health/Health Metrics Log.md` frontmatter if changed, verify with `python3 .scripts/vault_ops.py check`, and delete `/tmp/Health Connect.zip` after syncing.
5. Note any meaningful shifts (sleep drop, HRV dip, or recent workouts) briefly in `NOW.md` or `Daily/YYYY-MM-DD.md` only if actionable.
