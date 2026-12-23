# Bulk Sitemap, RSS Feed & Broken Link SEO Auditor

Three high-frequency SEO & automation utilities in **one ultra-fast 256 MB async HTTP Actor**:
1. **Recursive Sitemap Extractor (`mode: "sitemap"`):** Accepts a domain, `robots.txt`, or `sitemap.xml`, automatically traverses nested `<sitemapindex>` trees, and optionally verifies live HTTP status codes.
2. **RSS & Atom Feed Reader (`mode: "rss"`):** Parses any RSS 2.0 or Atom feed into clean structured JSON (`url`, `title`, `published_or_lastmod`, `summary`, `author`).
3. **Bulk Dead-Link & Redirect Auditor (`mode: "audit_urls"`):** Checks bulk URL lists for `4xx`/`5xx` broken links, redirect hop counts, final destination URLs, and response latency.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.02 per run
- `audited-url-item`: \$0.002 per extracted or audited URL/feed item
