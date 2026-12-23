#!/usr/bin/env python3
"""OpenReg Foundry — Weekly Public Sample Digest & GEO Micro-Site Generator.

Pulls fresh truncated sample datasets from all 4 published Apify Actors,
writes public CSVs & Markdown digest into `public-data/`, and regenerates
`public-site/index.html` and `public-site/llms.txt` with real live sample tables
and Dataset/SoftwareApplication JSON-LD for Google + LLM/GEO indexing.
"""

from __future__ import annotations

import csv
import html
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "public-data"
SITE_DIR = ROOT / "public-site"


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


def run_actor_sync(slug: str, payload: dict, token: str, username: str) -> list[dict]:
    actor_ref = f"{username}~{slug}"
    url = (
        f"https://api.apify.com/v2/acts/{urllib.parse.quote(actor_ref)}"
        f"/run-sync-get-dataset-items?token={urllib.parse.quote(token)}&format=json&clean=true"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        items = json.loads(resp.read().decode("utf-8"))
        return items if isinstance(items, list) else []


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            flat = {}
            for f in fields:
                v = row.get(f, "")
                if isinstance(v, (list, dict)):
                    v = json.dumps(v, ensure_ascii=False)
                flat[f] = v
            writer.writerow(flat)


def _esc(val) -> str:
    return html.escape(str(val if val is not None else ""))


def build_site_html(
    updated_iso: str,
    fda_rows: list[dict],
    permits_rows: list[dict],
    cms_rows: list[dict],
    trials_rows: list[dict],
) -> str:
    fda_trs = "\n".join(
        f"<tr><td><code>{_esc(r.get('k_number'))}</code></td>"
        f"<td>{_esc(r.get('product_code'))}</td>"
        f"<td>{_esc((r.get('device_name') or '')[:60])}</td>"
        f"<td>{_esc((r.get('applicant') or '')[:42])}</td>"
        f"<td><code>{_esc(', '.join(p.get('id','') for p in (r.get('predicate_devices') or [])[:3]) or r.get('predicate_extraction_status'))}</code></td></tr>"
        for r in fda_rows[:8]
    )

    permit_trs = "\n".join(
        f"<tr><td>{_esc(r.get('city_label'))}</td>"
        f"<td>{_esc(r.get('issue_date'))}</td>"
        f"<td>${int(float(r.get('estimated_valuation_usd') or 0)):,}</td>"
        f"<td>{_esc((r.get('address') or '')[:42])}</td>"
        f"<td><code>{_esc(', '.join(r.get('inferred_trades') or []))}</code></td></tr>"
        for r in permits_rows[:8]
    )

    cms_trs = "\n".join(
        f"<tr><td>{_esc(r.get('provider_name'))}</td>"
        f"<td>{_esc(r.get('state'))}</td>"
        f"<td>{_esc(r.get('survey_date'))}</td>"
        f"<td><code>{_esc(r.get('scope_severity_code'))}</code> ({_esc(r.get('severity_tier'))})</td>"
        f"<td>{_esc(r.get('overall_rating') or '—')}★</td></tr>"
        for r in cms_rows[:6]
    )

    trials_trs = "\n".join(
        f"<tr><td><code>{_esc(r.get('nct_id'))}</code></td>"
        f"<td>{_esc((r.get('lead_sponsor') or '')[:42])}</td>"
        f"<td>{_esc((r.get('brief_title') or '')[:64])}</td>"
        f"<td>{_esc(r.get('overall_status'))}</td>"
        f"<td>{_esc(r.get('primary_completion_date') or '—')}</td></tr>"
        for r in trials_rows[:6]
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenReg Foundry — FDA 510(k) Predicate Graphs, ClinicalTrials, CMS &amp; Commercial Permits API/MCP</title>
  <meta name="description" content="Zero-proxy FDA 510(k) PDF predicate graphs, ClinicalTrials.gov device trials, CMS healthcare deficiencies, and unified US commercial building permits via Apify Pay-Per-Event &amp; MCP." />
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@graph": [
      {{
        "@type": "SoftwareApplication",
        "name": "OpenReg Foundry MCP Server (@tom-openreg-foundry/mcp-server)",
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Cross-platform",
        "url": "https://openreg-foundry.pages.dev",
        "softwareVersion": "1.0.0",
        "offers": {{
          "@type": "Offer",
          "price": "0.05",
          "priceCurrency": "USD"
        }}
      }},
      {{
        "@type": "Dataset",
        "name": "OpenReg Foundry Weekly Public Regulatory & Commercial Permit Sample Digest",
        "description": "Weekly updated sample extracts from official U.S. FDA 510(k) Summary PDFs, ClinicalTrials.gov API v2, CMS Provider Data Catalog, and Socrata municipal commercial permits.",
        "dateModified": "{updated_iso}",
        "creator": {{"@type": "Organization", "name": "OpenReg Foundry", "url": "https://github.com/openreg-foundry/foundry"}}
      }}
    ]
  }}
  </script>
  <style>
    :root {{ --bg:#0b0f14; --panel:#131a22; --border:#233040; --text:#e6edf3; --muted:#8b9bb0; --accent:#38bdf8; --ok:#34d399; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family: ui-sans-serif, system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); line-height:1.6; }}
    main {{ max-width: 1080px; margin: 0 auto; padding: 44px 24px 80px; }}
    header {{ border-bottom: 1px solid var(--border); padding-bottom: 24px; margin-bottom: 32px; }}
    .badge {{ display:inline-block; font-size:12px; letter-spacing:.06em; text-transform:uppercase; color:var(--ok); border:1px solid rgba(52,211,153,.35); padding:4px 10px; border-radius:999px; margin-bottom:12px; }}
    h1 {{ font-size: clamp(1.9rem, 4vw, 2.7rem); margin:0 0 10px; letter-spacing:-.02em; }}
    h2 {{ font-size: 1.3rem; margin: 36px 0 12px; }}
    p.lead {{ color:var(--muted); font-size:1.05rem; max-width: 780px; margin:0; }}
    .grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:16px; margin: 24px 0 36px; }}
    .card {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:18px; display:flex; flex-direction:column; justify-content:space-between; }}
    .card h3 {{ font-size:1.02rem; margin:0 0 8px; }}
    .card p {{ font-size:.9rem; color:var(--muted); margin:0 0 12px; }}
    .meta {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.78rem; color:var(--accent); }}
    table {{ width:100%; border-collapse:collapse; background:var(--panel); border:1px solid var(--border); border-radius:10px; overflow:hidden; font-size:.86rem; margin-bottom:12px; }}
    th, td {{ padding:10px 12px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }}
    th {{ background:#0f151d; color:var(--muted); font-weight:600; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size:.82rem; color:#bae6fd; }}
    pre {{ background:#070a0e; border:1px solid var(--border); border-radius:10px; padding:16px; overflow-x:auto; font-size:.85rem; }}
    footer {{ margin-top:48px; padding-top:20px; border-top:1px solid var(--border); color:var(--muted); font-size:.84rem; }}
    a {{ color:var(--accent); text-decoration:none; }}
    a:hover {{ text-decoration:underline; }}
    .small {{ color:var(--muted); font-size:.85rem; }}
  </style>
</head>
<body>
  <main>
    <header>
      <span class="badge">Live Public APIs · Zero Proxies · Pay-Per-Event &amp; MCP Ready</span>
      <h1>OpenReg Foundry</h1>
      <p class="lead">Structured regulatory &amp; canonical public-data pipelines for MedTech RA/QA teams, AI agents (MCP), n8n workflows, and Clay enrichment tables. Updated weekly from official government APIs &amp; PDFs.</p>
      <p class="small" style="margin-top:10px;">Last automated refresh: <code>{_esc(updated_iso)}</code> · <a href="/fda-510k-predicate-explorer/"><strong>Interactive 510(k) Predicate Explorer</strong></a> · <a href="https://apify.com/openreg-foundry">Apify Store Profile</a> · <a href="https://github.com/openreg-foundry/foundry">GitHub &amp; n8n Templates</a> · <a href="/llms.txt">llms.txt</a></p>
    </header>

    <section class="grid">
      <article class="card">
        <div>
          <h3><a href="https://apify.com/openreg-foundry/fda-510k-predicate-graph">FDA 510(k) PDF Predicate Graph</a></h3>
          <p>Extracts cited predicate K/DEN/P numbers &amp; page snippets directly from FDA 510(k) Summary PDFs, flags 21 CFR 807.93 Statements, and joins MAUDE counts &amp; recalls.</p>
        </div>
        <div class="meta">$0.05 start + $0.02/record</div>
      </article>
      <article class="card">
        <div>
          <h3><a href="https://apify.com/openreg-foundry/clinicaltrials-device-intel">ClinicalTrials.gov Device Intel</a></h3>
          <p>Filters ClinicalTrials.gov API v2 strictly to Medical Device interventional trials with sponsors, completion dates, and serious adverse event counts.</p>
        </div>
        <div class="meta">$0.05 start + $0.01/record</div>
      </article>
      <article class="card">
        <div>
          <h3><a href="https://apify.com/openreg-foundry/cms-facility-deficiencies">CMS Facility Deficiencies</a></h3>
          <p>Joins CMS Nursing Home Health Deficiencies (<code>r5ix-sfxw</code>) with Star Ratings &amp; Contact info (<code>4pq5-n9py</code>), flagging Immediate Jeopardy (J–L).</p>
        </div>
        <div class="meta">$0.05 start + $0.005/record</div>
      </article>
      <article class="card">
        <div>
          <h3><a href="https://apify.com/openreg-foundry/us-commercial-permits-unified">US Commercial Permits Feed</a></h3>
          <p>Normalizes NYC, Chicago, Austin, Seattle &amp; SF Socrata Open Data APIs into one commercial lead schema with deterministic trade tagging.</p>
        </div>
        <div class="meta">$0.05 start + $0.004/record</div>
      </article>
    </section>

    <section>
      <h2>Connect Any MCP Agent (Claude Desktop / Cursor)</h2>
      <pre>{{
  "mcpServers": {{
    "openreg-foundry": {{
      "command": "npx",
      "args": ["-y", "@tom-openreg-foundry/mcp-server"],
      "env": {{ "APIFY_TOKEN": "YOUR_APIFY_TOKEN" }}
    }}
  }}
}}</pre>
    </section>

    <section>
      <h2>Live Sample: FDA 510(k) PDF-Extracted Predicate Graph (Product Codes QAS / QIH / DQA)</h2>
      <table>
        <thead><tr><th>510(k)</th><th>Code</th><th>Device Name</th><th>Applicant</th><th>Extracted Predicates (PDF)</th></tr></thead>
        <tbody>{fda_trs}</tbody>
      </table>
      <p class="small">Need full historical runs or custom product codes? <a href="https://apify.com/openreg-foundry/fda-510k-predicate-graph">Run FDA 510(k) Predicate Graph on Apify →</a></p>

      <h2>Live Sample: Recent High-Value US Commercial Building Permits (&ge;$250k)</h2>
      <table>
        <thead><tr><th>Metro</th><th>Issued</th><th>Valuation</th><th>Address</th><th>Inferred Trades</th></tr></thead>
        <tbody>{permit_trs}</tbody>
      </table>
      <p class="small">Automate daily pulls into Clay, HubSpot, or Slack: <a href="https://apify.com/openreg-foundry/us-commercial-permits-unified">Run Unified US Commercial Permits on Apify →</a></p>

      <h2>Live Sample: CMS Actual Harm &amp; Immediate Jeopardy Deficiencies (Joined w/ Star Ratings)</h2>
      <table>
        <thead><tr><th>Facility</th><th>State</th><th>Survey Date</th><th>Scope / Severity</th><th>Rating</th></tr></thead>
        <tbody>{cms_trs}</tbody>
      </table>
      <p class="small"><a href="https://apify.com/openreg-foundry/cms-facility-deficiencies">Run CMS Facility Deficiencies on Apify →</a></p>

      <h2>Live Sample: Active Medical Device Clinical Trials (ClinicalTrials.gov API v2)</h2>
      <table>
        <thead><tr><th>NCT ID</th><th>Lead Sponsor</th><th>Study Title</th><th>Status</th><th>Est. Completion</th></tr></thead>
        <tbody>{trials_trs}</tbody>
      </table>
      <p class="small"><a href="https://apify.com/openreg-foundry/clinicaltrials-device-intel">Run ClinicalTrials Device Intel on Apify →</a></p>
    </section>

    <footer>
      <strong>Disclaimer:</strong> OpenReg Foundry synthesizes official public government records (U.S. FDA openFDA &amp; CDRH PDFs, NIH ClinicalTrials.gov, CMS Provider Data Catalog, municipal Socrata open-data portals) for informational and research use only. Outputs are not legal, regulatory, financial, or clinical advice. FDA MAUDE data is passive surveillance lacking usage denominators and cannot establish device failure rates.
    </footer>
  </main>
</body>
</html>
"""


def build_llms_txt(updated_iso: str) -> str:
    return f"""# OpenReg Foundry — Machine-Readable Dataset & MCP Index (llms.txt)

> Zero-proxy, agent-native regulatory & canonical public-data intelligence tools built exclusively on official government REST APIs and public regulatory PDFs.
> Last refreshed: {updated_iso}

## MCP Server (Claude, Cursor, Windsurf, Custom Agents)
- npm Package: `@tom-openreg-foundry/mcp-server` (`npx -y @tom-openreg-foundry/mcp-server`)
- Registry Name: `io.github.openreg-foundry/openreg-mcp`
- Auth: Requires `APIFY_TOKEN` (Pay-Per-Event metered at the edge via Apify API)
- GitHub & Free n8n/Clay Templates: https://github.com/openreg-foundry/foundry

## Live Published Apify Actors (Pay-Per-Event w/ Store Discounts)
1. **FDA 510(k) Predicate Graph, MAUDE & Recall Intel**
   - URL: https://apify.com/openreg-foundry/fda-510k-predicate-graph
   - Actor ID: `openreg-foundry~fda-510k-predicate-graph`
   - Moat: Extracts structured predicate K/DEN/P numbers & page citations from official FDA 510(k) Summary PDFs, flags 21 CFR 807.93 Statements, aggregates passive-surveillance MAUDE problem counts, joins FDA recalls.
2. **ClinicalTrials.gov Medical Device Trials & Pipeline**
   - URL: https://apify.com/openreg-foundry/clinicaltrials-device-intel
   - Actor ID: `openreg-foundry~clinicaltrials-device-intel`
   - Moat: Filters ClinicalTrials.gov API v2 strictly to DEVICE interventional studies with sponsors, completion dates, and serious adverse event counts.
3. **CMS Healthcare Facility Deficiencies & Star Ratings**
   - URL: https://apify.com/openreg-foundry/cms-facility-deficiencies
   - Actor ID: `openreg-foundry~cms-facility-deficiencies`
   - Moat: Joins CMS `r5ix-sfxw` health deficiencies (G-I Actual Harm, J-L Immediate Jeopardy) with `4pq5-n9py` star ratings, beds, ownership, and phone numbers.
4. **Unified US Major-Metro Commercial Building Permits**
   - URL: https://apify.com/openreg-foundry/us-commercial-permits-unified
   - Actor ID: `openreg-foundry~us-commercial-permits-unified`
   - Moat: Normalizes official Socrata APIs across NYC, Chicago, Austin, Seattle & San Francisco into one commercial lead schema with deterministic trade tagging (HVAC, Solar, Electrical, Plumbing, TI).

## Disclaimer
Informational public-data synthesis only. Not legal, regulatory, financial, or clinical advice. FDA MAUDE data is passive surveillance lacking usage denominators.
"""


def main() -> int:
    load_env()
    token = os.getenv("APIFY_TOKEN", "").strip()
    username = os.getenv("APIFY_USERNAME", "openreg-foundry").strip()
    if not token:
        raise SystemExit("ERROR: APIFY_TOKEN missing in .env")

    updated_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    fda_rows = run_actor_sync(
        "fda-510k-predicate-graph",
        {"productCodes": ["QAS", "QIH", "DQA"], "decisionDateFrom": "2024-01-01", "extractPdfPredicates": True, "includeMaudeTrends": True, "maxRecords": 8},
        token,
        username,
    )
    permits_rows = run_actor_sync(
        "us-commercial-permits-unified",
        {"cities": ["chicago", "austin", "seattle", "nyc", "san_francisco"], "minValuationUsd": 250000, "commercialOnly": True, "maxRecordsPerCity": 2},
        token,
        username,
    )
    cms_rows = run_actor_sync(
        "cms-facility-deficiencies",
        {"states": ["TX", "FL", "CA"], "minSeverityCodes": ["G", "H", "I", "J", "K", "L"], "surveyDateFrom": "2025-01-01", "enrichWithProviderInfo": True, "maxRecords": 6},
        token,
        username,
    )
    trials_rows = run_actor_sync(
        "clinicaltrials-device-intel",
        {"queryTerm": "AI radiology", "statuses": ["RECRUITING", "ACTIVE_NOT_RECRUITING"], "deviceInterventionsOnly": True, "maxRecords": 6},
        token,
        username,
    )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(
        DATA_DIR / "fda-510k-sample.csv",
        fda_rows,
        ["k_number", "product_code", "device_name", "applicant", "decision_date", "predicate_extraction_status", "predicate_count", "predicate_devices", "summary_pdf_url"],
    )
    write_csv(
        DATA_DIR / "commercial-permits-sample.csv",
        permits_rows,
        ["city_label", "permit_number", "issue_date", "estimated_valuation_usd", "address", "contractor_or_applicant", "owner_name", "inferred_trades"],
    )
    write_csv(
        DATA_DIR / "cms-deficiencies-sample.csv",
        cms_rows,
        ["cms_certification_number_ccn", "provider_name", "state", "survey_date", "scope_severity_code", "severity_tier", "overall_rating", "telephone_number"],
    )
    write_csv(
        DATA_DIR / "clinicaltrials-device-sample.csv",
        trials_rows,
        ["nct_id", "lead_sponsor", "brief_title", "overall_status", "enrollment_count", "primary_completion_date", "device_interventions", "source_url"],
    )

    digest_md = "\n".join([
        f"# OpenReg Foundry — Weekly Public Sample Digest ({updated_iso})",
        "",
        "Automated weekly extracts from our 4 live, zero-proxy public-data Actors:",
        f"- **FDA 510(k) PDF Predicate Graph:** {len(fda_rows)} clearances (`public-data/fda-510k-sample.csv`)",
        f"- **US Commercial Building Permits (≥$250k):** {len(permits_rows)} permits (`public-data/commercial-permits-sample.csv`)",
        f"- **CMS Healthcare Facility Deficiencies (G–L):** {len(cms_rows)} citations (`public-data/cms-deficiencies-sample.csv`)",
        f"- **ClinicalTrials.gov Medical Device Trials:** {len(trials_rows)} studies (`public-data/clinicaltrials-device-sample.csv`)",
        "",
        "Run full custom queries via Apify Store (https://apify.com/openreg-foundry) or MCP (`npx -y @tom-openreg-foundry/mcp-server`).",
    ])
    (DATA_DIR / "weekly-digest.md").write_text(digest_md + "\n", encoding="utf-8")

    (SITE_DIR / "index.html").write_text(
        build_site_html(updated_iso, fda_rows, permits_rows, cms_rows, trials_rows),
        encoding="utf-8",
    )
    (SITE_DIR / "llms.txt").write_text(build_llms_txt(updated_iso), encoding="utf-8")

    print(
        json.dumps(
            {
                "updated": updated_iso,
                "counts": {
                    "fda_510k": len(fda_rows),
                    "commercial_permits": len(permits_rows),
                    "cms_deficiencies": len(cms_rows),
                    "clinicaltrials_device": len(trials_rows),
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
