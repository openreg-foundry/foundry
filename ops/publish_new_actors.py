#!/usr/bin/env python3
"""Deploy, cloud-build, monetize (Pay-Per-Event w/ Store discounts), and publish the 4 new high-demand Actors."""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ops"))
import apify_deploy  # noqa: E402

NEW_ACTORS = [
    {
        "slug": "bulk-pagespeed-cwv-auditor",
        "event_key": "pagespeed-audit",
        "event_title": "PageSpeed & CWV audit",
        "event_desc": "One Google PageSpeed Insights v5 + Core Web Vitals & Lighthouse audit (URL x strategy).",
        "base_price": 0.008,
        "start_price": 0.02,
    },
    {
        "slug": "rag-pdf-to-markdown-tables",
        "event_key": "parsed-pdf-document",
        "event_title": "Parsed PDF document",
        "event_desc": "One PDF converted into RAG-ready Markdown, extracted tables, metadata, and text chunks.",
        "base_price": 0.005,
        "start_price": 0.02,
    },
    {
        "slug": "b2b-tech-stack-signals",
        "event_key": "enriched-domain",
        "event_title": "Enriched B2B domain",
        "event_desc": "One domain enriched with 45+ tech-stack fingerprints, MX/SPF/DMARC, socials, and Shopify catalog signals.",
        "base_price": 0.005,
        "start_price": 0.02,
    },
    {
        "slug": "bulk-sitemap-rss-link-auditor",
        "event_key": "audited-url-item",
        "event_title": "Audited URL / feed item",
        "event_desc": "One extracted sitemap URL, RSS/Atom item, or HTTP status & redirect audit.",
        "base_price": 0.002,
        "start_price": 0.02,
    },
]


def tiered(base: float) -> dict:
    return {
        "FREE": {"tieredEventPriceUsd": round(base, 5)},
        "BRONZE": {"tieredEventPriceUsd": round(base * 0.9, 5)},
        "SILVER": {"tieredEventPriceUsd": round(base * 0.8, 5)},
        "GOLD": {"tieredEventPriceUsd": round(base * 0.7, 5)},
        "PLATINUM": {"tieredEventPriceUsd": round(base * 0.7, 5)},
        "DIAMOND": {"tieredEventPriceUsd": round(base * 0.7, 5)},
    }


def main() -> int:
    apify_deploy.load_env()
    token = os.getenv("APIFY_TOKEN", "").strip()
    username = os.getenv("APIFY_USERNAME", "openreg-foundry").strip()
    assert token, "APIFY_TOKEN missing"

    # 1. Push & cloud-build all 4 Actors
    deployed = [apify_deploy.upsert_and_build_actor(a["slug"], token, username) for a in NEW_ACTORS]
    built = apify_deploy.wait_for_builds(deployed, token, timeout_secs=240)

    # 2. Monetize (Pay-Per-Event w/ Store discounts) & Publish each succeeded Actor
    out = []
    for spec, info in zip(NEW_ACTORS, built):
        if info.get("build_status") != "SUCCEEDED":
            out.append({**info, "published": False})
            continue
        payload = {
            "isPublic": True,
            "pricingInfos": [
                {
                    "pricingModel": "PAY_PER_EVENT",
                    "pricingPerEvent": {
                        "actorChargeEvents": {
                            spec["event_key"]: {
                                "eventTitle": spec["event_title"],
                                "eventDescription": spec["event_desc"],
                                "eventTieredPricingUsd": tiered(spec["base_price"]),
                                "isPrimaryEvent": True,
                                "isOneTimeEvent": False,
                            },
                            "apify-actor-start": {
                                "eventTitle": "Actor start",
                                "eventDescription": "Charged when the Actor starts running (one event per GB RAM, min 1).",
                                "eventTieredPricingUsd": tiered(spec["start_price"]),
                                "isOneTimeEvent": True,
                            },
                        }
                    },
                }
            ],
        }
        req = urllib.request.Request(
            f"https://api.apify.com/v2/acts/{info['actor_id']}?token={token}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        resp = json.loads(urllib.request.urlopen(req, timeout=30).read())["data"]
        out.append({
            "slug": spec["slug"],
            "actor_id": info["actor_id"],
            "build_status": info["build_status"],
            "isPublic": resp.get("isPublic"),
            "store_url": f"https://apify.com/{username}/{spec['slug']}",
        })
    print(json.dumps(out, indent=2))
    return 0 if all(x.get("isPublic") for x in out) else 1


if __name__ == "__main__":
    raise SystemExit(main())
