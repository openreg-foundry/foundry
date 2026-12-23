# RAG PDF to Markdown, Tables & Token Chunker

Turn any batch of public PDF URLs into **clean LLM/RAG-ready Markdown**, extracted **structured JSON & Markdown tables**, document metadata, **estimated token counts**, and **overlapping RAG chunks** ready for OpenAI/Pinecone/Supabase pgvector/n8n pipelines.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.02 per run
- `parsed-pdf-document`: \$0.005 per converted PDF document

## Why Choose This?
- Pure deterministic `pdfplumber` extraction — **100% reliable, zero anti-bot breakage, zero proxies**, 256–512 MB RAM.
- Returns both full document Markdown AND structured `tables` + `rag_chunks` with page citations so your n8n/LangGraph pipeline skips custom chunking scripts.
