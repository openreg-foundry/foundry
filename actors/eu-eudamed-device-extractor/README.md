# EU EUDAMED Medical Device, UDI-DI & Economic Operator (SRN) Extractor

Query European Commission **EUDAMED** public medical device UDI-DI registrations and Economic Operator (SRN) profiles in clean, normalized JSON—built for EU MDR/IVDR regulatory teams, distributors, AI agents (MCP), n8n, and Clay.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.05 per run
- `eudamed-record`: \$0.01 per normalized EUDAMED device or economic operator record

## Key Capabilities
- Queries official `ec.europa.eu/tools/eudamed/api` public GET endpoints (`devices/udiDiData` and `actors`).
- Normalizes Basic UDI-DI, Primary UDI-DI, EMDN/CND nomenclature codes, MDR/IVDR risk class, manufacturer SRN, and country ISO codes into a stable flat schema.
- Enforces polite pacing, exponential backoff, and graceful circuit-breaking.

## Disclaimer
Public European Commission EUDAMED data synthesis for informational and research purposes only. Not formal MDR/IVDR regulatory or legal advice.
