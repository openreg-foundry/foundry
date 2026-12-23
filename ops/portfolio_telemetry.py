#!/usr/bin/env python3
"""OpenReg Foundry — Portfolio Telemetry, Spend Guardrail & Weekly CEO Report Generator."""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTOR_SLUGS = [
    "fda-510k-predicate-graph",
    "clinicaltrials-device-intel",
    "cms-facility-deficiencies",
    "us-commercial-permits-unified",
    "usaspending-recompete-radar",
    "bulk-pagespeed-cwv-auditor",
    "rag-pdf-to-markdown-tables",
    "b2b-tech-stack-signals",
    "bulk-sitemap-rss-link-auditor",
]


def check_spend_guardrail(monthly_spend_usd: float) -> dict:
    soft_cap = float(os.getenv("MONTHLY_SPEND_ALERT_USD", "50"))
    hard_cap = float(os.getenv("MONTHLY_SPEND_HARD_CAP_USD", "100"))
    if monthly_spend_usd >= hard_cap:
        level = "HARD_PAUSE"
    elif monthly_spend_usd >= soft_cap:
        level = "SOFT_ALERT"
    else:
        level = "OK"
    return {
        "monthly_spend_usd": round(monthly_spend_usd, 2),
        "soft_cap_usd": soft_cap,
        "hard_cap_usd": hard_cap,
        "guardrail_status": level,
    }


def fetch_apify_actor_stats(token: str, username: str) -> list[dict]:
    stats = []
    for slug in ACTOR_SLUGS:
        actor_ref = f"{username}~{slug}"
        url = f"https://api.apify.com/v2/acts/{actor_ref}?token={token}"
        try:
            with urllib.request.urlopen(url, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8")).get("data") or {}
            st = data.get("stats") or {}
            stats.append({
                "slug": slug,
                "total_users": st.get("totalUsers", 0),
                "total_users_30d": st.get("totalUsers30Days", 0),
                "total_runs": st.get("totalRuns", 0),
                "public_actor_run_stats_30d": st.get("publicActorRunStats30Days") or {},
            })
        except (urllib.error.URLError, ValueError) as exc:
            stats.append({"slug": slug, "error": str(exc)})
    return stats


def render_weekly_report(stats: list[dict], spend: dict) -> str:
    now = datetime.now(timezone.utc)
    week_label = now.strftime("%Y-W%W")
    human_action = (
        "None — running autonomously within spend guardrails."
        if spend["guardrail_status"] == "OK"
        else f"ESCALATION: Spend guardrail triggered ({spend['guardrail_status']} at ${spend['monthly_spend_usd']})."
    )

    rows = []
    for s in stats:
        if "error" in s:
            rows.append(f"| `{s['slug']}` | — | — | Not deployed / API unreachable |")
        else:
            rows.append(
                f"| `{s['slug']}` | {s.get('total_users_30d', 0)} | {s.get('total_runs', 0)} | Active |"
            )

    return "\n".join([
        f"# OpenReg Foundry — Weekly Executive Report ({week_label})",
        "",
        f"**Generated:** {now.strftime('%Y-%m-%d %H:%M UTC')}",
        f"**Spend Guardrail:** `{spend['guardrail_status']}` (${spend['monthly_spend_usd']} / ${spend['soft_cap_usd']} alert / ${spend['hard_cap_usd']} hard cap)",
        f"**Needs Human Action?** {human_action}",
        "",
        "## Portfolio Telemetry",
        "| Actor | 30d Users | Total Runs | Status |",
        "| :--- | :---: | :---: | :--- |",
        *rows,
        "",
    ])


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def main() -> int:
    load_env()
    parser = argparse.ArgumentParser(description="Generate OpenReg Foundry telemetry & CEO report.")
    parser.add_argument("--spend", type=float, default=1.0, help="Current month estimated cloud/LLM spend in USD.")
    parser.add_argument("--write-report", action="store_true", help="Write markdown report into reports/weekly/.")
    args = parser.parse_args()

    token = os.getenv("APIFY_TOKEN", "").strip()
    username = os.getenv("APIFY_USERNAME", "openreg-foundry").strip()
    spend = check_spend_guardrail(args.spend)
    stats = fetch_apify_actor_stats(token, username) if token else [{"slug": s, "error": "APIFY_TOKEN unset"} for s in ACTOR_SLUGS]
    md = render_weekly_report(stats, spend)
    print(md)

    if args.write_report:
        week_file = ROOT / "reports" / "weekly" / f"{datetime.now(timezone.utc).strftime('%Y-W%W')}.md"
        week_file.parent.mkdir(parents=True, exist_ok=True)
        week_file.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
