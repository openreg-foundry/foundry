# OpenReg Foundry

**An autonomous, zero-ad-spend Canonical-Data & Regulatory Intelligence Foundry.**

OpenReg Foundry builds, monitors, self-heals, and distributes high-moat public-data utilities across **Apify Store (Pay-Per-Event)**, the **Official MCP Registry**, **n8n Creator Hub**, **Clay**, and **GitHub / Cloudflare Pages GEO**, graduating the highest-demand vertical into a standalone \$99–\$249/mo Merchant-of-Record SaaS (`MedRadar / PredGraph`).

---

## Core Design Rules
1. **Zero-WAF / Zero-Proxy Data Only:** Every Actor ingests exclusively from official public REST APIs (`openFDA`, `clinicaltrials.gov/api/v2`, `data.cms.gov`, `ec.europa.eu/tools/eudamed/api`, Socrata SODA open-data portals) and public government PDFs. No Cloudflare bypasses, no residential proxies, no login scraping.
2. **Real Extraction & Joining Moat:** Never ship thin 1:1 API wrappers. Every Actor adds structured PDF predicate parsing, cross-dataset joins, schema normalization, or deterministic risk/trend rollups.
3. **Pay-Per-Event Margin Discipline:** Every Actor enforces a 256–512 MB memory cap, charges `apify-actor-start` + per-record events via `Actor.charge()`, and keeps platform compute cost below 10% of gross revenue (~79% net margin).
4. **5-Pipe Zero-Human Distribution:** Apify Store ASO (`mcp: true`) + Edge-Metered MCP Server (`openreg-mcp`) + Free n8n Workflow Blueprints (30% recurring affiliate) + Clay HTTP Recipes + Automated Weekly GitHub Sample Data Repos & Static GEO Micro-Site.
5. **Strict Disclaimers & Guardrails:** Informational public-data synthesis only—never legal, regulatory, or clinical advice; FDA MAUDE data is passive surveillance (counts & trending velocity only, never failure-rate percentages).

---

## Stage 1 Flagship Portfolio (5 Launch Actors)

| Actor Directory | Target Market / Buyers | Verified Public Source | Extraction / Joining Moat |
| :--- | :--- | :--- | :--- |
| [`actors/fda-510k-predicate-graph`](actors/fda-510k-predicate-graph) | MedTech RA/QA consultants, SaMD startups, MedTech VCs | `openFDA` + FDA 510(k) Summary PDFs + FDA Warning Letters | Parses structured predicate `K/DEN/P` trees from 510(k) PDFs, flags `21 CFR 807.93` Statements, rolls up MAUDE IMDRF problem trends, joins CDRH Warning Letters |
| [`actors/eu-eudamed-device-extractor`](actors/eu-eudamed-device-extractor) | EU MDR/IVDR consultants, distributors, RA teams | `ec.europa.eu/tools/eudamed/api` public JSON | Structured UDI-DI, Basic UDI-DI, and Economic Operator (SRN) normalization with polite rate limiting & circuit breakers |
| [`actors/clinicaltrials-device-intel`](actors/clinicaltrials-device-intel) | MedTech strategy, clinical affairs, VC/PE diligence | `clinicaltrials.gov/api/v2/studies` | Filters medical-device interventional studies, extracts sponsor pipelines, primary completion dates, comparator arms, and adverse-event flags |
| [`actors/cms-facility-deficiencies`](actors/cms-facility-deficiencies) | Healthcare staffing, compliance SaaS, medical-supply RevOps | `data.cms.gov/provider-data/api/1/datastore/query/r5ix-sfxw` + `4pq5-n9py` | Joins CMS health-deficiency severity scopes (`G–L` immediate jeopardy) with facility star ratings, ownership, and contact records for Clay/n8n |
| [`actors/us-commercial-permits-unified`](actors/us-commercial-permits-unified) | Commercial HVAC/solar/GC lead-gen & RevOps agencies | Official Socrata SODA APIs (NYC, Chicago, Austin, Seattle, SF) | Normalizes 5 inconsistent municipal permit schemas into ONE Clay/n8n-ready commercial lead feed (`>= $250k`, trade-classified) |

---

## Repository Layout

```text
OpenReg Foundry/
├── FOUNDER_SETUP_CHECKLIST.md   # Exact 1% one-time human account setup (~45-60 mins)
├── docs/
│   ├── ARCHITECTURE.md          # Stage 1 -> Stage 2 architecture, DuckDB/Parquet & unit economics
│   ├── OPERATING_SYSTEM.md      # 99% AI cron loops, spend caps, and self-healing protocol
│   └── WEEKLY_REPORT_TEMPLATE.md
├── actors/                      # 5 production-ready Python Apify PPE Actors
├── mcp-server/                  # Edge-metered Node/TS MCP server (`openreg-mcp`) + `server.json`
├── templates/
│   ├── n8n/                     # Ready-to-import n8n Creator Hub JSON blueprints
│   └── clay/                    # Ready-to-paste Clay HTTP enrichment recipes
├── ops/                         # Daily canary, issue triage, weekly digest, telemetry, cron configs
├── public-site/                 # Cloudflare Pages static GEO micro-site + `llms.txt` + JSON-LD
├── tests/                       # Deterministic unit, contract, and schema test suite
└── .github/workflows/           # CI tests, daily canary, weekly digest automation
```

---

## Quick Verification (Local)
```bash
# Run full Python & schema test suite
python3 -m unittest discover -s tests -v

# Verify MCP server package & TypeScript/JS checks
cd mcp-server && npm test
```
