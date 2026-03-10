# Scout — Setup Guide

## Prerequisites

- [Claude Code](https://claude.com/claude-code) installed and working
- WebSearch and WebFetch tools available (these are built-in to Claude Code)

That's it for the core research workflow. Google Sheets sync is optional (see below).

## Quick Start

```bash
# If installed via claudeflows:
claudeflows use scout

# Then in Claude Code:
/research-startups AI in healthcare
```

Research results are saved to `research/` as markdown files.

## Project Structure

```
scout/
├── CLAUDE.md                          # Core instructions & data schema
├── SETUP.md                           # This file
├── .claude/
│   ├── output-styles/scout.md         # Research-optimized output style
│   ├── skills/
│   │   ├── research-startups/SKILL.md # /research-startups [topic]
│   │   ├── refresh-research/SKILL.md  # /refresh-research [topic]
│   │   └── sync-sheets/SKILL.md       # /sync-sheets [topic or file] (optional)
│   └── agents/
│       ├── scout-orchestrator.md      # Main research pipeline coordinator
│       ├── scout-refresh-orchestrator.md
│       ├── search-planner.md          # Generates regional discoverer briefs
│       ├── discoverer.md              # Parallel discovery agent
│       ├── coverage-checker.md        # Gap analysis
│       └── data-enricher.md           # Batch enrichment (5 companies per agent)
├── research/                          # Saved research outputs
├── scripts/
│   ├── cron_research.sh               # Automated weekly refresh (optional)
│   └── sync_sheets.py                 # Google Sheets sync (optional)
└── logs/                              # Cron job logs
```

## Slash Commands

| Command | What it does |
|---|---|
| `/research-startups AI in healthcare` | Full research run on a topic (default: 20 companies) |
| `/research-startups AI in healthcare 30` | Research with custom target count |
| `/refresh-research AI in healthcare` | Find new startups for an existing topic |
| `/sync-sheets AI in healthcare` | Push latest results to Google Sheets (optional) |

---

## Optional: Google Sheets Sync

If you want to push research results to a Google Sheet, follow these steps.

### 1. Install Python dependency

```bash
pip3 install gspread
```

### 2. Create a Google Cloud service account

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use existing) — name it "Scout"
3. Enable the **Google Sheets API**: APIs & Services > Library > search "Google Sheets API" > Enable
4. Create a service account: APIs & Services > Credentials > Create Credentials > Service Account
   - Name: `scout-sheets`
   - Role: Editor
5. Create a JSON key: click the service account > Keys > Add Key > JSON
6. Save the JSON file somewhere safe (e.g. `~/.config/scout/google-credentials.json`)

### 3. Create and share the Google Sheet

1. Create a new Google Sheet
2. Name it "Scout — Startup Research"
3. Create headers in Row 1 matching the 15-column schema:
   `Company name | Company website | Country | Description (EN) | Segment | Categories | Current stage | Exploration priority | IPO status | Investors | Founded | Last deal | Valuation | Market cap | Money raised`
4. Share the sheet with the service account email (found in the JSON key file, looks like `scout-sheets@project-id.iam.gserviceaccount.com`) — give it **Editor** access
5. Copy the Sheet ID from the URL: `https://docs.google.com/spreadsheets/d/THIS_PART_IS_THE_ID/edit`

### 4. Set environment variables

Add to your shell profile (`~/.zshrc`, `~/.bashrc`, etc.):
```bash
export SCOUT_GOOGLE_CREDENTIALS="$HOME/.config/scout/google-credentials.json"
export SCOUT_SHEET_ID="your-sheet-id-here"
```

Then reload: `source ~/.zshrc` (or restart your terminal).

### 5. Test

```bash
# In Claude Code:
/sync-sheets [topic]
```

---

## Optional: Automated Weekly Refresh

To auto-refresh all tracked topics every Monday at 9am:

```bash
crontab -e
# Add this line (adjust path to your scout installation):
0 9 * * 1 /path/to/scout/scripts/cron_research.sh
```

The script auto-detects its location — no hardcoded paths needed.
