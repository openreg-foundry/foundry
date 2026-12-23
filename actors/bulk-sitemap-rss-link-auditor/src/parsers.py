"""Deterministic XML parser for Sitemap, SitemapIndex, RSS 2.0, and Atom feeds."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def parse_sitemap_xml(xml_text: str) -> tuple[list[str], list[dict[str, Any]]]:
    """Return (child_sitemap_urls, leaf_url_entries) from a sitemap XML document."""
    root = ET.fromstring(xml_text.strip())
    root_name = _strip_ns(root.tag)
    child_sitemaps: list[str] = []
    entries: list[dict[str, Any]] = []

    if root_name == "sitemapindex":
        for elem in root:
            if _strip_ns(elem.tag) == "sitemap":
                for child in elem:
                    if _strip_ns(child.tag) == "loc" and child.text:
                        child_sitemaps.append(child.text.strip())
    elif root_name == "urlset":
        for elem in root:
            if _strip_ns(elem.tag) == "url":
                loc = ""
                lastmod = ""
                priority = ""
                for child in elem:
                    cn = _strip_ns(child.tag)
                    if cn == "loc" and child.text:
                        loc = child.text.strip()
                    elif cn == "lastmod" and child.text:
                        lastmod = child.text.strip()
                    elif cn == "priority" and child.text:
                        priority = child.text.strip()
                if loc:
                    entries.append({
                        "mode": "sitemap",
                        "url": loc,
                        "title": "",
                        "published_or_lastmod": lastmod,
                        "priority": priority,
                        "http_status": None,
                        "is_broken": None,
                        "redirect_count": None,
                    })
    return child_sitemaps, entries


def parse_rss_or_atom(xml_text: str, feed_url: str) -> list[dict[str, Any]]:
    """Parse RSS 2.0 or Atom XML feed into uniform structured items."""
    root = ET.fromstring(xml_text.strip())
    root_name = _strip_ns(root.tag)
    items: list[dict[str, Any]] = []

    if root_name == "rss":
        for item in root.iter():
            if _strip_ns(item.tag) != "item":
                continue
            rec = {"title": "", "url": "", "published_or_lastmod": "", "summary": ""}
            for child in item:
                cn = _strip_ns(child.tag)
                txt = (child.text or "").strip()
                if cn == "title":
                    rec["title"] = txt
                elif cn == "link":
                    rec["url"] = txt
                elif cn in ("pubdate", "date"):
                    rec["published_or_lastmod"] = txt
                elif cn == "description":
                    rec["summary"] = txt[:400]
            if rec["url"] or rec["title"]:
                items.append({
                    "mode": "rss",
                    "feed_url": feed_url,
                    **rec,
                    "http_status": None,
                    "is_broken": None,
                    "redirect_count": None,
                })
    elif root_name == "feed":
        for entry in root:
            if _strip_ns(entry.tag) != "entry":
                continue
            rec = {"title": "", "url": "", "published_or_lastmod": "", "summary": ""}
            for child in entry:
                cn = _strip_ns(child.tag)
                txt = (child.text or "").strip()
                if cn == "title":
                    rec["title"] = txt
                elif cn == "link":
                    href = child.attrib.get("href") or txt
                    if href and not rec["url"]:
                        rec["url"] = href.strip()
                elif cn in ("updated", "published") and not rec["published_or_lastmod"]:
                    rec["published_or_lastmod"] = txt
                elif cn in ("summary", "content") and not rec["summary"]:
                    rec["summary"] = txt[:400]
            if rec["url"] or rec["title"]:
                items.append({
                    "mode": "rss",
                    "feed_url": feed_url,
                    **rec,
                    "http_status": None,
                    "is_broken": None,
                    "redirect_count": None,
                })
    return items
