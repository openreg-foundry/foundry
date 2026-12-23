#!/usr/bin/env python3
"""Apify Store Demand Miner — finds high-user-count, zero-WAF/zero-proxy niche gaps."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

QUERIES = [
    # High-frequency Clay / n8n / B2B enrichment (HTTP/DNS/public JSON, zero WAF)
    "email verifier",
    "tech stack detector",
    "website technology",
    "dns lookup",
    "whois domain",
    "ssl certificate",
    "dmarc spf",
    "sitemap extractor",
    "rss feed",
    "llms txt",
    "robots txt",
    "broken link checker",
    "seo audit",
    "core web vitals",
    "pagespeed",
    "accessibility wcag",
    "shopify store products",
    "shopify detector",
    "woocommerce products",
    "pricing page",
    "careers page jobs",
    "changelog monitor",
    "pdf to markdown",
    "pdf table extractor",
    "html to markdown",
    "markdown converter",
    "youtube transcript",
    "podcast rss",
    "github repository",
    "npm package",
    "hacker news",
    "arxiv papers",
    "sec edgar",
    "clinical trials",
    "fda",
    "patent",
    "trademark",
    "company house",
    "vat validator",
    "iban validator",
    "crypto price",
    "exchange rate",
    "weather",
    "geojson",
    "favicon logo",
]


def query_store(q: str, limit: int = 8) -> dict:
    url = f"https://api.apify.com/v2/store?search={urllib.parse.quote(q)}&limit={limit}"
    data = json.loads(urllib.request.urlopen(url, timeout=15).read())["data"]
    items = data.get("items") or []
    top = []
    for it in items[:5]:
        st = it.get("stats") or {}
        pi = it.get("currentPricingInfo") or {}
        top.append({
            "actor": f"{it.get('username')}/{it.get('name')}",
            "title": (it.get("title") or "")[:55],
            "users": st.get("totalUsers", 0),
            "users30d": st.get("totalUsers30Days", 0),
            "runs30d": (st.get("publicActorRunStats30Days") or {}).get("TOTAL", 0),
            "rating": round(float(it.get("actorReviewRating") or 0), 2),
            "reviews": it.get("actorReviewCount", 0),
            "pricing": pi.get("pricingModel", "FREE"),
        })
    max_u30 = max((x["users30d"] for x in top), default=0)
    max_u = max((x["users"] for x in top), default=0)
    paid_count = sum(1 for x in top if x["pricing"] != "FREE")
    return {
        "query": q,
        "total_hits": data.get("total", 0),
        "max_users": max_u,
        "max_users30d": max_u30,
        "paid_in_top5": paid_count,
        "top": top[:3],
    }


def main() -> None:
    rows = []
    for q in QUERIES:
        try:
            rows.append(query_store(q))
        except Exception as exc:
            rows.append({"query": q, "error": str(exc)})
    # Sort by active 30-day demand descending
    rows.sort(key=lambda r: r.get("max_users30d", 0), reverse=True)
    for r in rows:
        if "error" in r:
            continue
        top_str = " | ".join(
            f"{x['actor']} (u30={x['users30d']}, tot={x['users']}, ★{x['rating']}/{x['reviews']}, {x['pricing']})"
            for x in r["top"][:2]
        )
        print(f"{r['query']:22s} | hits={r['total_hits']:4d} | max30d={r['max_users30d']:5d} | paid5={r['paid_in_top5']} | {top_str}")


if __name__ == "__main__":
    main()
