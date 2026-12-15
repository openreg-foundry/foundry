"""Deterministic multi-city Socrata commercial building permit normalizer & trade classifier."""

from __future__ import annotations

import re
from typing import Any

CITY_CONFIGS: dict[str, dict[str, str]] = {
    "nyc": {
        "label": "New York City, NY",
        "state": "NY",
        "endpoint": "https://data.cityofnewyork.us/resource/rbx6-tga4.json",
        "order_field": "issued_date",
    },
    "chicago": {
        "label": "Chicago, IL",
        "state": "IL",
        "endpoint": "https://data.cityofchicago.org/resource/ydr8-5enu.json",
        "order_field": "issue_date",
    },
    "austin": {
        "label": "Austin, TX",
        "state": "TX",
        "endpoint": "https://data.austintexas.gov/resource/3syk-w9eu.json",
        "order_field": "issue_date",
    },
    "seattle": {
        "label": "Seattle, WA",
        "state": "WA",
        "endpoint": "https://data.seattle.gov/resource/76t5-zqzr.json",
        "order_field": "issueddate",
    },
    "san_francisco": {
        "label": "San Francisco, CA",
        "state": "CA",
        "endpoint": "https://data.sfgov.org/resource/p4e4-a5a7.json",
        "order_field": "issued_date",
    },
}

TRADE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "hvac": ("hvac", "mechanical", "chiller", "boiler", "air conditioning", "rtu", "rooftop unit", "ventilation", "ductwork"),
    "solar": ("solar", "photovoltaic", "pv array", "pv system", "battery storage", "ess "),
    "electrical": ("electrical", "switchgear", "transformer", "ev charger", "ev charging", "generator", "panel upgrade"),
    "plumbing": ("plumbing", "grease trap", "backflow", "water main", "sanitary", "commercial kitchen"),
    "roofing": ("roof", "reroof", "re-roof", "membrane", "tpo ", "epdm"),
    "fire_safety": ("sprinkler", "fire alarm", "suppression", "standpipe", "nfpa"),
    "tenant_improvement": ("tenant improvement", "tenant buildout", "interior buildout", "interior alteration", "office buildout", "retail buildout", "ti "),
    "new_construction": ("new construction", "new building", "ground up", "shell building", "core and shell"),
}

COMMERCIAL_POSITIVE_HINTS = (
    "commercial",
    "office",
    "retail",
    "warehouse",
    "industrial",
    "hotel",
    "hospital",
    "medical",
    "clinic",
    "restaurant",
    "tenant",
    "mixed use",
    "multifamily",
    "multi-family",
    "apartment",
    "data center",
    "school",
    "non-residential",
)

RESIDENTIAL_ONLY_HINTS = (
    "single family",
    "1-family",
    "one family",
    "single-family",
    "sfr ",
    "duplex",
    "detached garage",
    "swimming pool",
    "backyard deck",
)


