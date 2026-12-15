"""Apify PPE Actor entrypoint for ClinicalTrials.gov API v2 Device Trial Intel."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .normalizer import has_device_intervention, normalize_device_trial

CT_API_URL = "https://clinicaltrials.gov/api/v2/studies"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    query_term = (actor_input.get("queryTerm") or "medical device").strip()
    sponsor = (actor_input.get("sponsor") or "").strip()
    statuses = [s.strip().upper() for s in (actor_input.get("statuses") or []) if s and s.strip()]
    device_only = bool(actor_input.get("deviceInterventionsOnly", True))
    max_records = max(1, min(int(actor_input.get("maxRecords", 50)), 500))

    records: list[dict[str, Any]] = []
    page_token: str | None = None

    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        while len(records) < max_records:
            params: dict[str, Any] = {
                "query.term": query_term,
                "pageSize": min(100, max_records * 2 if device_only else max_records),
            }
            if sponsor:
                params["query.spons"] = sponsor
            if statuses:
                params["filter.overallStatus"] = ",".join(statuses)
            if page_token:
                params["pageToken"] = page_token

            resp = await client.get(CT_API_URL, params=params, timeout=25.0)
            resp.raise_for_status()
            payload = resp.json()

            studies = payload.get("studies") or []
            if not studies:
                break

            for study in studies:
                if device_only and not has_device_intervention(study):
                    continue
                records.append(normalize_device_trial(study))
                if len(records) >= max_records:
                    break

            page_token = payload.get("nextPageToken")
            if not page_token:
                break
            await asyncio.sleep(0.2)

    return records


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
                await Actor.push_data(rec, charged_event_name="device-trial-record")
            Actor.log.info(f"Extracted {len(records)} medical-device clinical trial records.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"queryTerm": "AI radiology", "maxRecords": 5}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
