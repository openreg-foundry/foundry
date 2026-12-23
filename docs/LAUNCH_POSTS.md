# Ready-to-Post Zero-Ad Distribution Writeups (Data-Backed)

All numbers below come directly from our real empirical dataset ([public-data/fda-510k-samd-benchmark-report.md](../public-data/fda-510k-samd-benchmark-report.md)): **207 unique FDA 510(k) clearances** across 8 AI Radiology & Patient-Monitoring Product Codes (`QIH`, `LLZ`, `QAS`, `DPS`, `MHX`, `POK`, `DRG`, `DQA`), **95.7% PDF predicate extraction rate (198/207)**, **327 unique cited predicates**, **164-day median review time**, and **4 linked recalls**.

---

## 1. Hacker News (`Show HN`)
**Title:** `Show HN: I parsed 207 FDA 510(k) Summary PDFs into a free searchable predicate graph`

**URL:** `https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/`

**First Comment:**
> `openFDA`'s public 510(k) JSON API is great for basic clearance metadata, but it doesn't include cited predicate devices—those only live inside individual CDRH 510(k) Summary PDFs (and sponsors who file a 21 CFR 807.93 Statement don't publish a summary PDF at all).
>
> Commercial MedTech predicate tools sit behind $15k–$50k/yr enterprise demos, so I built a zero-proxy Python parser (`pypdf` + regex + context scoring) that downloads official `accessdata.fda.gov/cdrh_docs` PDFs, extracts cited `K`/`DEN`/`P` predicate IDs with page numbers, filters self-references, and joins openFDA MAUDE passive-surveillance counts + RES recalls.
>
> To test extraction accuracy at scale, I ran it across 207 recent clearances in 8 AI Radiology & Patient-Monitoring Product Codes (`QAS`, `QIH`, `LLZ`, `POK`, `DQA`, `DRG`, `MHX`, `DPS`):
> - **198 / 207 (95.7%)** yielded structured predicate device trees directly from official PDFs
> - **327 unique predicate devices** mapped (with clickable reverse-ancestry search—e.g. `K170981` cited 5x, `K200760` & `K201555` cited 4x)
> - **164 days** median FDA review duration (received → decision) across the cohort
>
> Full CSV and benchmark report are open on GitHub (`https://github.com/openreg-foundry/foundry/tree/main/public-data`), and if you need to query any of the other 6,700+ FDA Product Codes programmatically or from Claude/Cursor, we also packaged it as an Apify Pay-Per-Event Actor ($0.02/record) and an npm MCP server (`npx -y @tom-openreg-foundry/mcp-server`). Would love feedback on edge cases in older scanned PDFs!

---

## 2. Reddit (`r/RegulatoryAffairs` & `r/meddev`)
**Title:** `I parsed 207 recent AI Radiology & Patient-Monitoring 510(k) Summary PDFs into a free searchable forward/reverse predicate graph (CSV + web explorer)`

**Body:**
> One of the most tedious parts of 510(k) predicate research is clicking through dozens of individual FDA 510(k) Summary PDFs just to build a predicate tree or check which newer devices cited an older clearance.
>
> I put together a free, searchable open dataset covering **207 recent clearances** across 8 high-activity SaMD / Radiology / Monitoring codes (`QAS`, `QIH`, `LLZ`, `POK`, `DQA`, `DRG`, `MHX`, `DPS`):
> - **Interactive Explorer (no login, click any predicate K-number for reverse search):** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/
> - **Downloadable CSV & summary report:** https://github.com/openreg-foundry/foundry/blob/main/public-data/fda-510k-samd-benchmark-report.md
>
> A few quick takeaways from the 207-clearance cohort:
> - **95.7% (198/207)** had extractable predicate trees directly from the official Summary PDFs (327 unique predicate IDs total).
> - **Median review time (received → decision):** 164 days.
> - Most-cited predicates in this sample included `K170981` (5x), `K200760` (4x), `K201555` (4x), `K212112` (4x), and `K201456` (4x).
> - **4 clearances** in the cohort have linked FDA RES recalls surfaced alongside the record.
>
> *(Informational public-data synthesis from openFDA & accessdata.fda.gov—not regulatory advice.)* Happy to run another product code batch if folks here have a specific 3-letter code they'd find useful!

---

## 3. LinkedIn (Short Data Post for MedTech / RA-QA)
> `openFDA` doesn't expose 510(k) predicate chains—they're locked inside individual FDA Summary PDFs.
>
> So we parsed **207 recent AI Radiology & Patient-Monitoring 510(k) Summary PDFs** (`QAS`, `QIH`, `LLZ`, `POK`, `DQA`, `DRG`, `MHX`, `DPS`) into a free, searchable predicate graph:
>
> • **95.7%** (198/207) predicate extraction directly from official FDA PDFs
> • **327** unique cited predicate devices (`K` / `DEN` / `P`) mapped with page citations
> • **164 days** median FDA clearance time across the cohort
> • Instant reverse-ancestry lookup (click any K-number to see every clearance citing it)
>
> Free interactive explorer (no signup): https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/
> Full open CSV + MCP server for custom product codes in the repo: https://github.com/openreg-foundry/foundry
