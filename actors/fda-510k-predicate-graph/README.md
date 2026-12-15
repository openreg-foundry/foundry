# FDA 510(k) Predicate Graph, MAUDE Trends & Recall Intelligence

Extract **structured predicate device trees (`K/DEN/P` numbers)** directly from official FDA 510(k) Summary PDFs, detect `21 CFR 807.93` 510(k) Statements, join **openFDA MAUDE problem-code trends** and **FDA RES recalls**, and output clean, citation-backed JSON for MedTech RA/QA teams, AI agents (MCP), n8n, and Clay.

## Why Use This Instead of Raw `openFDA` Wrappers?
- **PDF Predicate Extraction:** `openFDA` JSON omits cited predicate devices. This Actor downloads official FDA `cdrh_docs` Summary PDFs, isolates predicate sections, extracts cited `K`, `DEN`, and `P` numbers with page citations, and filters out self-references.
- **21 CFR 807.93 Transparency:** Explicitly flags `statement_no_public_summary` when a sponsor filed a 510(k) Statement instead of a public Summary PDF.
- **MAUDE Passive-Surveillance Rollups:** Aggregates recent MAUDE report counts and top device problem categories per Product Code without statistically invalid "failure rate %" claims.
- **Zero-Proxy Speed & Reliability:** 100% official US federal endpoints (`api.fda.gov` & `accessdata.fda.gov`) running in 256 MB RAM.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `enriched-510k-record`: \$0.02 per enriched 510(k) clearance record

## Sample Output
```json
{
  "k_number": "K231290",
  "device_name": "Example AI Radiology Triage Software",
  "applicant": "Acme MedTech Inc.",
  "product_code": "QAS",
  "decision_date": "2023-09-14",
  "decision_description": "Substantially Equivalent",
  "statement_or_summary": "Summary",
  "summary_pdf_url": "https://www.accessdata.fda.gov/cdrh_docs/pdf23/K231290.pdf",
  "predicate_extraction_status": "extracted_from_summary_pdf",
  "predicate_devices": [
    {
      "id": "K210455",
      "type": "510k",
      "page": 2,
      "confidence": "high",
      "context_snippet": "Substantial equivalence is claimed to primary predicate K210455..."
    }
  ],
  "maude_product_code_summary": {
    "product_code": "QAS",
    "total_events_sampled": 142,
    "top_device_problems": [{"problem": "Software Problem", "count": 48}]
  },
  "linked_recalls": [],
  "disclaimer": "Informational public-data synthesis from official FDA sources. Not regulatory, legal, or clinical advice. MAUDE is passive surveillance data without a usage denominator and cannot establish incidence or failure rates."
}
```

## Disclaimer
All data is sourced from public U.S. FDA datasets (`openFDA` and `accessdata.fda.gov`). MAUDE is a passive surveillance system subject to under-reporting and lacks total device-usage denominators; outputs report raw event counts and problem trends only. Not legal, regulatory, or clinical advice.
