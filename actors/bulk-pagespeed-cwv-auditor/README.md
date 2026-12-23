# Bulk PageSpeed Insights & Core Web Vitals Auditor

Audit dozens or hundreds of URLs in batch using Google's official **PageSpeed Insights API v5**—returning Lighthouse **Performance, SEO, Accessibility & Best-Practices** scores, **Core Web Vitals** (`LCP`, `INP`, `CLS`, `FCP`, `TTFB`, `TBT`), real CrUX field-data pass/fail status, and the **top failing optimization opportunities** with estimated millisecond savings.

## Pay-Per-Event (PPE) Pricing
- `apify-actor-start`: \$0.02 per run
- `pagespeed-audit`: \$0.008 per URL × strategy audit

## Built for SEO Agencies, Clay & n8n
- **Zero Headless Browser Bloat:** Runs cleanly in 256 MB RAM calling Google's official PSI v5 API directly (graceful fallback timing metrics if Google rate-limits unauthenticated bursts).
- **Agency Sales Weapon:** Enrich prospect domain lists in Clay/n8n with exact mobile Performance/SEO/A11y grades and top actionable bottlenecks.
