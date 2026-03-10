---
name: refresh-research
description: Re-run research for an existing topic. Finds the latest saved research, searches for new startups not already captured, and appends them. Use for ongoing monitoring of a vertical.
argument-hint: "[topic] [optional: count of new companies to add]"
user-invocable: true
allowed-tools: Task, Glob
---

# Refresh Research

Topic: **$ARGUMENTS**

Parse the arguments: the topic is the main subject. If a number is included (e.g. "AI logistics 10"), that is the target count of *new* companies to add. Default: **10 new companies**.

Find the most recent file matching `research/*[topic-slug]*.md` using Glob.

Spawn **one scout-refresh-orchestrator Task agent** with the following input:

```
topic: [topic]
target_count: [count]
save_path: [path to found file]
```

When the agent completes, display its returned summary to the user.

---

## Scheduling

For automated weekly refreshes, see `scripts/cron_research.sh`.
