"""Deterministic CMS Health Deficiencies (r5ix-sfxw) + Provider Info (4pq5-n9py) normalizer."""

from __future__ import annotations

from typing import Any

DISCLAIMER = (
    "Informational public-data synthesis from official CMS Provider Data Catalog datasets "
    "(r5ix-sfxw & 4pq5-n9py). Verify current status on Medicare Care Compare before acting."
)

SEVERITY_TIERS: dict[str, str] = {
    "A": "no_actual_harm_minimal_potential",
    "B": "no_actual_harm_minimal_potential",
    "C": "no_actual_harm_minimal_potential",
    "D": "no_actual_harm_more_than_minimal",
    "E": "no_actual_harm_more_than_minimal",
    "F": "no_actual_harm_more_than_minimal",
    "G": "actual_harm",
    "H": "actual_harm",
    "I": "actual_harm",
    "J": "immediate_jeopardy",
    "K": "immediate_jeopardy",
    "L": "immediate_jeopardy",
}


def classify_scope_severity(code: str) -> str:
    clean = (code or "").strip().upper()
    return SEVERITY_TIERS.get(clean, "unknown")


def _get_ccn(row: dict[str, Any]) -> str:
    return str(
        row.get("cms_certification_number_ccn")
        or row.get("federal_provider_number")
        or row.get("ccn")
        or ""
    ).strip()


def normalize_deficiency_record(
    deficiency: dict[str, Any],
    provider: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Combine a CMS r5ix-sfxw deficiency row with optional 4pq5-n9py provider metadata."""
    provider = provider or {}
    ccn = _get_ccn(deficiency)
    sev_code = str(deficiency.get("scope_severity_code") or "").strip().upper()

    return {
        "cms_certification_number_ccn": ccn,
        "provider_name": (deficiency.get("provider_name") or provider.get("provider_name") or "").strip(),
        "provider_address": (deficiency.get("provider_address") or provider.get("provider_address") or "").strip(),
        "city_town": (
            deficiency.get("citytown")
            or deficiency.get("city_town")
            or deficiency.get("provider_city")
            or provider.get("citytown")
            or provider.get("city_town")
            or ""
        ).strip(),
        "state": (deficiency.get("state") or deficiency.get("provider_state") or provider.get("state") or "").strip().upper(),
        "zip_code": str(deficiency.get("zip_code") or provider.get("zip_code") or "").strip(),
        "telephone_number": str(provider.get("telephone_number") or "").strip(),
        "ownership_type": str(provider.get("ownership_type") or "").strip(),
        "certified_beds": provider.get("number_of_certified_beds"),
        "overall_rating": provider.get("overall_rating"),
        "health_inspection_rating": provider.get("health_inspection_rating"),
        "staffing_rating": provider.get("staffing_rating"),
        "survey_date": str(deficiency.get("survey_date") or "").strip(),
        "survey_type": str(deficiency.get("survey_type") or "").strip(),
        "deficiency_prefix": str(deficiency.get("deficiency_prefix") or "").strip(),
        "deficiency_tag_number": str(deficiency.get("deficiency_tag_number") or "").strip(),
        "deficiency_category": str(deficiency.get("deficiency_category") or "").strip(),
        "deficiency_description": str(deficiency.get("deficiency_description") or "").strip(),
        "scope_severity_code": sev_code,
        "severity_tier": classify_scope_severity(sev_code),
        "is_immediate_jeopardy": sev_code in {"J", "K", "L"},
        "is_actual_harm_or_worse": sev_code in {"G", "H", "I", "J", "K", "L"},
        "correction_date": str(deficiency.get("correction_date") or "").strip(),
        "inspection_cycle": deficiency.get("inspection_cycle"),
        "source_dataset": "data.cms.gov/r5ix-sfxw+4pq5-n9py",
        "disclaimer": DISCLAIMER,
    }
