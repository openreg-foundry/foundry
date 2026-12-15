# Antigravity Scheduled Automation Sidecars (`ops/automations/`)

These ready-to-install `sidecar.json` templates run OpenReg Foundry's autonomous operating loops on your local machine using Antigravity's built-in cron scheduler (`builtin: "schedule"`).

Once your `.env` tokens are in place, I can install and enable these directly into `~/.gemini/config/sidecars/` so the business runs 99% autonomously:

1. **`daily-canary.sidecar.json`** — Every day at `06:00 Europe/Amsterdam`: runs `ops/canary.py --live`, diagnoses any upstream schema drift, patches & tests regressions, and deploys fixes automatically.
2. **`weekly-ceo-report.sidecar.json`** — Every Friday at `16:00 Europe/Amsterdam`: runs `ops/portfolio_telemetry.py --write-report`, checks spend guardrails, summarizes paid runs/users/self-heals, and logs any rare 1% human decisions needed.
3. **`biweekly-portfolio-optimizer.sidecar.json`** — Every other Wednesday at `09:00 Europe/Amsterdam`: analyzes Apify Store + MCP + n8n telemetry, optimizes schemas/READMEs on top performers, prunes dead utilities, and checks Stage 2 SaaS graduation triggers.
