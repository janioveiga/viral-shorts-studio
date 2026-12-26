---
name: stage-01-viral-research
description: Stage 1 of Viral Shorts Studio. Discovers viral short video candidates via public metadata or ingests user reference URLs, computes Outlier Scores, and filters topics compatible with v1 styles.
---

# Stage 01 — Viral Research & Opportunity Filtering

1. **Collect candidates** using `scripts/viral_scout.py` (never bypass anti-bot walls or scrape behind logins):
   - Topic search: `python scripts/viral_scout.py search "<niche topic>" --limit 15 -o work/<slug>/opportunities.json`
   - User-supplied links: `python scripts/viral_scout.py ingest <url1> <url2> -o work/<slug>/opportunities.json`
2. **Filter for v1 feasibility & platform safety:**
   - Reject YMYL impersonation topics (medical/legal/financial guarantees) and copyrighted clip compilations.
   - Rank by `outlier_score` (views / median) and pick 1–3 high-signal structural references.
3. **Hand off** chosen reference URL(s) or local MP4 path to `stage-02-deconstruct`.
