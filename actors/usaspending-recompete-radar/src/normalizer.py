"""Deterministic USASpending.gov v2 contract award & recompete-window normalizer."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

DISCLAIMER = (
    "Informational public-data synthesis from official U.S. Treasury USASpending.gov API v2. "
    "Verify solicitation & option-year details on SAM.gov before bidding."
)


def classify_recompete_window(end_date_str: str, today: date | None = None) -> tuple[int | None, str]:
    """Compute days remaining until contract end_date and classify recompete urgency window."""
    if not end_date_str:
        return None, "unknown"
    today = today or datetime.now(timezone.utc).date()
    try:
        end_dt = date.fromisoformat(end_date_str.strip()[:10])
    except ValueError:
        return None, "unknown"

    days_left = (end_dt - today).days
    if days_left < 0:
        return days_left, "expired"
    if days_left <= 180:
        return days_left, "imminent_0_6m"
    if days_left <= 540:
        return days_left, "upcoming_6_18m"
    return days_left, "active_18m_plus"


def normalize_award_record(raw: dict[str, Any], today: date | None = None) -> dict[str, Any]:
    """Normalize a raw USASpending.gov spending_by_award row into a GovCon BD schema."""
    end_date = str(raw.get("End Date") or "").strip()[:10]
    days_left, window = classify_recompete_window(end_date, today=today)
    gen_id = str(raw.get("generated_internal_id") or "").strip()
    try:
        amount = round(float(raw.get("Award Amount") or 0.0), 2)
    except (TypeError, ValueError):
        amount = 0.0

    return {
        "award_id": str(raw.get("Award ID") or "").strip(),
        "recipient_name": str(raw.get("Recipient Name") or "").strip(),
        "award_amount_usd": amount,
        "awarding_agency": str(raw.get("Awarding Agency") or "").strip(),
        "awarding_sub_agency": str(raw.get("Awarding Sub Agency") or "").strip(),
        "naics_code": str(raw.get("NAICS Code") or "").strip(),
        "psc_code": str(raw.get("PSC Code") or "").strip(),
        "start_date": str(raw.get("Start Date") or "").strip()[:10],
        "end_date": end_date,
        "days_until_expiration": days_left,
        "recompete_window": window,
        "description": str(raw.get("Description") or "").strip()[:600],
        "usaspending_url": f"https://www.usaspending.gov/award/{gen_id}" if gen_id else "",
        "disclaimer": DISCLAIMER,
    }
