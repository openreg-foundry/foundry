# Step-by-Step Founder Setup Guide (~35–45 Minutes Total)

Follow these 4 guides in order. **Never paste secret tokens directly into chat**—instead, paste them into the local `.env` file I already created for you at:

`/Users/tom/Documents/AI Projects/OpenReg Foundry/.env` *(already gitignored so it will never be pushed to GitHub)*.

When you finish, just save `.env` and tell me **"tokens are ready"**.

---

## Guide 1: Apify Creator Account (\$1/mo Plan + \$500 Credits) — ~15 mins

This powers hosting, billing, Pay-Per-Event metering, and your EU B2B monthly payouts.

1. **Create your account:** Go to [https://console.apify.com/sign-up](https://console.apify.com/sign-up) and sign up (email/password or GitHub).
2. **Pick your public username (`APIFY_USERNAME`):**
   - Go to **Settings → Account** (left sidebar) and set your username to something clean and brandable (e.g., `openreg-foundry` or `openreg`).
   - Copy that exact username into `APIFY_USERNAME=` in `.env`.
3. **Enroll in the \$1/mo Creator Plan (for \$500 platform credits):**
   - Go to [https://apify.com/creators](https://apify.com/creators) (or **Billing → Subscription** inside Console) and activate the **Creator Plan** (\$1/mo, includes \$500 in credits over 6 months).
4. **Accept Store Publishing Terms & Complete Payout / KYC:**
   - In the left sidebar, go to **Development → Insights → Payouts** (or **Store → Monetization**).
   - Accept the **Apify Store Publishing Terms**.
   - Complete **Identity Verification (KYC/AML)** and submit your tax profile:
     - If operating as an **EU VAT-registered business** (e.g., NL eenmanszaak/BV): enter your EU VAT number for clean EU B2B reverse-charge invoices from Apify Technologies s.r.o. (Czech Republic).
     - If operating as an **individual**: fill out the standard personal/W-8BEN tax form.
   - Connect **Wise** (recommended for EU/EUR lowest fees) or **PayPal** (\$20 minimum payout).
5. **Create your API Token (`APIFY_TOKEN`):**
   - Go to **Settings → API & Integrations** ([https://console.apify.com/account/integrations](https://console.apify.com/account/integrations)).
   - Under **Personal API tokens**, copy the default token (or click **+ Create a new token**, name it `openreg-ai-agent`).
   - Paste it into `APIFY_TOKEN=` in `.env`.
6. *(Optional — 1 min)* **Grab your Apify Affiliate Code (`APIFY_AFFILIATE_CODE`):**
   - Join at [https://apify.com/partners/affiliate](https://apify.com/partners/affiliate) and copy your referral code into `APIFY_AFFILIATE_CODE=` so I embed it in every free n8n workflow and GitHub README.

---

## Guide 2: GitHub Organization + npm Publish Token — ~10 mins

This lets me push the codebase, run daily CI/canary GitHub Actions, publish `@openreg-foundry/mcp-server` to npm, and register it on `registry.modelcontextprotocol.io`.

### Part A — GitHub Organization & Access
1. **Create a free GitHub Organization:**
   - Log into [https://github.com](https://github.com) → click the **`+`** icon (top right) → **New organization** → pick **Create a free organization**.
   - Name it to match your Apify username if available (e.g., `openreg-foundry` or `openreg-data`).
   - Paste the exact org slug into `GH_ORG=` in `.env`.
2. **Give me CLI access (pick ONE of the two options below):**
   - **Option 1 (Easiest — 30 seconds in Terminal):** Open Terminal on your Mac and run:
     ```bash
     gh auth login
     ```
     Choose `GitHub.com` → `HTTPS` → `Login with a web browser` and complete the browser login. (If you do this, you can leave `GH_TOKEN=` blank in `.env`.)
   - **Option 2 (Token in `.env`):** Go to [https://github.com/settings/personal-access-tokens/new](https://github.com/settings/personal-access-tokens/new) → **Resource owner:** select your new org → **Repository access:** `All repositories` → **Permissions:** `Administration: Read & Write`, `Contents: Read & Write`, `Issues: Read & Write`, `Workflows: Read & Write`, `Secrets: Read & Write` → Generate token → paste into `GH_TOKEN=` in `.env`.

### Part B — npm Account & Publish Token
1. **Create/log into npm:** Go to [https://www.npmjs.com/signup](https://www.npmjs.com/signup) and enable 2FA (Authenticator app recommended).
2. **Create a matching npm Organization (Free for public packages):**
   - Click your profile avatar (top right) → **Add Organization** → name it the same as your GitHub org (e.g., `openreg-foundry`) → pick **Unlimited public packages (Free)**.
3. **Generate an Automation Token (`NPM_TOKEN`):**
   - Click your profile avatar → **Access Tokens** → **Generate New Token** → select **Granular Access Token**.
   - Name: `openreg-mcp-publish` · Expiration: `90 days` (or max allowed) · Packages & Scopes: **Read and write** on your org scope (`@openreg-foundry`) · check **Bypass two-factor authentication** (automation) if prompted.
   - Copy the `npm_...` token and paste it into `NPM_TOKEN=` in `.env`.

---

## Guide 3: Free Official Public API Keys — ~3 mins

1. **openFDA API Key (`OPENFDA_API_KEY`) — Required (Free, 120,000 req/day):**
   - Go to [https://open.fda.gov/apis/authentication/](https://open.fda.gov/apis/authentication/).
   - Enter your email address and click **Get API Key**.
   - Open the email from `openFDA`, copy the 40-character key, and paste it into `OPENFDA_API_KEY=` in `.env`.
2. *(Optional — 2 mins)* **Socrata App Token (`SOCRATA_APP_TOKEN`) — Free:**
   - Go to [https://data.cityofnewyork.us/profile/edit/developer_settings](https://data.cityofnewyork.us/profile/edit/developer_settings) (free NYC Open Data login) → **Create New App Token** → paste into `SOCRATA_APP_TOKEN=` in `.env`. *(Actors still work without it, just with lower burst limits.)*

---

## Guide 4: Zero-Ad Distribution Accounts (n8n + Cloudflare) — ~12 mins

### Part A — n8n Creator Hub & Affiliate Link (`N8N_AFFILIATE_URL`)
1. **n8n Creator Profile:** Go to [https://n8n.io/creators/](https://n8n.io/creators/) and create a Creator profile so we can publish our free workflow templates (`templates/n8n/*.json`) directly into the n8n template library.
2. **n8n Affiliate Program (30% recurring for 12 months):**
   - Sign up at [https://n8n.io/affiliates/](https://n8n.io/affiliates/) (PartnerStack).
   - Once approved, copy your personal referral URL (e.g., `https://n8n.partnerlinks.io/...`) and paste it into `N8N_AFFILIATE_URL=` in `.env`. *(If approval takes 24–48h, leave it blank for now—I can patch it in later automatically.)*

### Part B — Cloudflare Free Tier (Hosts `public-site/` + `llms.txt` + R2 Storage)
1. **Sign up / Log in:** Go to [https://dash.cloudflare.com](https://dash.cloudflare.com) (Free plan is \$0/mo).
2. **Copy your Account ID (`CLOUDFLARE_ACCOUNT_ID`):**
   - On the dashboard home screen (or inside **Workers & Pages**), look on the right-hand sidebar for **Account ID** → click **Copy** → paste into `CLOUDFLARE_ACCOUNT_ID=` in `.env`.
3. **Create an API Token (`CLOUDFLARE_API_TOKEN`):**
   - Go to [https://dash.cloudflare.com/profile/api-tokens](https://dash.cloudflare.com/profile/api-tokens) → click **Create Token** → **Create Custom Token**.
   - Name: `openreg-foundry-deploy`
   - Under **Permissions**, add:
     - `Account` → `Cloudflare Pages` → `Edit`
     - `Account` → `Workers R2 Storage` → `Edit`
   - Click **Continue to summary** → **Create Token** → copy the token and paste it into `CLOUDFLARE_API_TOKEN=` in `.env`.

---

## How to Hand Everything Back to Me (Safely!)

1. Open `/Users/tom/Documents/AI Projects/OpenReg Foundry/.env` in any text editor (VS Code, TextEdit, Cursor, etc.).
2. Paste each value right after the `=` sign (no quotes needed) and **Save** the file.
3. **Do NOT paste the secret tokens in our chat.** Simply reply here with:
   > **"tokens are ready"** *(plus let me know if you want me to install the daily/weekly Antigravity background crons right away, and confirm whether you completed `gh auth login` or used `GH_TOKEN`)*.

### What Happens Next (100% Autonomous)
As soon as you say **"tokens are ready"**, I will:
1. Validate all tokens and update namespace placeholders (`openreg-foundry` → your actual `APIFY_USERNAME` / `GH_ORG`).
2. Run **live end-to-end smoke tests** against real FDA 510(k) PDFs, EUDAMED, ClinicalTrials.gov, CMS, and Socrata endpoints.
3. Install `apify-cli` and deploy all 5 Actors via `apify push` (and tell you the exact 2-minute Apify Console click to lock in Pay-Per-Event slugs if Console UI confirmation is needed).
4. Push the repository + public weekly sample repos to your GitHub org and sync GitHub Actions secrets.
5. Publish `@<your-org>/mcp-server` to npm and prepare the Official MCP Registry submission.
6. Deploy `public-site/` + `llms.txt` to Cloudflare Pages.
7. Install the daily canary and Friday 16:00 CET Executive CEO Report crons so the business runs 99% autonomously from Day 1.
