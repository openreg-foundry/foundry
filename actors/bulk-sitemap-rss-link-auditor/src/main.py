"""Apify PPE Actor entrypoint for Bulk Sitemap, RSS Feed & Broken Link SEO Auditor."""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from typing import Any

import httpx

from .parsers import parse_rss_or_atom, parse_sitemap_xml

USER_AGENT = "OpenRegFoundry/1.0 (+https://openreg-foundry.pages.dev)"


def _ensure_url(raw: str) -> str:
    s = (raw or "").strip()
    if s and not s.startswith(("http://", "https://")):
        s = "https://" + s
    return s


async def _check_url(client: httpx.AsyncClient, url: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        resp = await client.get(url, timeout=15.0, follow_redirects=True)
        ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "http_status": resp.status_code,
            "is_broken": resp.status_code >= 400,
            "redirect_count": len(resp.history),
            "final_url": str(resp.url),
            "latency_ms": ms,
        }
    except httpx.HTTPError as exc:
        return {
            "http_status": None,
            "is_broken": True,
            "redirect_count": 0,
            "final_url": url,
            "error": str(exc),
        }


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    mode = (actor_input.get("mode") or "sitemap").strip().lower()
    targets = [_ensure_url(t) for t in (actor_input.get("targets") or []) if t and str(t).strip()]
    check_status = bool(actor_input.get("checkHttpStatusOnSitemap", False))
    max_items = max(1, min(int(actor_input.get("maxItems", 100)), 2000))

    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        if mode == "sitemap":
            queue = []
            for t in targets:
                queue.append(t if t.endswith(".xml") else t.rstrip("/") + "/sitemap.xml")
            seen_sitemaps: set[str] = set()
            while queue and len(results) < max_items and len(seen_sitemaps) < 25:
                sm_url = queue.pop(0)
                if sm_url in seen_sitemaps:
                    continue
                seen_sitemaps.add(sm_url)
                try:
                    resp = await client.get(sm_url, timeout=20.0)
                    if resp.status_code != 200:
                        continue
                    children, entries = parse_sitemap_xml(resp.text)
                    queue.extend(children)
                    for e in entries:
                        if len(results) >= max_items:
                            break
                        if check_status:
                            e.update(await _check_url(client, e["url"]))
                        results.append(e)
                except Exception:
                    continue
        elif mode == "rss":
            for feed_url in targets:
                if len(results) >= max_items:
                    break
                try:
                    resp = await client.get(feed_url, timeout=20.0)
                    resp.raise_for_status()
                    items = parse_rss_or_atom(resp.text, feed_url)
                    for it in items:
                        if len(results) >= max_items:
                            break
                        results.append(it)
                except Exception as exc:
                    results.append({"mode": "rss", "url": feed_url, "error": str(exc)})
        else:
            for url in targets[:max_items]:
                check = await _check_url(client, url)
                results.append({"mode": "audit_urls", "url": url, "title": "", "published_or_lastmod": "", **check})
                await asyncio.sleep(0.05)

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
                await Actor.push_data(rec, charged_event_name="audited-url-item")
            Actor.log.info(f"Completed {len(records)} sitemap/RSS/link items.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"mode": "sitemap", "targets": ["https://openreg-foundry.pages.dev/sitemap.xml"]}
        print(json.dumps(await run_pipeline(raw_input), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
