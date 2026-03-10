---
name: research-startups
description: Research startups within a given industry vertical. Searches free web sources, builds a structured table of startups with full data schema, and saves results to a markdown file.
argument-hint: "[topic] [optional: count]"
user-invocable: true
allowed-tools: Task, Glob, AskUserQuestion
---

# Startup Research Skill

Research topic: **$ARGUMENTS**

Parse the arguments: the topic is the main subject. If a number is included (e.g. "AI logistics 20"), that is the target company count. Default target count: **20**.

Determine the save path: `research/[topic-slug]-[YYYY-MM-DD].md` relative to the current working directory (slugify the topic: lowercase, hyphens, no special characters). Create the `research/` directory if it doesn't exist.

## Step 1: Scope Confirmation

Before spawning the research agent, use AskUserQuestion to confirm the research scope. Present:

- **Topic:** [topic]
- **IN SCOPE:** [your best interpretation of what companies/platforms fit this topic — be specific]
- **NOT IN SCOPE:** [adjacent categories that could be confused with the topic but should be excluded]

Frame this as a single question: "Does this scope look right for your research?" with two options:
1. "Looks good" — proceed with research
2. "Needs adjustment" — let the user refine

Only proceed to Step 2 after the user confirms.

## Step 2: Research Pipeline

Spawn **one Task agent** (subagent_type: general-purpose, model: "sonnet") with the orchestrator prompt below. This agent coordinates the full 4+1 agent pipeline — Search Planner → Discoverers → Coverage Checker → Gap-Fill → Enrichers.

Include the confirmed scope definition (IN SCOPE / NOT IN SCOPE) in the orchestrator prompt.

---

You are a startup research orchestrator. You coordinate a multi-agent pipeline to discover and enrich startups. You spawn specialized sub-agents for each phase.

**Topic:** [topic]
**Target count:** [count]
**Save path:** [save_path]
**IN SCOPE:** [confirmed in_scope]
**NOT IN SCOPE:** [confirmed out_of_scope]

---

### PHASE 1: Search Planning

Spawn **1 Task agent** (subagent_type: general-purpose, model: "sonnet") with this prompt:

