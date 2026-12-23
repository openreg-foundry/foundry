"""Deterministic Google PageSpeed Insights v5 parser & fallback HTTP timing normalizer."""

from __future__ import annotations

from typing import Any


def _score_pct(cat: dict[str, Any] | None) -> int | None:
    if not isinstance(cat, dict) or cat.get("score") is None:
        return None
    return int(round(float(cat["score"]) * 100))


def _num_val(audits: dict[str, Any], key: str) -> float | None:
    a = audits.get(key) or {}
    val = a.get("numericValue")
    if val is None:
        return None
    return round(float(val), 3)


def normalize_psi_response(url: str, strategy: str, data: dict[str, Any]) -> dict[str, Any]:
    """Flatten a Google PageSpeed Insights v5 JSON response into a clean agency/Clay record."""
    lh = data.get("lighthouseResult") or {}
    cats = lh.get("categories") or {}
    audits = lh.get("audits") or {}
    loading_exp = data.get("loadingExperience") or {}

    opportunities = []
    for aid, audit in audits.items():
        if not isinstance(audit, dict):
            continue
        score = audit.get("score")
        details = audit.get("details") or {}
        savings_ms = details.get("overallSavingsMs") or 0
        if score is not None and float(score) < 0.9 and (savings_ms > 0 or audit.get("scoreDisplayMode") == "binary"):
            opportunities.append({
                "id": aid,
                "title": audit.get("title") or aid,
                "score": round(float(score), 2),
                "display_value": audit.get("displayValue") or "",
                "savings_ms": round(float(savings_ms), 1),
            })
    opportunities.sort(key=lambda x: (-x["savings_ms"], x["score"]))

    return {
        "url": url,
        "final_url": lh.get("finalDisplayedUrl") or lh.get("finalUrl") or url,
        "strategy": strategy,
        "source": "google_pagespeed_insights_v5",
        "performance_score": _score_pct(cats.get("performance")),
        "seo_score": _score_pct(cats.get("seo")),
        "accessibility_score": _score_pct(cats.get("accessibility")),
        "best_practices_score": _score_pct(cats.get("best-practices")),
        "crux_overall_category": loading_exp.get("overall_category") or "NO_CRUX_DATA",
        "lcp_ms": _num_val(audits, "largest-contentful-paint"),
        "fcp_ms": _num_val(audits, "first-contentful-paint"),
        "cls": _num_val(audits, "cumulative-layout-shift"),
        "tbt_ms": _num_val(audits, "total-blocking-time"),
        "speed_index_ms": _num_val(audits, "speed-index"),
        "ttfb_ms": _num_val(audits, "server-response-time"),
        "top_opportunities": opportunities[:8],
        "fetch_time": lh.get("fetchTime") or "",
    }
