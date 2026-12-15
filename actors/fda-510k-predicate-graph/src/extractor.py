"""Deterministic FDA 510(k) PDF predicate extractor, MAUDE rollup, and recall joiner."""

from __future__ import annotations

import io
import re
from collections import Counter
from typing import Any

DISCLAIMER = (
    "Informational public-data synthesis from official U.S. FDA public sources "
    "(openFDA & accessdata.fda.gov). Not legal, regulatory, or clinical advice. "
    "MAUDE is a passive surveillance database lacking usage denominators and "
    "cannot be used to establish incidence or device failure rates."
)

# Matches FDA 510(k) K-numbers (K + 6 digits), De Novo (DEN + 6 digits), PMA (P + 6 digits)
DEVICE_ID_REGEX = re.compile(r"\b(K\d{6}|DEN\d{6}|P\d{6})\b", re.IGNORECASE)

PREDICATE_CONTEXT_HINTS = (
    "predicate",
    "substantially equivalent",
    "substantial equivalence",
    "reference device",
    "legally marketed",
    "primary predicate",
    "secondary predicate",
    "cleared under",
    "510(k) number",
)

NON_PREDICATE_NOISE_HINTS = (
    "iso ",
    "iec ",
    "astm ",
    "ansi",
    "guidance",
)


def build_summary_pdf_url(k_number: str) -> str:
    """Build the canonical FDA CDRH 510(k) Summary PDF URL from a K-number.

    FDA hosts modern 510(k) summary PDFs at:
    https://www.accessdata.fda.gov/cdrh_docs/pdf{YY}/{K_NUMBER}.pdf
    where YY are the two digits immediately following 'K' (e.g., K231290 -> pdf23).
    For 1990s/early 2000s (K00-K09), FDA uses pdf / pdf1..pdf9 conventions.
    """
    clean = k_number.strip().upper()
    if not re.fullmatch(r"K\d{6}", clean):
        raise ValueError(f"Invalid 510(k) K-number format: {k_number!r}")

    yy_int = int(clean[1:3])
    # FDA directories: pdf2..pdf9 for 2002-2009, pdf10..pdf29 for 2010-2029, pdf for <=2001
    if yy_int >= 10 and yy_int <= 49:
        folder = f"pdf{yy_int}"
    elif 2 <= yy_int <= 9:
        folder = f"pdf{yy_int}"
    else:
        folder = "pdf"

    return f"https://www.accessdata.fda.gov/cdrh_docs/{folder}/{clean}.pdf"


def classify_fda_device_id(device_id: str) -> str:
    upper = device_id.upper()
    if upper.startswith("K"):
        return "510k"
    if upper.startswith("DEN"):
        return "de_novo"
    if upper.startswith("P"):
        return "pma"
    return "unknown"


def extract_predicates_from_pages(
    pages_text: list[str],
    self_k_number: str,
) -> list[dict[str, Any]]:
    """Extract cited predicate K/DEN/P device IDs with page numbers, confidence, and snippets.

    Filters out self-references to `self_k_number`, scores confidence by proximity to
    predicate/substantial-equivalence language, and deduplicates keeping highest confidence.
    """
    self_upper = self_k_number.strip().upper()
    found: dict[str, dict[str, Any]] = {}

    for page_idx, raw_text in enumerate(pages_text, start=1):
        if not raw_text:
            continue
        normalized = re.sub(r"\s+", " ", raw_text)
        for match in DEVICE_ID_REGEX.finditer(normalized):
            cand = match.group(1).upper()
            if cand == self_upper:
                continue

            start = max(0, match.start() - 160)
            end = min(len(normalized), match.end() + 160)
            snippet = normalized[start:end].strip()
            snippet_lower = snippet.lower()

            has_predicate_hint = any(hint in snippet_lower for hint in PREDICATE_CONTEXT_HINTS)
            has_noise_only = any(n in snippet_lower for n in NON_PREDICATE_NOISE_HINTS) and not has_predicate_hint

            if has_predicate_hint:
                confidence = "high"
                score = 3
            elif has_noise_only:
                confidence = "low"
                score = 1
            else:
                confidence = "medium"
                score = 2

            existing = found.get(cand)
            if existing is None or score > existing["_score"]:
                found[cand] = {
                    "id": cand,
                    "type": classify_fda_device_id(cand),
                    "page": page_idx,
                    "confidence": confidence,
                    "context_snippet": snippet[:280],
                    "_score": score,
                }

    ordered = sorted(found.values(), key=lambda x: (-x["_score"], x["page"], x["id"]))
    for item in ordered:
        item.pop("_score", None)
    return ordered


