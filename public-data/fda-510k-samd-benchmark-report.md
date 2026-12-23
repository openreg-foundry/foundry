# Open FDA 510(k) PDF Predicate Graph Benchmark — 207 AI Radiology & Patient-Monitoring Clearances (2023–2026)

**Generated:** 2026-12-23 13:31 UTC · **Interactive Explorer:** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/ · **Full Dataset CSV:** `public-data/fda-510k-samd-predicate-graph-2026.csv`

## Headline Empirical Findings
- **Total Unique Clearances Parsed:** `207` across 8 MedTech Product Codes
- **Structured Predicates Extracted Directly From Official FDA Summary PDFs:** `198` / `207` (**95.7%**)
- **21 CFR 807.93 510(k) Statements (No Public Summary PDF):** `2`
- **Unique Cited Predicate Devices Discovered (`K`/`DEN`/`P`):** `327`
- **Median FDA Review Duration (Received → Decision):** `164 days`
- **Clearances With Linked FDA RES Recalls:** `4`

## Top 15 Most-Cited 'Super-Predicate' Devices
| Rank | Predicate ID | Times Cited | Sample Citing Clearances |
| :-: | :--- | :-: | :--- |
| 1 | `K170981` | **5** | `K260032, K232231, K220034, K213253, K220437` |
| 2 | `K200760` | **4** | `K261368, K233342, K232156, K221564` |
| 3 | `K201555` | **4** | `K254161, K242342, K241245, K234141` |
| 4 | `K212112` | **4** | `K250569, K243252, K232161, K223013` |
| 5 | `K201456` | **4** | `K243305, K232512, K230812, K221260` |
| 6 | `K242018` | **3** | `K261552, K261569, K252984` |
| 7 | `K200941` | **3** | `K261368, K251151, K231837` |
| 8 | `K212616` | **3** | `K253884, K243614, K242130` |
| 9 | `K183105` | **3** | `K251964, K223427, K220649` |
| 10 | `K251406` | **3** | `K253578, K252970, K253265` |
| 11 | `K232035` | **2** | `K262940, K231010` |
| 12 | `K252366` | **2** | `K262765, K260906` |
| 13 | `K222320` | **2** | `K260454, K240620` |
| 14 | `K141963` | **2** | `K261307, K231010` |
| 15 | `K221321` | **2** | `K261307, K251670` |

## Breakdown & Median Review Time by Product Code
| Product Code | Clearances | Median Days (Received → Decision) |
| :--- | :-: | :-: |
| `QIH` — Automated Radiological Image Processing Software | 43 | 150d |
| `LLZ` — System, Image Processing, Radiological | 40 | 161.0d |
| `QAS` — Radiological Computer-Assisted Triage & Notification | 33 | 108d |
| `DPS` — Electrocardiograph | 30 | 238.5d |
| `MHX` — Physiological Patient Monitor (Arrhythmia Detection) | 18 | 199.0d |
| `POK` — Computer-Assisted Detection/Diagnosis Software | 17 | 154d |
| `DRG` — Physiological Signal Radiofrequency Transmitters & R | 13 | 154d |
| `DQA` — Oximeter | 13 | 221d |

## Top 10 Most Active Applicants
| Applicant | Clearances |
| :--- | :-: |
| Ever Fortune.Ai, Co., Ltd. | 6 |
| Aidoc Medical , Ltd. | 6 |
| Brainomix Limited | 6 |
| Masimo Corporation | 5 |
| Ischemaview, Inc. | 5 |
| AliveCor, Inc. | 4 |
| Ge Medical Systems Information Technologies, Inc. | 4 |
| Subtle Medical, Inc. | 4 |
| Philips Medizin Systeme Boeblingen GmbH | 4 |
| Brightheart | 3 |

## Run Custom Product Codes or Connect via MCP
- **Interactive Explorer:** https://openreg-foundry.pages.dev/fda-510k-predicate-explorer/
- **Apify Actor ($0.02/clearance):** https://apify.com/openreg-foundry/fda-510k-predicate-graph
- **MCP Server (Claude / Cursor):** `npx -y @tom-openreg-foundry/mcp-server`

*Disclaimer: Informational public-data synthesis from official U.S. FDA datasets (`openFDA` and `accessdata.fda.gov`). Not regulatory, legal, or clinical advice. MAUDE is passive surveillance lacking usage denominators.*
