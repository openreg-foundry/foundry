"""Apify PPE Actor entrypoint for B2B Website Tech Stack, Shopify & DNS Buying Signals."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .detector import analyze_html_and_headers, clean_domain, detect_email_provider

DOH_URL = "https://cloudflare-dns.com/dns-query"
USER_AGENT = "Mozilla/5.0 (compatible; OpenRegFoundry/1.0; +https://openreg-foundry.pages.dev)"


async def _doh_query(client: httpx.AsyncClient, name: str, qtype: str) -> list[str]:
    try:
        resp = await client.get(
            DOH_URL,
            params={"name": name, "type": qtype},
            headers={"Accept": "application/dns-json"},
            timeout=10.0,
        )
        if resp.status_code != 200:
            return []
        return [str(a.get("data", "")).strip('"') for a in (resp.json().get("Answer") or []) if a.get("data")]
    except Exception:
        return []


async def _enrich_domain(
    client: httpx.AsyncClient,
    raw_domain: str,
    check_dns: bool,
    probe_shopify: bool,
) -> dict[str, Any]:
    domain = clean_domain(raw_domain)
    if not domain:
        return {"domain": raw_domain, "error": "invalid_domain"}

    url = f"https://{domain}/"
    try:
        resp = await client.get(url, timeout=20.0, follow_redirects=True)
        html_text = resp.text[:400_000]
        headers = {k: v for k, v in resp.headers.items()}
        rec = analyze_html_and_headers(domain, resp.status_code, headers, html_text)
        rec["final_url"] = str(resp.url)
    except httpx.HTTPError as exc:
        rec = {
            "domain": domain,
            "http_status": None,
            "title": "",
            "meta_description": "",
            "cms_or_platform": "Unreachable",
            "technologies": [],
            "technologies_by_category": {},
            "technology_count": 0,
            "has_pricing_link": False,
            "has_careers_link": False,
            "social_links": {},
            "http_error": str(exc),
        }

    if check_dns:
        mx = await _doh_query(client, domain, "MX")
        txt = await _doh_query(client, domain, "TXT")
        dmarc = await _doh_query(client, f"_dmarc.{domain}", "TXT")
        rec["mx_records"] = mx[:6]
        rec["email_provider"] = detect_email_provider(mx)
        rec["has_spf"] = any("v=spf1" in t.lower() for t in txt)
        rec["has_dmarc"] = any("v=dmarc1" in t.lower() for t in dmarc)
    else:
        rec["email_provider"] = "skipped"
        rec["has_spf"] = False
        rec["has_dmarc"] = False

    rec["shopify_sample_products"] = None
    rec["shopify_price_range"] = None
    if probe_shopify and "Shopify" in rec.get("technologies", []):
        try:
            sp = await client.get(f"https://{domain}/products.json?limit=50", timeout=12.0, follow_redirects=True)
            if sp.status_code == 200:
                prods = sp.json().get("products") or []
                prices = []
                for pr in prods:
                    for v in pr.get("variants") or []:
                        try:
                            prices.append(float(v.get("price")))
                        except (TypeError, ValueError):
                            pass
                rec["shopify_sample_products"] = len(prods)
                if prices:
                    rec["shopify_price_range"] = {"min": min(prices), "max": max(prices)}
        except Exception:
            pass

    return rec


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    raw_domains = actor_input.get("domains") or []
    max_domains = max(1, min(int(actor_input.get("maxDomains", 50)), 500))
    check_dns = bool(actor_input.get("checkDnsEmailSecurity", True))
    probe_shopify = bool(actor_input.get("probeShopifyCatalog", True))

    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        for d in raw_domains[:max_domains]:
            results.append(await _enrich_domain(client, str(d), check_dns, probe_shopify))
            await asyncio.sleep(0.15)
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
                await Actor.push_data(rec, charged_event_name="enriched-domain")
            Actor.log.info(f"Enriched {len(records)} B2B domains.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"domains": ["openreg-foundry.pages.dev"]}
        print(json.dumps(await run_pipeline(raw_input), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
