# USASpending Federal Contract Awards & Recompete Radar

Query official **USASpending.gov API v2** federal contract awards by NAICS code, keyword, awarding agency, and dollar threshold—automatically computing **`days_until_expiration`** and **`recompete_window`** (`imminent_0_6m`, `upcoming_6_18m`, `active_18m_plus`, `expired`) for GovCon business development, Clay tables, n8n workflows, and AI agents.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `federal-award-record`: \$0.008 per normalized contract award / recompete record

## Why Use This?
- 100% official `api.usaspending.gov` REST API — zero scraping, zero proxies, 256 MB RAM.
- Surfaces incumbent contractor, obligated award value, NAICS code, awarding agency/sub-agency, period-of-performance end date, direct USASpending award URL, and computed recompete urgency window.
