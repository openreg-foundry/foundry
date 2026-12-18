#!/usr/bin/env python3
"""Create GitHub repository under GH_ORG and sync Actions secrets via GitHub REST API."""

from __future__ import annotations

import json
import os
if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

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


def ensure_repo(org: str, repo: str, token: str, private: bool = False) -> dict:
    try:
        _, existing = gh_api(f"/repos/{org}/{repo}", token, method="GET")
        return {"created": False, "html_url": existing["html_url"], "clone_url": existing["clone_url"]}
    except urllib.error.HTTPError as he:
        if he.code != 404:
            raise
    _, created = gh_api(
        f"/orgs/{org}/repos",
        token,
        method="POST",
        body={
            "name": repo,
            "description": "OpenReg Foundry — Autonomous canonical regulatory & public-data intelligence Actors, edge-metered MCP server, n8n/Clay templates, and GEO site.",
            "private": private,
            "has_issues": True,
            "has_projects": False,
            "has_wiki": False,
        },
    )
    return {"created": True, "html_url": created["html_url"], "clone_url": created["clone_url"]}


def push_git(org: str, repo: str, token: str) -> None:
    auth_url = f"https://x-access-token:{token}@github.com/{org}/{repo}.git"
    clean_url = f"https://github.com/{org}/{repo}.git"
    # Push using ephemeral auth URL (without -u so token is never written to .git/config)
    subprocess.run(["git", "-C", str(ROOT), "push", auth_url, "main"], check=True)
    remotes = subprocess.run(["git", "-C", str(ROOT), "remote"], capture_output=True, text=True, check=True).stdout.split()
    if "origin" in remotes:
        subprocess.run(["git", "-C", str(ROOT), "remote", "set-url", "origin", clean_url], check=True)
    else:
        subprocess.run(["git", "-C", str(ROOT), "remote", "add", "origin", clean_url], check=True)
    subprocess.run(["git", "-C", str(ROOT), "config", "branch.main.remote", "origin"], check=True)


def main() -> int:
    load_env()
    token = os.getenv("GH_TOKEN", "").strip()
    org = os.getenv("GH_ORG", "openreg-foundry").strip()
    repo = sys.argv[1] if len(sys.argv) > 1 else "foundry"
    if not token:
        print("ERROR: GH_TOKEN missing in .env", file=sys.stderr)
        return 1
    info = ensure_repo(org, repo, token, private=False)
    push_git(org, repo, token)
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
