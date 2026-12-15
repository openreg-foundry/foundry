# Unified US Major-Metro Commercial Building Permits Feed

Query **5 major US municipal Socrata Open Data REST APIs** (`NYC`, `Chicago`, `Austin`, `Seattle`, `San Francisco`) through **one unified, Clay/n8n-ready commercial lead schema**—zero HTML scraping, zero proxies, zero brittle DOM breaks.

## Verified Official Socrata Endpoints
- **NYC (DOB NOW Approved Permits):** `data.cityofnewyork.us/resource/rbx6-tga4.json`
- **Chicago (Building Permits):** `data.cityofchicago.org/resource/ydr8-5enu.json`
- **Austin (Issued Construction Permits):** `data.austintexas.gov/resource/3syk-w9eu.json`
- **Seattle (Building Permits):** `data.seattle.gov/resource/76t5-zqzr.json`
- **San Francisco (Building Permits):** `data.sfgov.org/resource/p4e4-a5a7.json`

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `normalized-permit-record`: \$0.004 per normalized commercial permit record

## Value-Add Normalization
- Unifies 5 completely different municipal column naming schemes into a single clean JSON shape (`city`, `permit_number`, `issue_date`, `estimated_valuation_usd`, `address`, `applicant_or_contractor`, `owner_name`, `inferred_trades`, `is_commercial`).
- Deterministic trade classifier tags `hvac`, `solar`, `electrical`, `plumbing`, `roofing`, `fire_safety`, `tenant_improvement`, and `new_construction` automatically for instant Clay/HubSpot/Slack routing.
