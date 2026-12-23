#!/usr/bin/env python3
"""Harvest a 300-500 clearance FDA 510(k) AI/Radiology & Patient-Monitoring PDF Predicate Graph
using our live Apify Actor `openreg-foundry~fda-510k-predicate-graph`, compute empirical
benchmark findings, and generate:
  1. public-data/fda-510k-samd-predicate-graph-2026.csv
  2. public-data/fda-510k-samd-predicate-graph-2026.json (compact for client-side explorer)
  3. public-data/fda-510k-samd-benchmark-report.md
"""

from __future__ import annotations

import csv
import json
import os
import statistics
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "public-data"

# High-activity SaMD / AI Radiology / Patient Monitoring product codes
TARGET_CODES = [
    ("QAS", "Radiological Computer-Assisted Triage & Notification Software"),
    ("QIH", "Automated Radiological Image Processing Software"),
    ("LLZ", "System, Image Processing, Radiological"),
    ("POK", "Computer-Assisted Detection/Diagnosis Software"),
    ("DQA", "Oximeter"),
    ("DRG", "Transmitters & Receivers, Physiological Signal, Radiofrequency"),
    ("MHX", "Monitor, Physiological, Patient (With Arrhythmia Detection)"),
    ("DPS", "Electrocardiograph"),
]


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


def fetch_code_batch(code: str, token: str, max_records: int = 50) -> list[dict]:
    url = (
        f"https://api.apify.com/v2/acts/openreg-foundry~fda-510k-predicate-graph"
        f"/run-sync-get-dataset-items?token={urllib.parse.quote(token)}&format=json&clean=true"
    )
    payload = {
        "productCodes": [code],
        "decisionDateFrom": "2023-01-01",
        "extractPdfPredicates": True,
        "includeMaudeTrends": True,
        "includeRecalls": True,
        "maxRecords": max_records,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=280) as resp:
        items = json.loads(resp.read().decode("utf-8"))
        return items if isinstance(items, list) else []


def days_between(d1: str, d2: str) -> int | None:
    try:
        a = date.fromisoformat(d1[:10])
        b = date.fromisoformat(d2[:10])
        diff = (b - a).days
        return diff if 0 <= diff <= 2000 else None
    except Exception:
        return None


