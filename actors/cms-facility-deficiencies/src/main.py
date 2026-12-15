"""Apify PPE Actor entrypoint for CMS Health Deficiencies & Provider Quality Feed."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .normalizer import _get_ccn, normalize_deficiency_record

CMS_DEFICIENCIES_URL = "https://data.cms.gov/provider-data/api/1/datastore/query/r5ix-sfxw/0"
CMS_PROVIDERS_URL = "https://data.cms.gov/provider-data/api/1/datastore/query/4pq5-n9py/0"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


async def _fetch_provider_map(
    client: httpx.AsyncClient,
    ccns: list[str],
) -> dict[str, dict[str, Any]]:
    provider_map: dict[str, dict[str, Any]] = {}
    unique_ccns = list(dict.fromkeys(c for c in ccns if c))
    # Batch query CMS 4pq5-n9py in chunks of 25 CCNs
    for idx in range(0, len(unique_ccns), 25):
        chunk = unique_ccns[idx : idx + 25]
        body = {
            "conditions": [
                {
                    "property": "cms_certification_number_ccn",
                    "value": chunk,
                    "operator": "IN",
                }
            ],
            "limit": len(chunk),
        }
        try:
            resp = await client.post(CMS_PROVIDERS_URL, json=body, timeout=25.0)
            if resp.status_code == 200:
                for row in resp.json().get("results") or []:
                    ccn = _get_ccn(row)
                    if ccn:
                        provider_map[ccn] = row
        except httpx.HTTPError:
            continue
        await asyncio.sleep(0.15)
    return provider_map


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    states = [s.strip().upper() for s in (actor_input.get("states") or []) if s and s.strip()]
    severities = [s.strip().upper() for s in (actor_input.get("minSeverityCodes") or []) if s and s.strip()]
    survey_from = (actor_input.get("surveyDateFrom") or "").strip()
    enrich = bool(actor_input.get("enrichWithProviderInfo", True))
    max_records = max(1, min(int(actor_input.get("maxRecords", 100)), 1000))

    conditions: list[dict[str, Any]] = []
    if states:
        conditions.append({"property": "state", "value": states, "operator": "IN"})
    if severities:
        conditions.append({"property": "scope_severity_code", "value": severities, "operator": "IN"})
    if survey_from:
        conditions.append({"property": "survey_date", "value": survey_from, "operator": ">="})

    raw_rows: list[dict[str, Any]] = []
    offset = 0

    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        while len(raw_rows) < max_records:
            batch_limit = min(200, max_records - len(raw_rows))
            body: dict[str, Any] = {
                "limit": batch_limit,
                "offset": offset,
                "sorts": [{"property": "survey_date", "order": "desc"}],
            }
            if conditions:
                body["conditions"] = conditions

            resp = await client.post(CMS_DEFICIENCIES_URL, json=body, timeout=25.0)
            resp.raise_for_status()
            batch = resp.json().get("results") or []
            if not batch:
                break
            raw_rows.extend(batch)
            if len(batch) < batch_limit:
                break
            offset += batch_limit
            await asyncio.sleep(0.15)

        provider_map: dict[str, dict[str, Any]] = {}
        if enrich and raw_rows:
            provider_map = await _fetch_provider_map(client, [_get_ccn(r) for r in raw_rows])

    return [
        normalize_deficiency_record(row, provider_map.get(_get_ccn(row)))
        for row in raw_rows[:max_records]
    ]


async def main() -> None:
    try:
        from apify import Actor
    except ImportError:
        Actor = None

    if Actor is not None and os.getenv("APIFY_IS_AT_HOME") == "1":
        async with Actor:
            actor_input = await Actor.get_input() or {}
            await Actor.charge(event_name="apify-actor-start")
            records = await run_pipeline(actor_input)
            for rec in records:
                await Actor.push_data(rec, charged_event_name="cms-deficiency-record")
            Actor.log.info(f"Extracted {len(records)} CMS deficiency records.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"states": ["TX"], "maxRecords": 10}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
