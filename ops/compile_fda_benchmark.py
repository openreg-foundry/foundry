#!/usr/bin/env python3
"""Compile the FDA 510(k) PDF Predicate Graph open dataset & benchmark report from all
completed/streamed Apify Cloud datasets of `fda-510k-predicate-graph` (zero wasted re-runs!)."""

from __future__ import annotations

import csv
import json
import os
import shutil
import statistics
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "public-data"
EXPLORER_DIR = ROOT / "public-site" / "fda-510k-predicate-explorer"

CODE_LABELS = {
    "QAS": "Radiological Computer-Assisted Triage & Notification Software",
    "QIH": "Automated Radiological Image Processing Software",
    "LLZ": "System, Image Processing, Radiological",
    "POK": "Computer-Assisted Detection/Diagnosis Software",
    "DQA": "Oximeter",
    "DRG": "Physiological Signal Radiofrequency Transmitters & Receivers",
    "MHX": "Physiological Patient Monitor (Arrhythmia Detection)",
    "DPS": "Electrocardiograph",
}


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
    tok = os.getenv("APIFY_TOKEN", "").strip()
    assert tok, "APIFY_TOKEN missing"

    runs = json.loads(
        urllib.request.urlopen(
            f"https://api.apify.com/v2/acts/9lJ4cou0cWD3g0DVg/runs?token={tok}&desc=true&limit=25",
            timeout=25,
        ).read()
    )["data"]["items"]

    all_records: dict[str, dict] = {}
    datasets_read = 0
    for r in runs:
        ds = r.get("defaultDatasetId")
        if not ds:
            continue
        info = json.loads(
            urllib.request.urlopen(f"https://api.apify.com/v2/datasets/{ds}?token={tok}", timeout=20).read()
        )["data"]
        if (info.get("itemCount") or 0) <= 1:
            continue
        items = json.loads(
            urllib.request.urlopen(
                f"https://api.apify.com/v2/datasets/{ds}/items?token={tok}&clean=true&limit=500",
                timeout=30,
            ).read()
        )
        datasets_read += 1
        for item in items:
            k = item.get("k_number")
            if k:
                all_records[k] = item

    records = sorted(all_records.values(), key=lambda x: x.get("decision_date") or "", reverse=True)
    total = len(records)

    status_counts = Counter(r.get("predicate_extraction_status") or "unknown" for r in records)
    predicate_citations: Counter[str] = Counter()
    predicate_citers: defaultdict[str, list[str]] = defaultdict(list)
    applicant_counts: Counter[str] = Counter()
    code_counts: Counter[str] = Counter()
    review_days_all: list[int] = []
    review_days_by_code: defaultdict[str, list[int]] = defaultdict(list)
    recalled_clearances: list[dict] = []

    for r in records:
        k = r.get("k_number", "")
        pc = r.get("product_code", "")
        if pc:
            code_counts[pc] += 1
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

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXPLORER_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Full CSV
    csv_path = DATA_DIR / "fda-510k-samd-predicate-graph-2026.csv"
    fields = [
        "k_number", "product_code", "device_name", "applicant",
        "date_received", "decision_date", "review_days", "statement_or_summary",
        "predicate_extraction_status", "predicate_count", "predicate_ids",
        "linked_recall_count", "maude_sampled_events", "summary_pdf_url",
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

    # 2. Compact Explorer JSON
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
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    json_path = DATA_DIR / "fda-510k-samd-predicate-graph-2026.json"
    json_path.write_text(json.dumps({"generated_utc": now_str, "total": total, "records": compact}, separators=(",", ":")), encoding="utf-8")
    shutil.copy2(json_path, EXPLORER_DIR / "data.json")

    # 3. Markdown Benchmark Report
    extracted_ok = status_counts.get("extracted_from_summary_pdf", 0)
    statements = status_counts.get("statement_no_public_summary_21cfr807_93", 0)
    median_days = round(statistics.median(review_days_all), 1) if review_days_all else 0

    lines = [
        f"# Open FDA 510(k) PDF Predicate Graph Benchmark — {total} AI Radiology & Patient-Monitoring Clearances (2023–2026)",
        "",
        f"**Generated:** {now_str} · **Interactive Explorer:** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/ · **Full Dataset CSV:** `public-data/fda-510k-samd-predicate-graph-2026.csv`",
        "",
        "## Headline Empirical Findings",
        f"- **Total Unique Clearances Parsed:** `{total}` across {len(code_counts)} MedTech Product Codes",
        f"- **Structured Predicates Extracted Directly From Official FDA Summary PDFs:** `{extracted_ok}` / `{total}` (**{round(100*extracted_ok/max(1,total),1)}%**)",
        f"- **21 CFR 807.93 510(k) Statements (No Public Summary PDF):** `{statements}`",
        f"- **Unique Cited Predicate Devices Discovered (`K`/`DEN`/`P`):** `{len(predicate_citations)}`",
        f"- **Median FDA Review Duration (Received → Decision):** `{median_days} days`",
        f"- **Clearances With Linked FDA RES Recalls:** `{len(recalled_clearances)}`",
        "",
        "## Top 15 Most-Cited 'Super-Predicate' Devices",
        "| Rank | Predicate ID | Times Cited | Sample Citing Clearances |",
        "| :-: | :--- | :-: | :--- |",
    ]
    for idx, (pid, cnt) in enumerate(predicate_citations.most_common(15), start=1):
        lines.append(f"| {idx} | `{pid}` | **{cnt}** | `{', '.join(predicate_citers[pid][:5])}` |")

    lines.extend([
        "",
        "## Breakdown & Median Review Time by Product Code",
        "| Product Code | Clearances | Median Days (Received → Decision) |",
        "| :--- | :-: | :-: |",
    ])
    for pc, cnt in code_counts.most_common():
        ds = review_days_by_code.get(pc) or []
        med = f"{round(statistics.median(ds), 1)}d" if ds else "—"
        lines.append(f"| `{pc}` — {CODE_LABELS.get(pc, '')[:52]} | {cnt} | {med} |")

    lines.extend([
        "",
        "## Top 10 Most Active Applicants",
        "| Applicant | Clearances |",
        "| :--- | :-: |",
    ])
    for app, cnt in applicant_counts.most_common(10):
        lines.append(f"| {app} | {cnt} |")

    lines.extend([
        "",
        "## Run Custom Product Codes or Connect via MCP",
        "- **Interactive Explorer:** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/",
        "- **Apify Actor ($0.02/clearance):** https://apify.com/openreg-foundry/fda-510k-predicate-graph",
        "- **MCP Server (Claude / Cursor):** `npx -y @tom-openreg-foundry/mcp-server`",
        "",
        "*Disclaimer: Informational public-data synthesis from official U.S. FDA datasets (`openFDA` and `accessdata.fda.gov`). Not regulatory, legal, or clinical advice. MAUDE is passive surveillance lacking usage denominators.*",
    ])
    (DATA_DIR / "fda-510k-samd-benchmark-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "datasets_read": datasets_read,
        "total_unique_clearances": total,
        "extracted_with_predicates": extracted_ok,
        "extraction_rate_pct": round(100 * extracted_ok / max(1, total), 1),
        "unique_predicates": len(predicate_citations),
        "median_review_days": median_days,
        "recalled_clearances": len(recalled_clearances),
        "by_code": dict(code_counts),
        "top_5_predicates": predicate_citations.most_common(5),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
