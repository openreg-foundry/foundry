"""Deterministic PDF-to-Markdown, table formatter, and RAG chunker."""

from __future__ import annotations

import io
import re
from typing import Any


def table_to_markdown(rows: list[list[str | None]]) -> str:
    clean_rows = [[re.sub(r"\s+", " ", (c or "").strip()).replace("|", "\\|") for c in row] for row in rows if row]
    if not clean_rows:
        return ""
    width = max(len(r) for r in clean_rows)
    padded = [r + [""] * (width - len(r)) for r in clean_rows]
    header = "| " + " | ".join(padded[0]) + " |"
    sep = "| " + " | ".join(["---"] * width) + " |"
    body = ["| " + " | ".join(r) + " |" for r in padded[1:]]
    return "\n".join([header, sep, *body])


def chunk_markdown(markdown: str, chunk_size_chars: int = 2000, overlap_chars: int = 200) -> list[dict[str, Any]]:
    if chunk_size_chars <= 0 or not markdown:
        return []
    chunks = []
    step = max(200, chunk_size_chars - min(overlap_chars, chunk_size_chars // 4))
    idx = 0
    chunk_id = 0
    while idx < len(markdown):
        text = markdown[idx : idx + chunk_size_chars].strip()
        if text:
            chunks.append({
                "chunk_index": chunk_id,
                "char_start": idx,
                "char_end": min(len(markdown), idx + chunk_size_chars),
                "estimated_tokens": max(1, len(text) // 4),
                "text": text,
            })
            chunk_id += 1
        idx += step
    return chunks


def parse_pdf_bytes_to_rag(
    pdf_url: str,
    pdf_bytes: bytes,
    extract_tables: bool = True,
    chunk_size_chars: int = 2000,
    max_pages: int = 50,
) -> dict[str, Any]:
    import pdfplumber

    pages_md: list[str] = []
    extracted_tables: list[dict[str, Any]] = []
    metadata: dict[str, str] = {}

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        raw_meta = pdf.metadata or {}
        metadata = {str(k): str(v) for k, v in raw_meta.items() if v not in (None, "")}
        total_pages = len(pdf.pages)

        for page_idx, page in enumerate(pdf.pages[:max_pages], start=1):
            text = (page.extract_text() or "").strip()
            block = [f"## Page {page_idx}", text] if text else [f"## Page {page_idx}"]

            if extract_tables:
                raw_tables = page.extract_tables() or []
                for t_idx, tbl in enumerate(raw_tables):
                    md_tbl = table_to_markdown(tbl)
                    if md_tbl:
                        extracted_tables.append({
                            "page": page_idx,
                            "table_index": t_idx,
                            "row_count": len(tbl),
                            "markdown": md_tbl,
                        })
                        block.append("\n" + md_tbl)
            pages_md.append("\n\n".join(block))

    full_md = "\n\n---\n\n".join(pages_md)
    words = len(full_md.split())
    est_tokens = max(1, len(full_md) // 4) if full_md else 0
    chunks = chunk_markdown(full_md, chunk_size_chars=chunk_size_chars)

    return {
        "pdf_url": pdf_url,
        "title": metadata.get("Title") or pdf_url.rsplit("/", 1)[-1],
        "author": metadata.get("Author") or "",
        "page_count": total_pages,
        "pages_parsed": min(total_pages, max_pages),
        "word_count": words,
        "estimated_tokens": est_tokens,
        "table_count": len(extracted_tables),
        "chunk_count": len(chunks),
        "is_scanned_image_pdf": words < 15,
        "metadata": metadata,
        "markdown": full_md,
        "tables": extracted_tables[:50],
        "rag_chunks": chunks[:200],
    }