def parse_valuation(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    cleaned = re.sub(r"[^0-9.\-]", "", str(val))
    try:
        return float(cleaned) if cleaned else 0.0
    except ValueError:
        return 0.0


def classify_trades(description: str, permit_type: str = "") -> list[str]:
    haystack = f"{permit_type} {description}".lower()
    matched = [
        trade
        for trade, keywords in TRADE_KEYWORDS.items()
        if any(kw in haystack for kw in keywords)
    ]
    return matched or ["general_construction"]


def is_commercial_permit(description: str, permit_type: str, work_class: str, valuation_usd: float) -> bool:
    haystack = f"{work_class} {permit_type} {description}".lower()
    if any(hint in haystack for hint in RESIDENTIAL_ONLY_HINTS) and not any(
        pos in haystack for pos in COMMERCIAL_POSITIVE_HINTS
    ):
        return False
    if any(pos in haystack for pos in COMMERCIAL_POSITIVE_HINTS):
        return True
    return valuation_usd >= 500_000.0


def _join_non_empty(*parts: Any, sep: str = " ") -> str:
    return sep.join(str(p).strip() for p in parts if p not in (None, "")).strip()


def normalize_permit(city_key: str, raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw Socrata permit record from any supported city into the canonical schema."""
    cfg = CITY_CONFIGS[city_key]

    if city_key == "nyc":
        permit_num = str(raw.get("job_filing_number") or raw.get("permit_si_no") or "")
        issue_date = str(raw.get("issued_date") or raw.get("approved_date") or "")[:10]
        valuation = parse_valuation(raw.get("estimated_job_costs") or raw.get("initial_cost"))
        address = _join_non_empty(raw.get("house_no"), raw.get("street_name"), raw.get("borough"))
        permit_type = str(raw.get("work_type") or raw.get("filing_reason") or "")
        work_class = str(raw.get("building_type") or "")
        description = str(raw.get("job_description") or "")
        contractor = _join_non_empty(raw.get("applicant_business_name"), raw.get("permittee_s_business_name"))
        owner = str(raw.get("owner_business_name") or raw.get("owner_name") or "")
    elif city_key == "chicago":
        permit_num = str(raw.get("permit_") or raw.get("id") or "")
        issue_date = str(raw.get("issue_date") or "")[:10]
        valuation = parse_valuation(raw.get("reported_cost"))
        address = _join_non_empty(raw.get("street_number"), raw.get("street_direction"), raw.get("street_name"), raw.get("suffix"))
        permit_type = str(raw.get("permit_type") or "")
        work_class = str(raw.get("work_type") or "")
        description = str(raw.get("work_description") or "")
        contractor = str(raw.get("contact_1_name") or "")
        owner = str(raw.get("contact_2_name") or "")
    elif city_key == "austin":
        permit_num = str(raw.get("permit_number") or raw.get("permit_num") or "")
        issue_date = str(raw.get("issue_date") or "")[:10]
        valuation = parse_valuation(raw.get("total_job_valuation") or raw.get("building_valuation"))
        address = str(raw.get("original_address1") or raw.get("permit_location") or "")
        permit_type = str(raw.get("permit_type_desc") or raw.get("work_class") or "")
        work_class = str(raw.get("permit_class_mapped") or raw.get("permit_class") or "")
        description = str(raw.get("description") or "")
        contractor = str(raw.get("contractor_company_name") or raw.get("contractor_full_name") or "")
        owner = str(raw.get("applicant_org") or raw.get("applicant_full_name") or "")
    elif city_key == "seattle":
        permit_num = str(raw.get("permitnum") or "")
        issue_date = str(raw.get("issueddate") or "")[:10]
        valuation = parse_valuation(raw.get("estprojectcost"))
        address = str(raw.get("originaladdress1") or "")
        permit_type = str(raw.get("permittypedesc") or raw.get("permittype") or "")
        work_class = str(raw.get("permitclassmapped") or raw.get("permitclass") or "")
        description = str(raw.get("description") or "")
        contractor = str(raw.get("contractorcompanyname") or "")
        owner = ""
    elif city_key == "san_francisco":
        permit_num = str(raw.get("permit_number") or "")
        issue_date = str(raw.get("issued_date") or raw.get("filed_date") or "")[:10]
        valuation = parse_valuation(raw.get("revised_cost") or raw.get("estimated_cost"))
        address = _join_non_empty(raw.get("street_number"), raw.get("street_name"), raw.get("street_suffix"))
        permit_type = str(raw.get("permit_type_definition") or "")
        work_class = str(raw.get("proposed_use") or raw.get("existing_use") or "")
        description = str(raw.get("description") or "")
        contractor = ""
        owner = ""
    else:
        raise ValueError(f"Unsupported city_key: {city_key}")

    trades = classify_trades(description, permit_type)
    commercial = is_commercial_permit(description, permit_type, work_class, valuation)

    return {
        "city_key": city_key,
        "city_label": cfg["label"],
        "state": cfg["state"],
        "permit_number": permit_num.strip(),
        "issue_date": issue_date.strip(),
        "estimated_valuation_usd": round(valuation, 2),
        "address": address.strip(),
        "permit_type": permit_type.strip(),
        "work_class": work_class.strip(),
        "description": description.strip()[:600],
        "contractor_or_applicant": contractor.strip(),
        "owner_name": owner.strip(),
        "inferred_trades": trades,
        "is_commercial": commercial,
        "source_endpoint": cfg["endpoint"],
    }
