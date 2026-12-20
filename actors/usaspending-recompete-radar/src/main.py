"""Apify PPE Actor entrypoint for USASpending.gov Federal Contract Awards & Recompete Radar."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .normalizer import normalize_award_record

USASPENDING_URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"

FIELDS = [
    "Award ID",
    "Recipient Name",
    "Award Amount",
    "Start Date",
    "End Date",
    "Awarding Agency",
    "Awarding Sub Agency",
    "NAICS Code",
    "PSC Code",
    "Description",
    "generated_internal_id",
]


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    keywords = [k.strip() for k in (actor_input.get("keywords") or []) if k and k.strip()]
    naics = [n.strip() for n in (actor_input.get("naicsCodes") or []) if n and n.strip()]
    agency = (actor_input.get("awardingAgency") or "").strip()
    min_amount = float(actor_input.get("minAwardAmountUsd", 250000))
    start_from = (actor_input.get("startDateFrom") or "2024-01-01").strip()
    end_to = (actor_input.get("endDateTo") or "2028-12-31").strip()
    expiring_within = int(actor_input.get("expiringWithinDays", 0))
    max_records = max(1, min(int(actor_input.get("maxRecords", 50)), 500))

    filters: dict[str, Any] = {
        "award_type_codes": ["A", "B", "C", "D"],
        "time_period": [{"start_date": start_from, "end_date": end_to}],
    }
    if keywords:
        filters["keywords"] = keywords
    if naics:
        filters["naics_codes"] = {"require": naics}
    if agency:
        filters["agencies"] = [{"type": "awarding", "tier": "toptier", "name": agency}]
    if min_amount > 0:
        filters["award_amounts"] = [{"lower_bound": min_amount}]

    records: list[dict[str, Any]] = []
    page = 1

    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"}) as client:
        while len(records) < max_records and page <= 10:
            body = {
                "fields": FIELDS,
                "filters": filters,
                "limit": min(100, max_records * 2 if expiring_within > 0 else max_records),
                "page": page,
                "sort": "Award Amount",
                "order": "desc",
            }
            resp = await client.post(USASPENDING_URL, json=body, timeout=30.0)
            resp.raise_for_status()
            payload = resp.json()
            rows = payload.get("results") or []
            if not rows:
                break

            for raw in rows:
                norm = normalize_award_record(raw)
                if expiring_within > 0:
                    dl = norm["days_until_expiration"]
                    if dl is None or dl < 0 or dl > expiring_within:
                        continue
                records.append(norm)
                if len(records) >= max_records:
                    break

            if not payload.get("page_metadata", {}).get("hasNext"):
                break
            page += 1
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
                await Actor.push_data(rec, charged_event_name="federal-award-record")
            Actor.log.info(f"Extracted {len(records)} USASpending contract award records.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"keywords": ["cybersecurity"], "maxRecords": 5}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
