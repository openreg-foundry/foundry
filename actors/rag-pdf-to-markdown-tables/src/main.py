"""Apify PPE Actor entrypoint for RAG PDF to Markdown, Tables & Token Chunker."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

from .converter import parse_pdf_bytes_to_rag

USER_AGENT = "OpenRegFoundry/1.0 (+https://openreg-foundry.pages.dev)"


async def run_pipeline(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    urls = [str(u).strip() for u in (actor_input.get("pdfUrls") or []) if u and str(u).strip()][:50]
    extract_tables = bool(actor_input.get("extractTables", True))
    chunk_size = int(actor_input.get("chunkSizeChars", 2000))
    max_pages = max(1, min(int(actor_input.get("maxPagesPerPdf", 50)), 300))

    results: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        for url in urls:
            try:
                resp = await client.get(url, timeout=45.0)
                resp.raise_for_status()
                rec = parse_pdf_bytes_to_rag(
                    pdf_url=url,
                    pdf_bytes=resp.content,
                    extract_tables=extract_tables,
                    chunk_size_chars=chunk_size,
                    max_pages=max_pages,
                )
                results.append(rec)
            except Exception as exc:
                results.append({"pdf_url": url, "error": str(exc)})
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
            records = await run_pipeline(actor_input)
            for rec in records:
                await Actor.push_data(rec, charged_event_name="parsed-pdf-document")
            Actor.log.info(f"Parsed {len(records)} PDFs to RAG Markdown.")
    else:
        raw_input = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"pdfUrls": ["https://www.accessdata.fda.gov/cdrh_docs/pdf23/K233247.pdf"]}
        print(json.dumps(await run_pipeline(raw_input), indent=2)[:2000])


if __name__ == "__main__":
    asyncio.run(main())
