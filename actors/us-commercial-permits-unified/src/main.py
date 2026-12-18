"""Apify PPE Actor entrypoint for Unified US Major-Metro Commercial Building Permits Feed."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .normalizer import CITY_CONFIGS, normalize_permit

USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


async def _fetch_city_permits(
    client: httpx.AsyncClient,
    city_key: str,
    min_valuation: float,
    commercial_only: bool,
    trade_filter: set[str],
    max_records: int,
) -> list[dict[str, Any]]:
    cfg = CITY_CONFIGS[city_key]
    params = {
        "$limit": max(100, min(1000, max_records * 15)),
        "$order": f"{cfg['order_field']} DESC",
    }

    try:
        resp = await client.get(cfg["endpoint"], params=params, timeout=25.0)
        resp.raise_for_status()
        rows = resp.json()
    except (httpx.HTTPError, ValueError):
        return []

    if not isinstance(rows, list):
        return []

    out: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        norm = normalize_permit(city_key, raw)
        if norm["estimated_valuation_usd"] < min_valuation:
            continue
        if commercial_only and not norm["is_commercial"]:
            continue
        if trade_filter and not (trade_filter.intersection(norm["inferred_trades"])):
            continue
        out.append(norm)
        if len(out) >= max_records:
            break
    return out


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    requested = [c.strip().lower() for c in (actor_input.get("cities") or list(CITY_CONFIGS.keys()))]
    cities = [c for c in requested if c in CITY_CONFIGS] or list(CITY_CONFIGS.keys())
    min_val = float(actor_input.get("minValuationUsd", 250000))
    commercial_only = bool(actor_input.get("commercialOnly", True))
    trade_filter = {t.strip().lower() for t in (actor_input.get("tradeFilter") or []) if t and t.strip()}
    max_per_city = max(1, min(int(actor_input.get("maxRecordsPerCity", 25)), 250))
    app_token = (actor_input.get("socrataAppToken") or os.getenv("SOCRATA_APP_TOKEN") or "").strip()

    headers = {"User-Agent": USER_AGENT}
    if app_token:
        headers["X-App-Token"] = app_token

    all_records: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers=headers) as client:
        for city_key in cities:
            city_records = await _fetch_city_permits(
                client=client,
                city_key=city_key,
                min_valuation=min_val,
                commercial_only=commercial_only,
                trade_filter=trade_filter,
                max_records=max_per_city,
            )
            all_records.extend(city_records)
            await asyncio.sleep(0.15)

    return all_records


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
                await Actor.push_data(rec, charged_event_name="normalized-permit-record")
            Actor.log.info(f"Extracted {len(records)} unified US commercial building permits.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"cities": ["chicago", "austin"], "maxRecordsPerCity": 5}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
