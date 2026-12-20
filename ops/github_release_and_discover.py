#!/usr/bin/env python3
"""Set GitHub repository topics, create v1.0.0 release, and dispatch Official MCP Registry OIDC workflow."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")

ROOT = Path(__file__).resolve().parents[1]


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def gh_api(path: str, token: str, method: str = "GET", body: dict | None = None):
    url = f"https://api.github.com{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "OpenRegFoundry/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw) if raw else {}


def main() -> int:
    load_env()
    token = os.getenv("GH_TOKEN", "").strip()
    org = os.getenv("GH_ORG", "openreg-foundry").strip()
    repo = "foundry"
    if not token:
        raise SystemExit("ERROR: GH_TOKEN missing")

    results: dict = {}

    # 1. Set high-intent discovery topics + homepage URL
    st, _ = gh_api(
        f"/repos/{org}/{repo}",
        token,
        method="PATCH",
        body={
            "homepage": "https://openreg-foundry.pages.dev",
            "description": "Zero-proxy FDA 510(k) PDF predicate graphs, ClinicalTrials.gov device trials, CMS deficiencies, US commercial permits & USASpending recompete radar — Apify Actors, MCP server (@tom-openreg-foundry/mcp-server), n8n & Clay templates.",
        },
    )
    results["repo_patch_status"] = st

    st_topics, _ = gh_api(
        f"/repos/{org}/{repo}/topics",
        token,
        method="PUT",
        body={
            "names": [
                "mcp",
                "mcp-server",
                "model-context-protocol",
                "fda",
                "510k",
                "clinicaltrials",
                "cms",
                "building-permits",
                "usaspending",
                "apify",
                "n8n",
                "clay",
            ]
        },
    )
    results["topics_status"] = st_topics

    # 2. Ensure GitHub Release v1.0.0 exists
    try:
        _, rel = gh_api(f"/repos/{org}/{repo}/releases/tags/v1.0.0", token)
        results["release"] = {"created": False, "html_url": rel.get("html_url")}
    except urllib.error.HTTPError as he:
        if he.code != 404:
            raise
        _, rel = gh_api(
            f"/repos/{org}/{repo}/releases",
            token,
            method="POST",
            body={
                "tag_name": "v1.0.0",
                "name": "v1.0.0 — Initial Launch (4 Published Apify Actors + npm MCP Server + Weekly GEO Site)",
                "body": (
                    "Initial production release of **OpenReg Foundry**:\n\n"
                    "- Published MCP Server on npm: `@tom-openreg-foundry/mcp-server@1.0.0`\n"
                    "- 4 Live Monetized Apify Store Actors (`fda-510k-predicate-graph`, `clinicaltrials-device-intel`, `cms-facility-deficiencies`, `us-commercial-permits-unified`) + new `usaspending-recompete-radar`\n"
                    "- Live GEO micro-site & weekly sample tables: https://openreg-foundry.pages.dev\n"
                    "- Ready-to-import n8n workflows & Clay HTTP recipes\n"
                ),
            },
        )
        results["release"] = {"created": True, "html_url": rel.get("html_url")}

    # 3. Trigger Official MCP Registry GitHub OIDC publish workflow
    try:
        st_wf, _ = gh_api(
            f"/repos/{org}/{repo}/actions/workflows/publish-mcp-registry.yml/dispatches",
            token,
            method="POST",
            body={"ref": "main"},
        )
        results["mcp_registry_workflow_dispatch"] = st_wf
    except urllib.error.HTTPError as he:
        results["mcp_registry_workflow_dispatch_error"] = f"{he.code}: {he.read().decode('utf-8', errors='replace')[:300]}"

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