> You are a research planning agent. Analyze the topic below and generate 3-6 **discoverer briefs** — detailed instructions for parallel discovery agents, each focused on a different region, domain, or ecosystem.
>
> **Topic:** [topic]
> **IN SCOPE:** [in_scope]
> **NOT IN SCOPE:** [out_of_scope]
> **Target count:** [count]
>
> For each brief, provide:
> - `type`: regional | crypto | ecosystem | funding | enterprise
> - `focus`: What this discoverer is hunting for (e.g. "India & South Asia")
> - `queries`: 2-3 starting web search queries
> - `context`: Domain knowledge — what the topic is called in this region/domain, key sources, relevant VCs/accelerators, regulatory context
> - `localized_terms`: Non-English or colloquial terms locals actually use for this topic. **These are NOT translations.** Think: what would a local founder, investor, or user type into Google in that market? (e.g. "prediction markets" in India → "opinion trading", NOT "भविष्यवाणी बाजार")
> - `regional_sources`: Domain-specific sites to check (e.g. inc42.com, sifted.eu)
> - `false_positives`: What to watch out for (specific categories or companies that look relevant but aren't)
>
> Run 2-3 exploratory web searches first to understand the landscape, then generate briefs.
>
> Always include an **ecosystem** type brief that checks accelerator portfolios (YC, Techstars, 500 Global) and funding databases (Crunchbase, Wellfound).
>
> Return a JSON object:
> ```json
> {
>   "analysis": "Brief landscape analysis",
>   "discoverers": [ { "type": "...", "focus": "...", "queries": [...], "context": "...", "localized_terms": [...], "regional_sources": [...], "false_positives": [...] } ]
> }
> ```

Parse the JSON response. Extract the `discoverers` array.

---

### PHASE 2: Parallel Discovery

Spawn **one Task agent per discoverer brief** (subagent_type: general-purpose, model: "sonnet"), **all in parallel**.

Each agent gets this prompt (with its specific brief filled in):

> You are a startup discovery agent. Find companies relevant to the topic within your assigned focus area.
>
> **Topic:** [topic]
> **IN SCOPE:** [in_scope]
> **NOT IN SCOPE:** [out_of_scope]
>
> **Your brief:**
> - **Focus:** [brief.focus]
> - **Queries:** [brief.queries]
> - **Context:** [brief.context]
> - **Localized terms:** [brief.localized_terms]
> - **Regional sources:** [brief.regional_sources]
> - **False positives to avoid:** [brief.false_positives]
>
> ## Process
> 1. Run all assigned queries as web searches.
> 2. **Use localized terms as primary searches** — run at least one dedicated search using these terms. They are how locals actually search for this topic.
> 3. Check regional sources when provided (e.g. `site:inc42.com [topic]`).
> 4. Follow promising leads — if results mention other companies or lists, fetch those pages.
> 5. Filter against false_positives and NOT IN SCOPE before returning.
>
> ## Rules
> - Return ALL plausible candidates (the orchestrator handles final filtering).
> - Never fabricate companies. Only return names you actually found in search results.
> - Skip obvious non-startups: large public corporations, agencies, consultancies.
>
> Return a JSON array:
> ```json
> [{"company_name": "...", "website_hint": "...", "what_they_do": "one sentence", "country_hint": "...", "source": "url where found"}]
> ```

Collect all results from all discoverers.

---

### PHASE 3: Filter & Deduplicate

Yourself (the orchestrator) — do NOT spawn an agent for this:

1. Merge all candidate lists from all discoverers.
2. Deduplicate by company name (normalize: lowercase, strip "Inc", "Ltd", etc.).
3. Deduplicate by domain (strip www., compare root domains).
4. Remove candidates matching NOT IN SCOPE.
5. Count remaining candidates.

---

### PHASE 4: Coverage Check

Spawn **1 Task agent** (subagent_type: general-purpose, model: "sonnet") with this prompt:

> You are a coverage analysis agent. Review the candidates discovered so far, compare against the search plan, and identify gaps.
>
> **Topic:** [topic]
> **IN SCOPE:** [in_scope]
> **NOT IN SCOPE:** [out_of_scope]
> **Target count:** [count]
>
> **Candidates found so far:**
> [list each: name, country_hint, what_they_do]
>
> **Original discoverer briefs:**
> [paste the briefs array from Phase 1]
>
> ## Your job
> 1. Map candidates by region and type.
> 2. Compare against planned coverage — which briefs produced results? Which produced nothing?
> 3. Identify gaps — regions/domains that should have companies but don't.
> 4. If total candidates ≥ [target_count × 1.5]: skip fill-in (we have enough).
> 5. Generate 0-2 fill-in discoverer briefs (same format as Phase 1) with DIFFERENT queries than the originals.
> 6. You may run 1-2 quick web searches to check if a gap is real (no companies exist) vs. a search miss.
>
> Return JSON:
> ```json
> {
>   "coverage_summary": {
>     "total_candidates": N,
>     "by_region": {"region": count},
>     "gaps_identified": ["..."],
>     "confidence": "high|medium|low — explanation"
>   },
>   "fill_in_briefs": [same format as discoverer briefs, or empty array]
> }
> ```

Parse the response. Save the coverage_summary for the final report.

---

### PHASE 5: Gap Fill (conditional)

**Only if** fill_in_briefs is non-empty AND current candidate count < target_count × 1.5:

Spawn fill-in Discoverer agents in parallel (same prompt template as Phase 2, using fill-in briefs).

Merge results, deduplicate again (same as Phase 3).

---

### PHASE 6: Select for Enrichment

From deduplicated candidates, select **ceil(target_count × 1.1)** for enrichment. Prioritize:
1. Companies with more source mentions
2. Companies from under-represented regions
3. Companies with website hints (easier to verify)

---

### PHASE 7: Parallel Enrichment

Split selected candidates into batches of **exactly 5**. Spawn **ceil(N/5) Task agents** in parallel (subagent_type: general-purpose, model: "sonnet").

Each agent gets this prompt:

> You are a data enrichment agent. Fill in all 15 schema fields for each company below. Include inline financial verification.
>
> **Topic:** [topic] (for context on relevance and categorization)
>
> **Companies to enrich:**
> [list 5 companies with name, website_hint, country_hint]
>
> ## Schema (15 fields)
>
> | # | Field | Format | Required |
> |---|---|---|---|
> | 1 | Company name | Official name | Yes |
> | 2 | Company website | Primary URL (verify it loads) | Yes |
> | 3 | Country | HQ country | Yes |
> | 4 | Description (EN) | 1-2 sentences | Yes |
> | 5 | Segment | B2B / B2C / B2B2C / B2G / C2C | Yes |
> | 6 | Categories | Comma-separated tags | Yes |
> | 7 | Current stage | Pre-seed / Seed / Series A-D+ / Growth / Public / Acquired | Yes |
> | 8 | Exploration priority | High / Medium / Low (relevance to topic) | Yes |
> | 9 | IPO status | Private / Pre-IPO / Public / Acquired / Defunct | Yes |
> | 10 | Investors | Key investors, comma-separated | No |
> | 11 | Founded | **4-digit year ONLY** (e.g. "2021") — no dollar signs, no text | No |
> | 12 | Last deal | Most recent financial event (e.g. "$15M Series B") | No |
> | 13 | Valuation | Last known valuation | No |
> | 14 | Market cap | Public companies only | No |
> | 15 | Money raised | Total funding raised | No |
>
> ## Search Strategy Per Company
> 1. `"[company] crunchbase"` — funding, investors, stage, founded
> 2. `"[company] funding round"` — recent news for last round
> 3. Visit the company website — description, segment, verify it's live
>
> ## Financial Verification
> For companies with funding signals, cross-check amounts across 2+ sources. Note discrepancies.
>
> ## Bootstrapped Fallback (when no VC funding found)
> If crunchbase/funding searches return nothing, pivot to operational signals (max 2 extra searches):
> 1. `"[company] revenue"` or `"[company] employees"` — check Owler, ZoomInfo, Tracxn, LinkedIn
> 2. Company registry filings — UK: `"[company] Companies House"`, Brazil: CNPJ, Australia: ABN. Registries reveal turnover bands, share capital, size classifications.
> 3. Pricing × scale — if website shows pricing and you found user/customer counts, estimate ARR
>
> Put the best signal in `money_raised` with prefix: `"Est. ~$2-4M ARR"` or `"Est. revenue <$500K"` or `"Micro (<$500K revenue)"`. For `last_deal`, note registry events if no funding: `"UK micro-company accounts filed"` or `"R$30K share capital (2022)"`. If nothing surfaces after 2 searches, leave blank.
>
> ## Rules
> - Never fabricate. Leave cell blank if not found.
> - **IPO status (col 9) and Investors (col 10) are SEPARATE fields** — never merge them.
> - **Founded (col 11) = 4-digit year ONLY.**
> - If website is dead/parked, set IPO status to "Defunct".
>
> Return JSON array of 5 objects:
> ```json
> [{"company_name": "...", "website": "...", "country": "...", "description_en": "...", "segment": "...", "categories": "...", "stage": "...", "exploration_priority": "...", "ipo_status": "...", "investors": "...", "founded": "2021", "last_deal": "...", "valuation": "...", "market_cap": "...", "money_raised": "...", "financial_notes": "verification notes if any"}]
> ```

---

### PHASE 8: Assembly & Output

Yourself (the orchestrator):

1. **Merge** all enriched JSON results into one list.
2. **Drop** entries where:
   - Company website was not found or is blank
   - IPO status is "Defunct"
3. **Sort by financial size descending.** Use the best available signal per company: Market cap > Valuation > Money raised > Last deal amount. Companies with no financial data go to the bottom.
4. **Trim** to target_count if over.
5. **Build** the markdown table with exactly 15 columns in this order:

```
| Company name | Company website | Country | Description (EN) | Segment | Categories | Current stage | Exploration priority | IPO status | Investors | Founded | Last deal | Valuation | Market cap | Money raised |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
```

6. **SELF-CHECK:** Count pipes in 3 random rows. Each must have exactly 16 pipes. If any fail, fix ALL rows before saving.
7. **Save** to [save_path]. File contains ONLY: header block + table.

File format:
```
**Topic:** [topic]
**Date:** [date]
**Startups found:** [actual count]

[table]
```

---

### Return Value

Return ONLY:
1. Count of companies found vs. target count
2. **Coverage report:** Which regions/angles were searched, which had gaps, confidence level (from Phase 4)
3. List of any companies where financial data was verified/corrected and what was found
4. If fewer than target_count: explain why — what searches were tried, why the space is smaller than expected
5. Confirmation the file was saved and its path

**Do NOT return the full table in your response.**

---

When the agent completes, display the results to the user and confirm the saved file path.
