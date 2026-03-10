#!/bin/bash
# Automated research refresh for tracked topics
# Add to crontab: 0 9 * * 1 /path/to/scout/scripts/cron_research.sh
#
# This runs every Monday at 9am and refreshes all tracked topics.

SCOUT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$SCOUT_DIR/logs"
mkdir -p "$LOG_DIR"

TIMESTAMP=$(date +%Y-%m-%d_%H%M)

# Extract unique topics from existing research files
for file in "$SCOUT_DIR"/research/*.md; do
    [ -f "$file" ] || continue
    # Extract topic from filename (format: topic-slug_YYYY-MM-DD.md)
    topic=$(basename "$file" | sed 's/_[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.md$//' | tr '-' ' ')

    echo "[$TIMESTAMP] Refreshing: $topic" >> "$LOG_DIR/cron.log"

    cd "$SCOUT_DIR" && claude -p "/refresh-research $topic" --dangerously-skip-permissions \
        >> "$LOG_DIR/refresh_${TIMESTAMP}.log" 2>&1

    # Sync to sheets after refresh
    cd "$SCOUT_DIR" && claude -p "/sync-sheets $topic" --dangerously-skip-permissions \
        >> "$LOG_DIR/sync_${TIMESTAMP}.log" 2>&1
done

echo "[$TIMESTAMP] All topics refreshed." >> "$LOG_DIR/cron.log"
