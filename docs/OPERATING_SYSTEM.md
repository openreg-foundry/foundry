# OpenReg Foundry — 99% Autonomous Operating System

This document defines the closed-loop operating cadence that runs OpenReg Foundry autonomously via **Antigravity Scheduled Automations (`ops/automations/`)** and **GitHub Actions (`.github/workflows/`)**.

---

## 1. Autonomous Cadence

| Loop | Schedule | Trigger | Owner | Automated Action |
| :--- | :--- | :--- | :--- | :--- |
| **Synthetic Canary & Self-Heal** | Daily `06:00 CET` | GitHub Action + Antigravity Cron | `ops/canary.py` + Coding Subagent | Runs 1-record live checks on all 5 Actors + upstream APIs; checks HTTP status, schema integrity, and CU-to-PPE margin (<10%). On failure, opens a self-heal task, patches parser, runs `tests/`, and deploys. |
| **Support & Issue Triage** | Daily `12:00 CET` | Antigravity Cron | `ops/issue_triage.py` | Polls Apify Actor Issues & GitHub Issues; fetches `runId` logs; classifies `user_input_error` (auto-drafts corrected input JSON) vs `upstream_schema_drift` (queues self-heal) vs `billing_dispute` (escalates). |
| **Weekly Data & 5-Pipe Digest** | Monday `07:00 CET` | GitHub Action | `ops/weekly_digest.py` | Pulls weekly deltas across all 5 sources, updates `public-site/` sample tables + `llms.txt` + JSON-LD + public GitHub weekly CSVs, and validates all n8n/Clay templates. |
| **Portfolio Telemetry & Pruning** | Bi-weekly Wed `09:00 CET` | Antigravity Cron | `ops/portfolio_telemetry.py` | Queries Apify Store metrics, paid runs, MCP call volume, and GSC impressions. Flags <5-user duds for pruning and ranks top performers for expansion or Stage 2 SaaS graduation. |
| **Executive CEO Report** | Friday `16:00 CET` | Antigravity Cron | Coordinator Agent | Writes weekly report to `reports/weekly/YYYY-WW.md` summarizing revenue, margins, uptime, bugs self-healed, distribution shipped, and any rare 1% human decisions needed. |

---

## 2. Hard Guardrails & Escalation Policy
- **Auto-Approve Allowed:** Bug fixes passing full unit/contract tests, README/schema SEO refinements, new weekly sample CSV commits, new n8n/Clay templates, adding new Socrata cities that pass schema validation.
- **Requires Human Approval (Logged in Friday Report):**
  - Any monthly cloud/LLM spend projected above **\$50/mo** (hard kill at **\$100/mo**).
  - Changing live Apify PPE prices (triggers 14-day Apify notice lock).
  - Legal/ToS/disclaimer edits or tax/payout account changes.
  - Launching Stage 2 paid SaaS billing (Paddle/Polar.sh).
