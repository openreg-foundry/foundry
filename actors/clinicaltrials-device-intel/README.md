# ClinicalTrials.gov Medical Device Trials & Sponsor Pipeline Intel

Structured **Medical Device clinical trial intelligence** built on the official `clinicaltrials.gov/api/v2/studies` REST API. Designed to pair directly with our **FDA 510(k) Predicate Graph** and **EU EUDAMED** extractors for MedTech competitive intelligence, regulatory diligence, and VC/PE pipeline tracking.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `device-trial-record`: \$0.01 per normalized medical-device trial record

## What It Extracts
- NCT ID, brief & official title, lead sponsor & sponsor class (`INDUSTRY`, `NIH`, `OTHER`)
- Explicit `DEVICE` intervention list + comparator arms + primary outcome measures
- Enrollment count, primary completion date, FDA-regulated device flag (`isFdaRegulatedDevice`), and posted results / serious-adverse-event summary counts.
