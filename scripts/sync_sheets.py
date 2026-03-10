#!/usr/bin/env python3
"""
Sync startup research markdown files to Google Sheets.
Uses service account authentication via gspread.

Usage:
    python3 sync_sheets.py --file research/ai-healthcare_2026-02-17.md
    python3 sync_sheets.py --file research/ai-healthcare_2026-02-17.md --sheet-id YOUR_SHEET_ID
"""

import argparse
import os
import re
import sys
import gspread


SHEET_ID = os.environ.get("SCOUT_SHEET_ID")
CREDENTIALS_PATH = os.environ.get(
    "SCOUT_GOOGLE_CREDENTIALS",
    os.path.expanduser("~/.config/scout/google-credentials.json"),
)

if not SHEET_ID:
    print("Error: SCOUT_SHEET_ID environment variable is not set.")
    print("Set it to your Google Sheet ID: export SCOUT_SHEET_ID='your-sheet-id'")
    print("Find the ID in your sheet URL: https://docs.google.com/spreadsheets/d/THIS_PART/edit")
    sys.exit(1)

if not os.path.exists(CREDENTIALS_PATH):
    print(f"Error: Google credentials not found at {CREDENTIALS_PATH}")
    print("Set SCOUT_GOOGLE_CREDENTIALS to the path of your service account JSON key.")
    print("See SETUP.md for instructions on creating a Google Cloud service account.")
    sys.exit(1)

HEADERS = [
    "Company name", "Company website", "Country",
    "Description (EN)", "Segment", "Categories",
    "Current stage", "Exploration priority", "IPO status", "Investors",
    "Founded", "Last deal", "Valuation", "Market cap", "Money raised",
]

# Legacy column names mapped to current names (for older research files)
COLUMN_ALIASES = {"Money": "Last deal"}


def parse_markdown_table(filepath: str) -> list[dict]:
    """Parse a markdown table from a research file into a list of row dicts."""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    rows = []
    in_table = False
    header_cols = []

    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            if in_table:
                break  # end of table
            continue

        cells = [c.strip() for c in line.split("|")[1:-1]]

        if not in_table:
            # First pipe-row is the header
            header_cols = cells
            in_table = True
            continue

        # Skip separator row (contains only dashes/colons)
        if all(re.match(r"^[-:]+$", c) for c in cells):
            continue

        row = {}
        for i, col in enumerate(header_cols):
            key = COLUMN_ALIASES.get(col, col)
            row[key] = cells[i] if i < len(cells) else "—"
        rows.append(row)

    return rows


def parse_amount(s: str) -> float:
    """Extract numeric dollar value (in $M) from strings like '$32B', '~$2.5B', '$550M+'."""
    if not s or s in ("—", "-", ""):
        return 0
    match = re.search(r"[$€£]?\s*([\d,.]+)\s*(T|B|M|K)?", s, re.IGNORECASE)
    if not match:
        return 0
    num = float(match.group(1).replace(",", ""))
    suffix = (match.group(2) or "").upper()
    multipliers = {"T": 1_000_000, "B": 1_000, "M": 1, "K": 0.001}
    return num * multipliers.get(suffix, 1)


def sort_key(row: list) -> tuple:
    """Sort by valuation > market cap > money raised. Descending within each tier."""
    val_idx = HEADERS.index("Valuation")
    mcap_idx = HEADERS.index("Market cap")
    raised_idx = HEADERS.index("Money raised")

    val = parse_amount(row[val_idx])
    mcap = parse_amount(row[mcap_idx])
    raised = parse_amount(row[raised_idx])

    # Valuation and market cap are comparable (tier 0), money raised is tier 1
    if val > 0:
        return (0, -val)
    elif mcap > 0:
        return (0, -mcap)
    elif raised > 0:
        return (1, -raised)
    else:
        return (2, 0)


def get_existing_companies(worksheet) -> set:
    """Get set of (name, website) tuples already in the sheet."""
    existing = set()
    all_values = worksheet.get_all_values()
    if len(all_values) <= 1:
        return existing  # only header row or empty

    for row in all_values[1:]:
        if len(row) >= 2:
            name = row[0].strip().lower()
            website = row[1].strip().lower().rstrip("/")
            if name:
                existing.add((name, website))
    return existing


def sync(filepath: str, sheet_id: str = None):
    sheet_id = sheet_id or SHEET_ID

    # Authenticate
    gc = gspread.service_account(filename=CREDENTIALS_PATH)
    spreadsheet = gc.open_by_key(sheet_id)

    # Use first worksheet
    worksheet = spreadsheet.sheet1

    # Get all existing data
    existing_values = worksheet.get_all_values()
    if not existing_values:
        existing_rows = []
        existing_companies = set()
    else:
        existing_rows = existing_values[1:]  # data rows without header
        existing_companies = set()
        for row in existing_rows:
            if len(row) >= 2:
                name = row[0].strip().lower()
                website = row[1].strip().lower().rstrip("/")
                if name:
                    existing_companies.add((name, website))

    # Parse research file
    parsed = parse_markdown_table(filepath)
    if not parsed:
        print(f"No table data found in {filepath}")
        sys.exit(1)

    print(f"Parsed {len(parsed)} startups from {filepath}")
    print(f"Found {len(existing_companies)} existing companies in sheet")

    # Build new rows (skip duplicates, skip excluded columns)
    new_rows = []
    skipped = 0
    for row in parsed:
        name = row.get("Company name", "").strip().lower()
        website = row.get("Company website", "").strip().lower().rstrip("/")
        if (name, website) in existing_companies:
            skipped += 1
            continue

        sheet_row = []
        for header in HEADERS:
            val = row.get(header, "—")
            sheet_row.append(val if val else "—")
        new_rows.append(sheet_row)

    if not new_rows:
        print(f"No new startups to add ({skipped} duplicates skipped).")
    else:
        print(f"Adding {len(new_rows)} new startups ({skipped} duplicates skipped).")

    # Merge existing + new, then sort everything
    # Ensure existing rows match current HEADERS width (pad/trim if needed)
    all_data_rows = []
    for row in existing_rows:
        padded = row[:len(HEADERS)]
        while len(padded) < len(HEADERS):
            padded.append("—")
        all_data_rows.append(padded)
    all_data_rows.extend(new_rows)

    # Sort all rows by financial metrics
    all_data_rows.sort(key=sort_key)

    # Rewrite sheet: clear, write header, write sorted data
    worksheet.clear()
    worksheet.append_row(HEADERS, value_input_option="USER_ENTERED")
    if all_data_rows:
        worksheet.append_rows(all_data_rows, value_input_option="USER_ENTERED")

    print(f"Sheet updated: {len(all_data_rows)} total startups, sorted by valuation/market cap/funding.")


def main():
    parser = argparse.ArgumentParser(description="Sync research to Google Sheets")
    parser.add_argument("--file", required=True, help="Path to research markdown file")
    parser.add_argument("--sheet-id", default=None, help="Google Sheet ID (overrides env)")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"Error: File not found: {args.file}")
        sys.exit(1)

    sync(args.file, args.sheet_id)


if __name__ == "__main__":
    main()
