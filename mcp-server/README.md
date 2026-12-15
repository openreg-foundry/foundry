# `@openreg-foundry/mcp-server`

Edge-metered Model Context Protocol (MCP) server exposing **5 zero-proxy regulatory & canonical public-data intelligence tools** directly to Claude Desktop, Cursor, Windsurf, and custom AI agents.

## Available Tools
1. `fda_510k_predicate_graph` — FDA 510(k) PDF predicate K/DEN/P extraction + MAUDE problem counts + recalls
2. `eu_eudamed_search` — EU EUDAMED UDI-DI devices & Economic Operator (SRN) lookup
3. `clinicaltrials_device_intel` — ClinicalTrials.gov v2 medical-device interventional studies
4. `cms_facility_deficiencies` — CMS nursing-home health deficiencies (`r5ix-sfxw`) joined with star ratings (`4pq5-n9py`)
5. `us_commercial_permits` — Unified NYC, Chicago, Austin, Seattle & SF Socrata commercial building permits

## Quick Start (Claude Desktop / Cursor)
```json
{
  "mcpServers": {
    "openreg-foundry": {
      "command": "npx",
      "args": ["-y", "@openreg-foundry/mcp-server"],
      "env": {
        "APIFY_TOKEN": "YOUR_APIFY_TOKEN"
      }
    }
  }
}
```
