# OpenReg Foundry — System Architecture & Economics

## 1. Two-Stage Evolutionary Architecture

### Stage 1: Zero-WAF M2M Data Foundry (Days 1–45)
- **Compute & Billing:** Serverless Apify Actors (Python 3.12, `256MB–512MB` RAM cap, zero proxies, zero headless browsers).
- **Monetization:** Apify Pay-Per-Event (PPE) using `Actor.charge()` with mandatory `apify-actor-start` + per-record events.
- **Agent Distribution:** Every Actor is published with strict JSON input/output schemas (`mcp: true`), wrapped by our unified edge-metered MCP server (`mcp-server/`), paired with ready-to-import n8n & Clay blueprints (`templates/`), and promoted via weekly automated GitHub sample digests + static Cloudflare Pages GEO hubs (`public-site/`).

### Stage 2: Graduated Vertical MoR SaaS (Days 45–180)
- Triggered automatically once Stage 1 telemetry proves repeat paid B2B usage (projected winner: **MedTech Regulatory Intelligence** combining `fda-510k-predicate-graph` + `eu-eudamed-device-extractor` + `clinicaltrials-device-intel`).
- **Storage Engine:** **DuckDB + ZSTD-compressed Parquet on Cloudflare R2 / Hetzner NVMe** (compressing 6M+ historical openFDA MAUDE records from >100GB raw JSON into a few GB with sub-second analytical queries at <\$35/mo).
- **Billing:** **Paddle** or **Polar.sh** (Merchant of Record) — 1 monthly payout invoice, zero EU OSS / US sales tax nexus overhead.

---

## 2. Pay-Per-Event (PPE) Pricing & Margin Matrix

Formula: `Net Creator Profit = (0.80 * Gross Paid-User PPE Revenue) - 100% Platform Usage Costs`.
Target platform usage cost per 1,000 records for 256MB HTTP/JSON Actors: **< \$0.05** (yielding **~79% net margin**).

| Actor | `apify-actor-start` | Primary Unit Event | Unit Price | Target Cost / 1k Units | Target Net Margin |
| :--- | :---: | :--- | :---: | :---: | :---: |
| `fda-510k-predicate-graph` | \$0.05 | `enriched-510k-record` | \$0.02 | \$0.08 | ~79.6% |
| `eu-eudamed-device-extractor` | \$0.05 | `eudamed-record` | \$0.01 | \$0.04 | ~79.6% |
| `clinicaltrials-device-intel` | \$0.05 | `device-trial-record` | \$0.01 | \$0.03 | ~79.7% |
| `cms-facility-deficiencies` | \$0.05 | `cms-deficiency-record` | \$0.005 | \$0.02 | ~79.6% |
| `us-commercial-permits-unified` | \$0.05 | `normalized-permit-record` | \$0.004 | \$0.02 | ~79.5% |

*Note: Apify locks pricing model increases behind a 14-day user notice period (max 1 major change/month). Always configure exact event slugs in Apify Console BEFORE setting `isPublic: true`.*

---

## 3. Compliance, Accuracy & Legal Guardrails
1. **FDA Passive Surveillance Rule:** MAUDE data has no sales denominator. Outputs strictly report `event_count`, `trend_velocity_90d_vs_prior`, and `imdrf_problem_clusters` — **never** "failure rate %". Every payload includes a `disclaimer` field.
2. **21 CFR 807.93 Handling:** When a 510(k) applicant filed a *510(k) Statement* instead of a public *510(k) Summary*, `predicate_extraction_status` is explicitly returned as `"statement_no_public_summary"` rather than silently returning an empty list.
3. **Polite Upstream Rate Limits:** Exponential backoff with jitter, explicit descriptive `User-Agent: OpenRegFoundry/1.0 (+https://openregfoundry.dev)`, and hard circuit breakers on `429`/`5xx` to preserve >98% Actor success rates.
4. **Hard Spend Caps:** Soft alert at \$50/mo, hard automated pause at \$100/mo across cloud/LLM/API spend.