def extract_pages_from_pdf_bytes(pdf_bytes: bytes) -> tuple[list[str], str]:
    """Extract text per page from PDF bytes using pypdf.

    Returns (pages_text, extraction_note).
    If PDF is image-only (scanned with zero extractable text), returns ([], 'scanned_image_pdf_no_text').
    """
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required to parse FDA 510(k) PDF bytes") from exc

    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages: list[str] = []
    total_chars = 0
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text)
        total_chars += len(text.strip())

    if total_chars < 40:
        return [], "scanned_image_pdf_no_text"
    return pages, "ok"


def summarize_maude_events(product_code: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    """Roll up raw openFDA MAUDE event objects into passive-surveillance counts & problem clusters."""
    event_type_counts: Counter[str] = Counter()
    device_problem_counts: Counter[str] = Counter()
    patient_problem_counts: Counter[str] = Counter()

    for ev in events:
        ev_type = (ev.get("event_type") or "Unknown").strip()
        event_type_counts[ev_type] += 1

        for dp in ev.get("device_problem_codes") or []:
            if isinstance(dp, str) and dp.strip():
                device_problem_counts[dp.strip()] += 1
        for dp_text in ev.get("device_problem_text") or []:
            if isinstance(dp_text, str) and dp_text.strip():
                device_problem_counts[dp_text.strip()] += 1

        for patient in ev.get("patient") or []:
            for pp in patient.get("patient_problems") or []:
                if isinstance(pp, str) and pp.strip():
                    patient_problem_counts[pp.strip()] += 1

    return {
        "product_code": product_code.upper(),
        "sampled_event_count": len(events),
        "event_type_counts": dict(event_type_counts.most_common(10)),
        "top_device_problems": [
            {"problem": name, "count": cnt}
            for name, cnt in device_problem_counts.most_common(10)
        ],
        "top_patient_problems": [
            {"problem": name, "count": cnt}
            for name, cnt in patient_problem_counts.most_common(10)
        ],
        "passive_surveillance_note": (
            "Raw MAUDE report counts only; lacks device sales denominator and does not represent failure rate %."
        ),
    }


def normalize_510k_record(
    raw: dict[str, Any],
    predicates: list[dict[str, Any]],
    extraction_status: str,
    summary_pdf_url: str | None,
    maude_summary: dict[str, Any] | None,
    recalls: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble the canonical enriched 510(k) output record."""
    k_number = (raw.get("k_number") or "").strip().upper()
    return {
        "k_number": k_number,
        "device_name": (raw.get("device_name") or "").strip(),
        "applicant": (raw.get("applicant") or "").strip(),
        "product_code": (raw.get("product_code") or "").strip().upper(),
        "advisory_committee_description": raw.get("advisory_committee_description") or "",
        "clearance_type": raw.get("clearance_type") or "",
        "decision_code": raw.get("decision_code") or "",
        "decision_description": raw.get("decision_description") or "",
        "decision_date": raw.get("decision_date") or "",
        "date_received": raw.get("date_received") or "",
        "statement_or_summary": raw.get("statement_or_summary") or "",
        "summary_pdf_url": summary_pdf_url,
        "predicate_extraction_status": extraction_status,
        "predicate_count": len(predicates),
        "predicate_devices": predicates,
        "maude_product_code_summary": maude_summary,
        "linked_recall_count": len(recalls),
        "linked_recalls": [
            {
                "recall_number": r.get("res_event_number") or r.get("product_res_number") or "",
                "event_date_initiated": r.get("event_date_initiated") or "",
                "root_cause_description": r.get("root_cause_description") or "",
                "recall_status": r.get("recall_status") or "",
                "firm_fei_number": r.get("firm_fei_number") or "",
            }
            for r in recalls[:20]
        ],
        "disclaimer": DISCLAIMER,
    }
