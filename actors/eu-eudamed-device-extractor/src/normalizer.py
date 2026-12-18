"""Deterministic EU EUDAMED device & economic operator JSON normalizers."""

from __future__ import annotations

from typing import Any

DISCLAIMER = (
    "Informational public-data synthesis from the European Commission EUDAMED public portal. "
    "Not formal EU MDR/IVDR legal or regulatory advice."
)


def _pick(obj: dict[str, Any], *keys: str, default: Any = "") -> Any:
    for key in keys:
        val = obj.get(key)
        if val not in (None, ""):
            return val
    return default


def normalize_eudamed_device(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw EUDAMED UDI-DI device payload into a stable agent-ready schema."""
    emdn_raw = raw.get("emdn") or raw.get("cndCode") or raw.get("nomenclatureCode") or ""
    if isinstance(emdn_raw, dict):
        emdn_code = emdn_raw.get("code") or ""
        emdn_desc = emdn_raw.get("description") or emdn_raw.get("name") or ""
    else:
        emdn_code = str(emdn_raw)
        emdn_desc = ""

    return {
        "record_type": "eudamed_device",
        "uuid": _pick(raw, "uuid", "basicUdiDataUuid", "ulid", "basicUdiDataUlid", "id"),
        "primary_udi_di": _pick(raw, "primaryDi", "primaryUdiDi", "udiDiCode"),
        "basic_udi_di": _pick(raw, "basicUdi", "basicUdiDi", "basicUdiCode"),
        "trade_name": _pick(raw, "tradeName", "deviceName", "commercialName", "deviceModel", "name"),
        "device_status": _pick(raw, "deviceStatusType", "basicUdiDataVersionState", "status", "versionState"),
        "applicable_legislation": _pick(raw, "applicableLegislation", "legislation"),
        "risk_class": _pick(raw, "riskClass", "riskClassCode"),
        "emdn_code": emdn_code,
        "emdn_description": emdn_desc,
        "manufacturer_name": _pick(raw, "manufacturerName", "actorName"),
        "manufacturer_srn": _pick(raw, "manufacturerSrn", "actorSrn", "srn"),
        "authorised_representative_name": _pick(raw, "authorisedRepresentativeName"),
        "authorised_representative_srn": _pick(raw, "authorisedRepresentativeSrn"),
        "manufacturer_country": _pick(raw, "manufacturerCountry", "countryIso2Code", "country"),
        "last_updated": _pick(raw, "lastUpdateDate", "versionDate", "publicationDate"),
        "source_url": (
            f"https://ec.europa.eu/tools/eudamed/#/screen/search-device/{_pick(raw, 'uuid', 'basicUdiDataUuid')}"
            if _pick(raw, "uuid", "basicUdiDataUuid")
            else "https://ec.europa.eu/tools/eudamed/#/screen/search-device"
        ),
        "disclaimer": DISCLAIMER,
    }


def normalize_eudamed_actor(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw EUDAMED Economic Operator (Actor/SRN) payload."""
    return {
        "record_type": "eudamed_actor",
        "uuid": _pick(raw, "uuid", "ulid", "id"),
        "srn": _pick(raw, "eudamedIdentifier", "srn", "actorCode"),
        "name": _pick(raw, "name", "actorName", "organisationName"),
        "abbreviated_name": _pick(raw, "abbreviatedName", "shortName"),
        "role": _pick(raw, "roleName", "type", "actorType"),
        "country_iso2": _pick(raw, "countryIso2Code", "countryCode", "country"),
        "city": _pick(raw, "cityName", "city"),
        "status": _pick(raw, "actorStatus", "status"),
        "registration_date": _pick(raw, "registrationDate", "lastUpdateDate"),
        "source_url": (
            f"https://ec.europa.eu/tools/eudamed/#/screen/search-eo/{raw['uuid']}"
            if raw.get("uuid")
            else "https://ec.europa.eu/tools/eudamed/#/screen/search-eo"
        ),
        "disclaimer": DISCLAIMER,
    }
