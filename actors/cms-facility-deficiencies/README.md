# CMS Nursing Home & Healthcare Deficiency Citations + Quality Feed

Built directly on the official **CMS Provider Data Catalog** REST APIs (`r5ix-sfxw` Health Deficiencies + `4pq5-n9py` Provider Information), this Actor turns raw federal healthcare inspection tables into a **Clay/n8n-ready operational intelligence & B2B signal feed**.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `cms-deficiency-record`: \$0.005 per enriched facility deficiency record

## Key Capabilities
- Filters by state, survey date, and high-urgency CMS Scope & Severity codes (`G–I` Actual Harm, `J–L` Immediate Jeopardy).
- Automatically joins each deficiency citation with facility star ratings, certified bed count, ownership type, address, and telephone number from `4pq5-n9py`.
- 100% official `data.cms.gov` public JSON — zero scraping, zero proxies, 256 MB RAM.
