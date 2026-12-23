"""Deterministic B2B website technology, pixel, social, and DNS/MX signal detector."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

TECH_SIGNATURES: dict[str, tuple[str, tuple[str, ...]]] = {
    "Shopify": ("ecommerce", ("cdn.shopify.com", "shopify.theme", "myshopify.com", "x-shopid")),
    "WooCommerce": ("ecommerce", ("woocommerce", "wc-blocks", "/wp-content/plugins/woocommerce")),
    "BigCommerce": ("ecommerce", ("cdn11.bigcommerce.com", "bigcommerce")),
    "Magento": ("ecommerce", ("mage/cookies", "magento")),
    "WordPress": ("cms", ("/wp-content/", "/wp-includes/", "wp-json")),
    "Webflow": ("cms", ("website-files.com", "webflow.js", 'content="webflow"')),
    "Framer": ("cms", ("framerusercontent.com", "framer.com/m/", "generator\" content=\"framer")),
    "Squarespace": ("cms", ("static1.squarespace.com", "squarespace.com")),
    "Wix": ("cms", ("static.wixstatic.com", "wix-warmup-data")),
    "Next.js": ("framework", ("/_next/static/", "__next_data__")),
    "Nuxt": ("framework", ("/_nuxt/", "__nuxt")),
    "Astro": ("framework", ("astro-island", 'content="astro')),
    "Cloudflare": ("infra", ("cf-ray", "cloudflare")),
    "Vercel": ("infra", ("x-vercel-id", "vercel")),
    "Netlify": ("infra", ("x-nf-request-id", "netlify")),
    "Stripe": ("payments", ("js.stripe.com", "checkout.stripe.com")),
    "Paddle": ("payments", ("cdn.paddle.com", "paddle.js")),
    "HubSpot": ("crm_marketing", ("js.hs-scripts.com", "js.hubspot.com", "hs-analytics")),
    "Klaviyo": ("crm_marketing", ("static.klaviyo.com", "klaviyo.js")),
    "Intercom": ("support", ("widget.intercom.io", "intercomsettings")),
    "Zendesk": ("support", ("static.zdassets.com", "zopim")),
    "Crisp": ("support", ("client.crisp.chat",)),
    "Google Tag Manager": ("analytics", ("googletagmanager.com/gtm.js",)),
    "Google Analytics 4": ("analytics", ("googletagmanager.com/gtag/js", "google-analytics.com/g/collect")),
    "PostHog": ("analytics", ("posthog.com", "us.i.posthog.com", "eu.i.posthog.com")),
    "Segment": ("analytics", ("cdn.segment.com/analytics.js",)),
    "Hotjar": ("analytics", ("static.hotjar.com",)),
    "Microsoft Clarity": ("analytics", ("clarity.ms/tag/",)),
    "Meta Pixel": ("ads_pixels", ("connect.facebook.net/en_us/fbevents.js", "fbq(")),
    "TikTok Pixel": ("ads_pixels", ("analytics.tiktok.com", "ttq.load")),
    "LinkedIn Insight": ("ads_pixels", ("snap.licdn.com/li.lms-analytics", "_linkedin_partner_id")),
    "Cookiebot": ("privacy_cmp", ("consent.cookiebot.com",)),
    "OneTrust": ("privacy_cmp", ("cdn.cookielaw.org", "onetrust")),
    "CookieYes": ("privacy_cmp", ("cdn-cookieyes.com",)),
}

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META_DESC_RE = re.compile(
    r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)


def clean_domain(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if "://" not in s:
        s = "https://" + s
    host = (urlparse(s).hostname or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def detect_email_provider(mx_records: list[str]) -> str:
    joined = " ".join(mx_records).lower()
    if not joined:
        return "none_detected"
    if "google.com" in joined or "googlemail.com" in joined:
        return "Google Workspace"
    if "outlook.com" in joined or "protection.outlook.com" in joined:
        return "Microsoft 365"
    if "protonmail.ch" in joined:
        return "Proton Mail"
    if "zoho." in joined:
        return "Zoho Mail"
    if "mimecast." in joined:
        return "Mimecast"
    if "pphosted.com" in joined:
        return "Proofpoint"
    if "fastmail." in joined:
        return "Fastmail"
    return "Other / Custom MX"


def analyze_html_and_headers(domain: str, status_code: int, headers: dict[str, str], html_text: str) -> dict[str, Any]:
    headers_blob = "\n".join(f"{k.lower()}: {v.lower()}" for k, v in headers.items())
    html_lower = html_text.lower()
    combined = headers_blob + "\n" + html_lower

    detected: list[str] = []
    by_category: dict[str, list[str]] = {}
    for tech, (cat, patterns) in TECH_SIGNATURES.items():
        if any(p in combined for p in patterns):
            detected.append(tech)
            by_category.setdefault(cat, []).append(tech)

    title_m = TITLE_RE.search(html_text)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip()[:160] if title_m else ""
    desc_m = META_DESC_RE.search(html_text)
    meta_desc = re.sub(r"\s+", " ", desc_m.group(1)).strip()[:240] if desc_m else ""

    hrefs = HREF_RE.findall(html_text)
    socials: dict[str, str] = {}
    has_pricing = False
    has_careers = False
    for h in hrefs:
        hl = h.lower()
        if "linkedin.com/company/" in hl and "linkedin" not in socials:
            socials["linkedin"] = h
        elif ("twitter.com/" in hl or "x.com/" in hl) and "x" not in socials:
            socials["x"] = h
        elif "github.com/" in hl and "github" not in socials:
            socials["github"] = h
        elif "youtube.com/" in hl and "youtube" not in socials:
            socials["youtube"] = h
        if "/pricing" in hl or "pricing" == hl.strip("/"):
            has_pricing = True
        if any(k in hl for k in ("/careers", "/jobs", "greenhouse.io", "lever.co", "ashbyhq.com", "workable.com")):
            has_careers = True

    platform = (
        (by_category.get("ecommerce") or [None])[0]
        or (by_category.get("cms") or [None])[0]
        or (by_category.get("framework") or [None])[0]
        or "Custom / Unknown"
    )

    return {
        "domain": domain,
        "http_status": status_code,
        "title": title,
        "meta_description": meta_desc,
        "cms_or_platform": platform,
        "technologies": sorted(detected),
        "technologies_by_category": by_category,
        "technology_count": len(detected),
        "has_pricing_link": has_pricing,
        "has_careers_link": has_careers,
        "social_links": socials,
        "favicon_url": f"https://www.google.com/s2/favicons?domain={domain}&sz=64",
    }
