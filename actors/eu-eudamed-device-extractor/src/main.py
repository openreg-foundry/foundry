"""Apify PPE Actor entrypoint for EU EUDAMED public JSON extractor."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .normalizer import normalize_eudamed_actor, normalize_eudamed_device

EUDAMED_API_BASE = "https://ec.europa.eu/tools/eudamed/api"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


async def _get_page(
    client: httpx.AsyncClient,
    url: str,
    params: dict[str, Any],
    retries: int = 3,
) -> dict[str, Any] | None:
    for attempt in range(retries):
        try:
            resp = await client.get(url, params=params, timeout=35.0)
            if resp.status_code == 404:
                print(f"EUDAMED 404: {resp.url}")
                return None
            if resp.status_code in (403, 429, 500, 502, 503, 504):
                print(f"EUDAMED HTTP {resp.status_code} (attempt {attempt + 1}): {resp.text[:200]}")
                await asyncio.sleep(2.0 * (2**attempt))
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as exc:
            print(f"EUDAMED HTTPError (attempt {attempt + 1}): {exc}")
            if attempt == retries - 1:
                return None
            await asyncio.sleep(2.0 * (2**attempt))
    return None


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    mode = (actor_input.get("mode") or "devices").strip().lower()
    query = (actor_input.get("searchQuery") or "").strip()
    country = (actor_input.get("countryIso2") or "").strip().upper()
    risk_class = (actor_input.get("riskClass") or "").strip().upper()
    max_records = max(1, min(int(actor_input.get("maxRecords", 50)), 500))

    if mode == "actors":
        endpoint = f"{EUDAMED_API_BASE}/actors"
        normalizer = normalize_eudamed_actor
    else:
        endpoint = f"{EUDAMED_API_BASE}/devices/udiDiData"
        normalizer = normalize_eudamed_device

    records: list[dict[str, Any]] = []
    page = 0
    page_size = max(10, min(50, max_records))

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://ec.europa.eu/tools/eudamed/",
    }
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        while len(records) < max_records:
            params: dict[str, Any] = {
                "page": page,
                "pageSize": page_size,
                "size": page_size,
                "iso2Code": "en",
                "languageIso2Code": "en",
            }
            if query:
                if mode == "actors":
                    params["name"] = query
                else:
                    params["tradeName"] = query
            if country:
                params["countryIso2Code"] = country
            if risk_class and mode == "devices":
                params["riskClassCode"] = risk_class

            payload = await _get_page(client, endpoint, params)
            if not payload:
                break

            items = payload.get("content") or payload.get("data") or payload.get("results") or []
            if not isinstance(items, list) or not items:
                break

            for item in items:
                if len(records) >= max_records:
                    break
                records.append(normalizer(item))

            if len(items) < page_size:
                break
            page += 1
            await asyncio.sleep(0.35)  # polite pacing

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
                await Actor.push_data(rec, charged_event_name="eudamed-record")
            Actor.log.info(f"Extracted {len(records)} EU EUDAMED records.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"mode": "devices", "searchQuery": "stent", "maxRecords": 5}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
