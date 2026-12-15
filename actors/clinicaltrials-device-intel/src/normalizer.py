"""Deterministic ClinicalTrials.gov v2 medical-device study normalizer."""

from __future__ import annotations

from typing import Any

DISCLAIMER = (
    "Informational public-data synthesis from ClinicalTrials.gov API v2 (NLM/NIH). "
    "Not clinical, medical, or regulatory advice."
)


def has_device_intervention(study: dict[str, Any]) -> bool:
    interventions = (
        study.get("protocolSection", {})
        .get("armsInterventionsModule", {})
        .get("interventions", [])
    )
    return any((iv.get("type") or "").upper() == "DEVICE" for iv in interventions)


def normalize_device_trial(study: dict[str, Any]) -> dict[str, Any]:
    """Flatten a ClinicalTrials.gov v2 study JSON object into a MedTech intelligence record."""
    proto = study.get("protocolSection", {})
    ident = proto.get("identificationModule", {})
    status = proto.get("statusModule", {})
    sponsor_mod = proto.get("sponsorCollaboratorsModule", {})
    design = proto.get("designModule", {})
    arms_mod = proto.get("armsInterventionsModule", {})
    outcomes_mod = proto.get("outcomesModule", {})
    oversight = proto.get("oversightModule", {})
    conditions = proto.get("conditionsModule", {}).get("conditions") or []

    interventions = arms_mod.get("interventions") or []
    device_names = [
        iv.get("name", "").strip()
        for iv in interventions
        if (iv.get("type") or "").upper() == "DEVICE" and iv.get("name")
    ]
    all_interventions = [
        {"type": iv.get("type", ""), "name": iv.get("name", "")}
        for iv in interventions
        if iv.get("name")
    ]

    primary_outcomes = [
        {
            "measure": o.get("measure", ""),
            "time_frame": o.get("timeFrame", ""),
        }
        for o in (outcomes_mod.get("primaryOutcomes") or [])[:5]
    ]

    results_sec = study.get("resultsSection") or {}
    adverse_mod = results_sec.get("adverseEventsModule") or {}
    serious_events = adverse_mod.get("seriousEvents") or []

    nct_id = ident.get("nctId") or ""
    lead_sponsor = sponsor_mod.get("leadSponsor") or {}

    return {
        "nct_id": nct_id,
        "brief_title": ident.get("briefTitle") or "",
        "official_title": ident.get("officialTitle") or "",
        "overall_status": status.get("overallStatus") or "",
        "lead_sponsor": lead_sponsor.get("name") or "",
        "lead_sponsor_class": lead_sponsor.get("class") or "",
        "study_type": design.get("studyType") or "",
        "enrollment_count": (design.get("enrollmentInfo") or {}).get("count"),
        "conditions": conditions,
        "device_interventions": device_names,
        "all_interventions": all_interventions,
        "is_fda_regulated_device": oversight.get("isFdaRegulatedDevice"),
        "start_date": (status.get("startDateStruct") or {}).get("date") or "",
        "primary_completion_date": (status.get("primaryCompletionDateStruct") or {}).get("date") or "",
        "last_update_post_date": (status.get("lastUpdatePostDateStruct") or {}).get("date") or "",
        "primary_outcomes": primary_outcomes,
        "has_results": bool(study.get("hasResults")),
        "serious_adverse_event_terms_count": len(serious_events),
        "source_url": f"https://clinicaltrials.gov/study/{nct_id}" if nct_id else "",
        "disclaimer": DISCLAIMER,
    }