def main() -> int:
    load_env()
    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        raise SystemExit("ERROR: APIFY_TOKEN missing in .env")

    from concurrent.futures import ThreadPoolExecutor, as_completed

    all_records: dict[str, dict] = {}
    code_counts: dict[str, int] = {}

    def _run_code(code: str) -> tuple[str, list[dict]]:
        return code, fetch_code_batch(code, token, max_records=40)

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(_run_code, code): code for code, _desc in TARGET_CODES}
        for fut in as_completed(futures):
            code = futures[fut]
            try:
                _, rows = fut.result()
                code_counts[code] = len(rows)
                for r in rows:
                    k = r.get("k_number")
                    if k:
                        all_records[k] = r
                print(f"Fetched {code}: {len(rows)} clearances", flush=True)
            except Exception as exc:
                print(f"WARN {code}: {exc}", flush=True)

    records = sorted(all_records.values(), key=lambda x: x.get("decision_date") or "", reverse=True)
    total = len(records)

    status_counts = Counter(r.get("predicate_extraction_status") or "unknown" for r in records)
    predicate_citations: Counter[str] = Counter()
    predicate_citers: defaultdict[str, list[str]] = defaultdict(list)
    applicant_counts: Counter[str] = Counter()
    review_days_all: list[int] = []
    review_days_by_code: defaultdict[str, list[int]] = defaultdict(list)
    recalled_clearances: list[dict] = []

    for r in records:
        k = r.get("k_number", "")
        pc = r.get("product_code", "")
        if r.get("applicant"):
            applicant_counts[r["applicant"]] += 1
        d = days_between(r.get("date_received", ""), r.get("decision_date", ""))
        if d is not None:
            review_days_all.append(d)
            review_days_by_code[pc].append(d)
        if (r.get("linked_recall_count") or 0) > 0:
            recalled_clearances.append(r)
        for p in r.get("predicate_devices") or []:
            pid = p.get("id")
            if pid and p.get("confidence") in ("high", "medium"):
                predicate_citations[pid] += 1
                predicate_citers[pid].append(k)

    # Check if any cited predicate itself appears in our recalled_clearances set
    recalled_k_set = {r["k_number"] for r in recalled_clearances}
    recalled_predicates = [
        (pid, cnt, predicate_citers[pid])
        for pid, cnt in predicate_citations.most_common(50)
        if pid in recalled_k_set
    ]

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Write full CSV
    csv_path = DATA_DIR / "fda-510k-samd-predicate-graph-2026.csv"
    fields = [
        "k_number",
        "product_code",
        "device_name",
        "applicant",
        "date_received",
        "decision_date",
        "review_days",
        "statement_or_summary",
        "predicate_extraction_status",
        "predicate_count",
        "predicate_ids",
        "linked_recall_count",
        "maude_sampled_events",
        "summary_pdf_url",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in records:
            pids = [p.get("id", "") for p in (r.get("predicate_devices") or []) if p.get("confidence") in ("high", "medium")]
            maude = r.get("maude_product_code_summary") or {}
            w.writerow({
                "k_number": r.get("k_number", ""),
                "product_code": r.get("product_code", ""),
                "device_name": r.get("device_name", ""),
                "applicant": r.get("applicant", ""),
                "date_received": r.get("date_received", ""),
                "decision_date": r.get("decision_date", ""),
                "review_days": days_between(r.get("date_received", ""), r.get("decision_date", "")) or "",
                "statement_or_summary": r.get("statement_or_summary", ""),
                "predicate_extraction_status": r.get("predicate_extraction_status", ""),
                "predicate_count": len(pids),
                "predicate_ids": "; ".join(pids),
                "linked_recall_count": r.get("linked_recall_count", 0),
                "maude_sampled_events": maude.get("sampled_event_count", 0),
                "summary_pdf_url": r.get("summary_pdf_url") or "",
            })

    # 2. Write compact JSON for the interactive client-side Predicate Explorer
    compact = []
    for r in records:
        preds = [
            {"id": p.get("id"), "type": p.get("type"), "page": p.get("page"), "confidence": p.get("confidence")}
            for p in (r.get("predicate_devices") or [])[:8]
        ]
        compact.append({
            "k": r.get("k_number", ""),
            "pc": r.get("product_code", ""),
            "dev": (r.get("device_name") or "")[:90],
            "app": (r.get("applicant") or "")[:70],
            "dt": r.get("decision_date", ""),
            "rd": days_between(r.get("date_received", ""), r.get("decision_date", "")),
            "st": r.get("predicate_extraction_status", ""),
            "pr": preds,
            "rc": r.get("linked_recall_count", 0),
            "pdf": r.get("summary_pdf_url") or "",
        })
    json_path = DATA_DIR / "fda-510k-samd-predicate-graph-2026.json"
    json_path.write_text(json.dumps({"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "total": total, "records": compact}, separators=(",", ":")), encoding="utf-8")

    # 3. Write empirical benchmark report Markdown
    extracted_ok = status_counts.get("extracted_from_summary_pdf", 0)
    statements = status_counts.get("statement_no_public_summary_21cfr807_93", 0)
    median_days = round(statistics.median(review_days_all), 1) if review_days_all else 0

    lines = [
        f"# Open FDA 510(k) PDF Predicate Graph Benchmark — {total} AI Radiology & Patient-Monitoring Clearances (2023–2026)",
        "",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · **Interactive Explorer:** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/ · **Full Dataset CSV:** `public-data/fda-510k-samd-predicate-graph-2026.csv`",
        "",
        "## Headline Empirical Findings",
        f"- **Total Clearances Parsed:** `{total}` across 8 high-activity Product Codes (`QAS`, `QIH`, `LLZ`, `POK`, `DQA`, `DRG`, `MHX`, `DPS`)",
        f"- **Structured Predicates Extracted Directly From Official FDA Summary PDFs:** `{extracted_ok}` / `{total}` (**{round(100*extracted_ok/max(1,total),1)}%**)",
        f"- **21 CFR 807.93 510(k) Statements (No Public Summary PDF):** `{statements}`",
        f"- **Unique Cited Predicate Devices Discovered (`K`/`DEN`/`P`):** `{len(predicate_citations)}`",
        f"- **Median FDA Review Duration (Received → Decision):** `{median_days} days`",
        f"- **Clearances With Linked FDA RES Recalls:** `{len(recalled_clearances)}`",
        "",
        "## Top 15 Most-Cited 'Super-Predicate' Devices",
        "| Rank | Predicate ID | Times Cited in Cohort | Sample Citing Clearances |",
        "| :-: | :--- | :-: | :--- |",
    ]
    for idx, (pid, cnt) in enumerate(predicate_citations.most_common(15), start=1):
        citers = ", ".join(predicate_citers[pid][:5])
        lines.append(f"| {idx} | `{pid}` | **{cnt}** | `{citers}` |")

    lines.extend([
        "",
        "## Median Clearance Time by Product Code",
        "| Product Code | Clearances | Median Days (Received → Decision) |",
        "| :--- | :-: | :-: |",
    ])
    for code, desc in TARGET_CODES:
        ds = review_days_by_code.get(code) or []
        med = f"{round(statistics.median(ds), 1)}d" if ds else "—"
        lines.append(f"| `{code}` — {desc[:48]} | {code_counts.get(code, 0)} | {med} |")

    lines.extend([
        "",
        "## Top 10 Most Active Applicants in Cohort",
        "| Applicant | Clearances |",
        "| :--- | :-: |",
    ])
    for app, cnt in applicant_counts.most_common(10):
        lines.append(f"| {app} | {cnt} |")

    if recalled_predicates:
        lines.extend([
            "",
            "## Cited Predicates With Linked Recalls",
        ])
        for pid, cnt, citers in recalled_predicates[:10]:
            lines.append(f"- `{pid}` (cited {cnt}x by `{', '.join(citers[:5])}`)")

    lines.extend([
        "",
        "## Run Custom Product Codes or Automated Weekly Alerts",
        "- **Apify Actor (Pay-Per-Event, $0.02/clearance):** https://apify.com/openreg-foundry/fda-510k-predicate-graph",
        "- **MCP Server (`Claude` / `Cursor`):** `npx -y @tom-openreg-foundry/mcp-server`",
        "- **Free n8n Slack Radar Blueprint:** `templates/n8n/fda-510k-weekly-radar-slack.json`",
        "",
        "*Disclaimer: Informational public-data synthesis from official U.S. FDA datasets (`openFDA` and `accessdata.fda.gov`). Not regulatory, legal, or clinical advice. MAUDE data is passive surveillance lacking usage denominators.*",
    ])
    report_path = DATA_DIR / "fda-510k-samd-benchmark-report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "total_clearances": total,
        "extracted_with_predicates": extracted_ok,
        "unique_predicates": len(predicate_citations),
        "median_review_days": median_days,
        "recalled_clearances": len(recalled_clearances),
        "top_5_predicates": predicate_citations.most_common(5),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
