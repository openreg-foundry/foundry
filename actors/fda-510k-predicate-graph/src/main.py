"""Apify PPE Actor entrypoint for FDA 510(k) Predicate Graph & MAUDE Radar."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .extractor import (
    build_summary_pdf_url,
    extract_pages_from_pdf_bytes,
    extract_predicates_from_pages,
    normalize_510k_record,
    summarize_maude_events,
)

OPENFDA_BASE = "https://api.fda.gov/device"
USER_AGENT = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


def _build_510k_search_query(actor_input: dict[str, Any]) -> str:
    clauses: list[str] = []
    k_numbers = [k.strip().upper() for k in (actor_input.get("kNumbers") or []) if k and k.strip()]
    product_codes = [p.strip().upper() for p in (actor_input.get("productCodes") or []) if p and p.strip()]
    applicant = (actor_input.get("applicantQuery") or "").strip()
    date_from = (actor_input.get("decisionDateFrom") or "").strip()

    if k_numbers:
        clauses.append("(" + "+OR+".join(f'k_number:"{k}"' for k in k_numbers) + ")")
    if product_codes:
        clauses.append("(" + "+OR+".join(f'product_code:"{p}"' for p in product_codes) + ")")
    if applicant:
        safe_app = applicant.replace('"', "")
        clauses.append(f'applicant:"{safe_app}"')
    if date_from and not k_numbers:
        clauses.append(f"decision_date:[{date_from}+TO+2099-12-31]")

    return "+AND+".join(clauses) if clauses else "decision_date:[2025-01-01+TO+2099-12-31]"


async def _fetch_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    api_key: str = "",
    retries: int = 3,
) -> dict[str, Any] | None:
    full_url = f"{url}&api_key={api_key}" if api_key else url
    for attempt in range(retries):
        try:
            resp = await client.get(full_url, timeout=25.0)
            if resp.status_code == 404:
                return None
            if resp.status_code in (429, 500, 502, 503, 504):
                await asyncio.sleep(1.5 * (2**attempt))
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError:
            if attempt == retries - 1:
                return None
            await asyncio.sleep(1.5 * (2**attempt))
    return None


async def _fetch_pdf_predicates(
    client: httpx.AsyncClient,
    k_number: str,
    statement_or_summary: str,
) -> tuple[list[dict[str, Any]], str, str | None]:
    if statement_or_summary.strip().lower() == "statement":
        return [], "statement_no_public_summary_21cfr807_93", None

    try:
        pdf_url = build_summary_pdf_url(k_number)
    except ValueError:
        return [], "invalid_k_number", None

    for attempt in range(2):
        try:
            resp = await client.get(pdf_url, timeout=30.0, follow_redirects=True)
            if resp.status_code == 404:
                return [], "summary_pdf_not_found_404", pdf_url
            if resp.status_code in (429, 500, 502, 503, 504):
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            pages, note = extract_pages_from_pdf_bytes(resp.content)
            if note != "ok":
                return [], note, pdf_url
            predicates = extract_predicates_from_pages(pages, k_number)
            status = "extracted_from_summary_pdf" if predicates else "summary_pdf_parsed_no_predicates_found"
            return predicates, status, pdf_url
        except Exception:
            if attempt == 1:
                return [], "pdf_fetch_or_parse_error", pdf_url
            await asyncio.sleep(1.5)
    return [], "pdf_fetch_or_parse_error", pdf_url


async def run_pipeline(
    actor_input: dict[str, Any],
    on_record=None,
) -> list[dict[str, Any]]:
    api_key = (actor_input.get("openFdaApiKey") or os.getenv("OPENFDA_API_KEY") or "").strip()
    max_records = max(1, min(int(actor_input.get("maxRecords", 25)), 500))
    extract_pdfs = bool(actor_input.get("extractPdfPredicates", True))
    include_maude = bool(actor_input.get("includeMaudeTrends", True))
    include_recalls = bool(actor_input.get("includeRecalls", True))

    search_q = _build_510k_search_query(actor_input)

    results: list[dict[str, Any]] = []
    maude_cache: dict[str, dict[str, Any]] = {}
    sem = asyncio.Semaphore(5)

    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}) as client:
        # 1. Fetch 510(k) records in batches of up to 100
        raw_510ks: list[dict[str, Any]] = []
        skip = 0
        while len(raw_510ks) < max_records:
            batch_limit = min(100, max_records - len(raw_510ks))
            url = f"{OPENFDA_BASE}/510k.json?search={search_q}&limit={batch_limit}&skip={skip}"
            payload = await _fetch_json_with_retry(client, url, api_key=api_key)
            if not payload or not payload.get("results"):
                break
            batch = payload["results"]
            raw_510ks.extend(batch)
            if len(batch) < batch_limit:
                break
            skip += batch_limit

        target_rows = raw_510ks[:max_records]

        # 2. Pre-fetch MAUDE rollups once per unique product code
        if include_maude:
            unique_codes = sorted({(r.get("product_code") or "").strip().upper() for r in target_rows if r.get("product_code")})
            for pc in unique_codes:
                maude_url = (
                    f"{OPENFDA_BASE}/event.json?"
                    f'search=device.device_report_product_code:"{pc}"&limit=100'
                )
                maude_payload = await _fetch_json_with_retry(client, maude_url, api_key=api_key)
                maude_cache[pc] = summarize_maude_events(pc, (maude_payload or {}).get("results") or [])

        # 3. Enrich clearances concurrently (5x speedup) and stream records immediately
        async def _enrich_one(raw: dict[str, Any]) -> dict[str, Any]:
            async with sem:
                k_number = (raw.get("k_number") or "").strip().upper()
                product_code = (raw.get("product_code") or "").strip().upper()
                stmt_or_sum = (raw.get("statement_or_summary") or "").strip()

                predicates: list[dict[str, Any]] = []
                extraction_status = "skipped_by_input"
                summary_pdf_url: str | None = None
                if extract_pdfs and k_number:
                    predicates, extraction_status, summary_pdf_url = await _fetch_pdf_predicates(
                        client, k_number, stmt_or_sum
                    )

                recalls: list[dict[str, Any]] = []
                if include_recalls and k_number:
                    recall_url = f'{OPENFDA_BASE}/recall.json?search=k_numbers:"{k_number}"&limit=20'
                    recall_payload = await _fetch_json_with_retry(client, recall_url, api_key=api_key)
                    recalls = (recall_payload or {}).get("results") or []

                record = normalize_510k_record(
                    raw=raw,
                    predicates=predicates,
                    extraction_status=extraction_status,
                    summary_pdf_url=summary_pdf_url,
                    maude_summary=maude_cache.get(product_code),
                    recalls=recalls,
                )
                if on_record is not None:
                    await on_record(record)
                return record

        tasks = [asyncio.create_task(_enrich_one(raw)) for raw in target_rows]
        results = list(await asyncio.gather(*tasks))

    return results


async def main() -> None:
    try:
        from apify import Actor
    except ImportError:
        Actor = None

    if Actor is not None and os.getenv("APIFY_IS_AT_HOME") == "1":
        async with Actor:
            actor_input = await Actor.get_input() or {}
            await Actor.charge(event_name="apify-actor-start")

            async def _push(rec: dict[str, Any]) -> None:
                await Actor.push_data(rec, charged_event_name="enriched-510k-record")

            records = await run_pipeline(actor_input, on_record=_push)
            Actor.log.info(f"Finished enriching {len(records)} FDA 510(k) records.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"kNumbers": ["K231290"], "maxRecords": 5}
        records = await run_pipeline(raw_input)
        print(json.dumps(records, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
