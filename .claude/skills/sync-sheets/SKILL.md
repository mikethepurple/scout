---
name: sync-sheets
description: "Optional: Sync research results to Google Sheets. Requires one-time Google Cloud setup. De-duplicates against existing sheet data."
argument-hint: "[research-file or topic]"
user-invocable: true
allowed-tools: Read, Bash, Glob, Grep
---

# Sync to Google Sheets (Optional)

Push research results to a Google Sheet. This is an **optional add-on** — the core research workflow works without it.

## Pre-flight Check

Before running, verify:
1. `SCOUT_GOOGLE_CREDENTIALS` env var is set (path to service account JSON)
2. `SCOUT_SHEET_ID` env var is set (Google Sheet ID)
3. `gspread` Python package is installed

If any are missing, tell the user what's needed and point them to SETUP.md. Do not proceed.

```bash
python3 -c "import gspread" 2>/dev/null || echo "MISSING: pip3 install gspread"
echo "SCOUT_SHEET_ID=${SCOUT_SHEET_ID:-NOT SET}"
echo "SCOUT_GOOGLE_CREDENTIALS=${SCOUT_GOOGLE_CREDENTIALS:-NOT SET}"
```

## Process

1. **Find the research file.** If `$ARGUMENTS` is a file path, use it. If it's a topic name, find the most recent file matching `research/*$ARGUMENTS*.md`.

2. **Run the sync script:**
   ```bash
   python3 scripts/sync_sheets.py --file <path-to-research-file>
   ```

3. **Report results** from the script output:
   - How many new startups added
   - How many duplicates skipped
   - Any errors encountered

## Configuration

Required environment variables:
- `SCOUT_GOOGLE_CREDENTIALS` — path to Google service account JSON key
- `SCOUT_SHEET_ID` — Google Sheet ID (from the URL: `docs.google.com/spreadsheets/d/THIS_PART/edit`)

See SETUP.md for full Google Cloud setup instructions.

## Manual override

To sync to a different sheet:
```bash
python3 scripts/sync_sheets.py --file <path> --sheet-id DIFFERENT_SHEET_ID
```
