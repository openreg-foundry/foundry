# Founder 1% Setup Checklist — OpenReg Foundry

Everything in this repository is built and tested to run **99% autonomously** via Antigravity scheduled automations, GitHub Actions, and Apify serverless compute.

To go live with **Stage 1 (14-Day Validation Sprint, <\$25 total cash cost, \$0 ad spend)**, complete this single batched ~45–60 minute setup once and hand the tokens/handles back to the AI agent.

---

## 1. Apify Creator Account & Billing (~15 mins) — **Required for Stage 1 Launch**
- [ ] Create an account at [apify.com](https://apify.com) and enroll in the **Apify Creator Plan (\$1/mo)** (includes \$500 in platform credits over 6 months).
- [ ] Complete **KYC / AML Identity Verification** and submit your tax form (W-8BEN for non-US / EU VAT ID if operating as an EU business entity for clean B2B reverse-charge invoices from Apify Technologies s.r.o., Czech Republic).
- [ ] Connect your payout method (**Wise** or **PayPal** — \$20 minimum payout threshold).
- [ ] Accept **Apify Store Publishing Terms**.
- [ ] Go to **Settings → API & Integrations** and create a Personal API Token (`APIFY_TOKEN`).
- [ ] *(Optional)* Copy your **Apify Affiliate Referral Code** so we embed it in all free n8n workflow templates and GitHub READMEs.

## 2. GitHub Organization & npm Token (~10 mins) — **Required for 5-Pipe Distribution & CI**
- [ ] Create a clean GitHub Organization (e.g. `openreg-foundry` or similar neutral brand name) and push this repo as `openreg-foundry/foundry` (private) plus enable public sample-data repos.
- [ ] Create a fine-grained GitHub Personal Access Token (`GH_TOKEN`) scoped to the organization (repos, workflows, issues) — or run `gh auth login` on this Mac.
- [ ] Create a free [npmjs.com](https://www.npmjs.com) account and generate an automation publish token (`NPM_TOKEN`) so the AI can publish `@openreg/mcp-server` and register it on `registry.modelcontextprotocol.io`.

## 3. Free Official API Keys (~5 mins) — **100% Free**
- [ ] Request a free **openFDA API Key** at [open.fda.gov/apis/authentication](https://open.fda.gov/apis/authentication/) (raises rate limit to 120,000 req/day).
- [ ] *(Optional — improves Socrata rate limits)* Create a free Socrata App Token on NYC Open Data (`SOCRATA_APP_TOKEN`).

## 4. Distribution Accounts (~15 mins) — **Zero-Ad Pull Engines**
- [ ] **n8n Creator Hub:** Sign up at [n8n.io/creators](https://n8n.io/creators/) and join the **n8n Affiliate Program** (30% recurring commission for 12 months on n8n Cloud referrals). Share your `N8N_AFFILIATE_URL`.
- [ ] **Cloudflare (Free Tier):** Create/use a Cloudflare account for free **Cloudflare Pages** (hosts `public-site/`) and **Cloudflare R2** (10GB free tier for DuckDB Parquet caches). Generate `CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`.

## 5. Secrets Delivery (Safe & Local)
Store the credentials in a local `.env` file (gitignored!) inside `/Users/tom/Documents/AI Projects/OpenReg Foundry/.env` (copy from `.env.example`), and add the same secrets to GitHub Repository Secrets for GitHub Actions:

```bash
APIFY_TOKEN=...
OPENFDA_API_KEY=...
SOCRATA_APP_TOKEN=...          # optional
NPM_TOKEN=...
CLOUDFLARE_API_TOKEN=...
CLOUDFLARE_ACCOUNT_ID=...
N8N_AFFILIATE_URL=...          # optional
APIFY_AFFILIATE_CODE=...       # optional
```

---

## 6. Stage 2 Setup (DO NOT DO YET — Only After Passing Day-14 / Day-45 Revenue Gate!)
Wait until the Day-14 / Day-45 executive report confirms repeat paid B2B demand before spending a euro on Stage 2:
- [ ] Register 1 domain (~€10/yr) for the graduated vertical SaaS (e.g., `predgraph.io` / `medradar.io`).
- [ ] Create a **Paddle** or **Polar.sh** Merchant of Record account (*note: Lemon Squeezy closed new sign-ups in 2026*).
- [ ] Provision a €10–€20/mo Hetzner EU NVMe VPS for DuckDB/Parquet SaaS serving + free Resend account for weekly watchlist email alerts.

---

## Ongoing Human Commitment After Setup
- **Weekly:** Read the 1-page Friday 16:00 CET Executive Report (2 minutes). Action required only if the **"Needs Human Action?"** box is non-empty.
- **Monthly (Days 11–14):** 10-minute check of Apify's self-billed monthly payout invoice in Console (`Development > Insights > Payouts`).
