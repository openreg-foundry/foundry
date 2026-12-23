"""Apify PPE Actor entrypoint for Bulk PageSpeed Insights & Core Web Vitals Auditor."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from typing import Any

import httpx

from .parser import normalize_psi_response

PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openreg-foundry.pages.dev)"


def _normalize_url(raw: str) -> str:
    u = (raw or "").strip()
    if u and not u.startswith(("http://", "https://")):
        u = "https://" + u
    return u


async def _audit_single(
    client: httpx.AsyncClient,
    url: str,
    strategy: str,
    categories: list[str],
    api_key: str,
) -> dict[str, Any]:
    params: list[tuple[str, str]] = [("url", url), ("strategy", strategy)]
    for cat in categories:
        params.append(("category", cat))
    if api_key:
        params.append(("key", api_key))

    for attempt in range(2):
        try:
            resp = await client.get(PSI_ENDPOINT, params=params, timeout=60.0)
            if resp.status_code == 200:
                return normalize_psi_response(url, strategy, resp.json())
            if resp.status_code in (429, 500, 502, 503):
                await asyncio.sleep(2.5 * (attempt + 1))
                continue
            break
        except httpx.HTTPError:
            if attempt == 0:
                await asyncio.sleep(2.0)

    # Graceful fallback: measure direct HTTP TTFB/status/HTML SEO signals if PSI quota-limited
    t0 = time.perf_counter()
    try:
        r = await client.get(url, timeout=20.0, follow_redirects=True)
        ttfb_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        body = r.text[:250000]
        return {
            "url": url,
            "final_url": str(r.url),
            "strategy": strategy,
            "source": "http_fallback_psi_rate_limited",
            "http_status": r.status_code,
            "performance_score": None,
            "seo_score": None,
            "accessibility_score": None,
            "best_practices_score": None,
            "crux_overall_category": "UNAVAILABLE",
            "lcp_ms": None,
            "fcp_ms": None,
            "cls": None,
            "tbt_ms": None,
            "speed_index_ms": None,
            "ttfb_ms": ttfb_ms,
            "html_bytes": len(r.content),
            "has_viewport_meta": "viewport" in body.lower(),
            "has_title_tag": "<title" in body.lower(),
            "top_opportunities": [],
            "fetch_time": "",
        }
    except httpx.HTTPError as exc:
        return {"url": url, "strategy": strategy, "source": "error", "error": str(exc)}


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    raw_urls = actor_input.get("urls") or []
    max_urls = max(1, min(int(actor_input.get("maxUrls", 25)), 250))
    urls = [_normalize_url(u) for u in raw_urls if u and str(u).strip()][:max_urls]
    strat_mode = (actor_input.get("strategy") or "mobile").strip().lower()
    strategies = ["mobile", "desktop"] if strat_mode == "both" else [strat_mode if strat_mode in ("mobile", "desktop") else "mobile"]
    categories = [c.strip().lower() for c in (actor_input.get("categories") or ["performance", "seo", "accessibility", "best-practices"])]
    api_key = (actor_input.get("googleApiKey") or os.getenv("GOOGLE_PSI_API_KEY") or "").strip()

    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        for url in urls:
            for strat in strategies:
                rec = await _audit_single(client, url, strat, categories, api_key)
                results.append(rec)
                await asyncio.sleep(0.4)
    return results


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
                await Actor.push_data(rec, charged_event_name="pagespeed-audit")
            Actor.log.info(f"Completed {len(records)} PageSpeed/CWV audits.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"urls": ["https://openreg-foundry.pages.dev"]}
        print(json.dumps(await run_pipeline(raw_input), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
