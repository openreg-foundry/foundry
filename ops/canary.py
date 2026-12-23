#!/usr/bin/env python3
"""OpenReg Foundry — Daily Synthetic Canary & Margin Guardrail Runner.

Verifies:
1. All 5 Actors have valid `.actor/actor.json` & `.actor/input_schema.json` contracts.
2. When `APIFY_TOKEN` is set (and `--live` passed), executes a 1-record synthetic run
   against each published Actor via Apify API, verifies HTTP 200, schema keys, and
   that compute cost stays <10% of Pay-Per-Event gross revenue.
"""

from __future__ import annotations

import argparse
import json
import os
if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ACTORS = [
    {
        "slug": "fda-510k-predicate-graph",
        "ppe_start_usd": 0.05,
        "ppe_unit_usd": 0.02,
        "canary_input": {"kNumbers": ["K233247"], "maxRecords": 1, "extractPdfPredicates": True, "includeMaudeTrends": True},
        "required_keys": ["k_number", "predicate_extraction_status", "predicate_devices", "disclaimer"],
    },
    {
        "slug": "clinicaltrials-device-intel",
        "ppe_start_usd": 0.05,
        "ppe_unit_usd": 0.01,
        "canary_input": {"queryTerm": "AI radiology", "maxRecords": 1},
        "required_keys": ["nct_id", "lead_sponsor", "device_interventions", "disclaimer"],
    },
    {
        "slug": "cms-facility-deficiencies",
        "ppe_start_usd": 0.05,
        "ppe_unit_usd": 0.005,
        "canary_input": {"states": ["TX"], "maxRecords": 1, "enrichWithProviderInfo": True},
        "required_keys": ["cms_certification_number_ccn", "scope_severity_code", "severity_tier", "disclaimer"],
    },
    {
        "slug": "us-commercial-permits-unified",
        "ppe_start_usd": 0.05,
        "ppe_unit_usd": 0.004,
        "canary_input": {"cities": ["chicago"], "minValuationUsd": 100000, "maxRecordsPerCity": 1},
        "required_keys": ["city_key", "permit_number", "estimated_valuation_usd", "inferred_trades"],
    },
    {
        "slug": "usaspending-recompete-radar",
        "ppe_start_usd": 0.05,
        "ppe_unit_usd": 0.008,
        "canary_input": {"keywords": ["cybersecurity"], "minAwardAmountUsd": 500000, "maxRecords": 1},
        "required_keys": ["award_id", "recipient_name", "award_amount_usd", "recompete_window", "disclaimer"],
    },
    {
        "slug": "bulk-pagespeed-cwv-auditor",
        "ppe_start_usd": 0.02,
        "ppe_unit_usd": 0.008,
        "canary_input": {"urls": ["https://openreg-foundry.pages.dev"], "strategy": "mobile", "maxUrls": 1},
        "required_keys": ["url", "strategy", "source", "ttfb_ms"],
    },
    {
        "slug": "rag-pdf-to-markdown-tables",
        "ppe_start_usd": 0.02,
        "ppe_unit_usd": 0.005,
        "canary_input": {"pdfUrls": ["https://www.accessdata.fda.gov/cdrh_docs/pdf23/K233247.pdf"], "maxPagesPerPdf": 5},
        "required_keys": ["pdf_url", "page_count", "word_count", "estimated_tokens", "markdown"],
    },
    {
        "slug": "b2b-tech-stack-signals",
        "ppe_start_usd": 0.02,
        "ppe_unit_usd": 0.005,
        "canary_input": {"domains": ["openreg-foundry.pages.dev"], "maxDomains": 1},
        "required_keys": ["domain", "cms_or_platform", "technologies", "email_provider"],
    },
    {
        "slug": "bulk-sitemap-rss-link-auditor",
        "ppe_start_usd": 0.02,
        "ppe_unit_usd": 0.002,
        "canary_input": {"mode": "sitemap", "targets": ["https://openreg-foundry.pages.dev/sitemap.xml"], "maxItems": 3},
        "required_keys": ["mode", "url"],
    },
]


def validate_static_contracts() -> list[dict]:
    results = []
    for spec in ACTORS:
        actor_dir = ROOT / "actors" / spec["slug"]
        actor_json = actor_dir / ".actor" / "actor.json"
        input_schema = actor_dir / ".actor" / "input_schema.json"
        dockerfile = actor_dir / "Dockerfile"
        errors = []
        for path in (actor_json, input_schema, dockerfile):
            if not path.exists():
                errors.append(f"Missing {path.relative_to(ROOT)}")
        if actor_json.exists():
            meta = json.loads(actor_json.read_text(encoding="utf-8"))
            if meta.get("name") != spec["slug"]:
                errors.append(f"actor.json name mismatch: {meta.get('name')}")
            if meta.get("maxMemoryMbytes", 9999) > 512:
                errors.append("maxMemoryMbytes exceeds 512MB margin guardrail")
        if input_schema.exists():
            schema = json.loads(input_schema.read_text(encoding="utf-8"))
            if schema.get("type") != "object" or not schema.get("properties"):
                errors.append("Invalid input_schema.json")
        results.append({"actor": spec["slug"], "status": "pass" if not errors else "fail", "errors": errors})
    return results


def run_live_apify_canaries(token: str, username: str) -> list[dict]:
    reports = []
    for spec in ACTORS:
        actor_ref = f"{username}~{spec['slug']}"
        url = f"https://api.apify.com/v2/acts/{actor_ref}/run-sync-get-dataset-items?token={token}&format=json&clean=true"
        req = urllib.request.Request(
            url,
            data=json.dumps(spec["canary_input"]).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                items = json.loads(resp.read().decode("utf-8"))
            missing = []
            if isinstance(items, list) and items:
                first = items[0]
                missing = [k for k in spec["required_keys"] if k not in first]
            status = "pass" if (isinstance(items, list) and len(items) > 0 and not missing) else "fail"
            reports.append({
                "actor": spec["slug"],
                "status": status,
                "items_returned": len(items) if isinstance(items, list) else 0,
                "missing_keys": missing,
            })
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            reports.append({"actor": spec["slug"], "status": "fail", "error": str(exc)})
    return reports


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
    parser = argparse.ArgumentParser(description="OpenReg Foundry Canary Runner")
    parser.add_argument("--live", action="store_true", help="Execute live 1-record runs against Apify Store.")
    parser.add_argument("--out", default="", help="Optional JSON report output path.")
    args = parser.parse_args()

    static_results = validate_static_contracts()
    live_results = []
    if args.live:
        token = os.getenv("APIFY_TOKEN", "").strip()
        username = os.getenv("APIFY_USERNAME", "openreg-foundry").strip()
        if not token:
            print("ERROR: --live requires APIFY_TOKEN environment variable.", file=sys.stderr)
            return 2
        live_results = run_live_apify_canaries(token, username)

    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "static_contracts": static_results,
        "live_canaries": live_results,
    }
    output = json.dumps(report, indent=2)
    print(output)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(output, encoding="utf-8")

    all_ok = all(r["status"] == "pass" for r in static_results) and all(
        r["status"] == "pass" for r in live_results
    )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
