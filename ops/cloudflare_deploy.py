#!/usr/bin/env python3
"""Ensure Cloudflare Pages project exists and print deploy status (uses Cloudflare API v4)."""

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


def cf_api(path: str, token: str, method: str = "GET", body: dict | None = None):
    url = f"https://api.cloudflare.com/client/v4{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    load_env()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    project_name = sys.argv[1] if len(sys.argv) > 1 else "openreg-foundry"
    if not token or not account_id:
        print("ERROR: CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID missing in .env", file=sys.stderr)
        return 1

    # Ensure Pages project exists
    try:
        proj = cf_api(f"/accounts/{account_id}/pages/projects/{project_name}", token)
        subdomain = proj["result"]["subdomain"]
    except urllib.error.HTTPError as he:
        if he.code != 404:
            raise
        created = cf_api(
            f"/accounts/{account_id}/pages/projects",
            token,
            method="POST",
            body={"name": project_name, "production_branch": "main"},
        )
        subdomain = created["result"]["subdomain"]

    env = os.environ.copy()
    env["CLOUDFLARE_API_TOKEN"] = token
    env["CLOUDFLARE_ACCOUNT_ID"] = account_id
    subprocess.run(
        [
            "npx",
            "--yes",
            "wrangler@latest",
            "pages",
            "deploy",
            str(ROOT / "public-site"),
            "--project-name",
            project_name,
            "--branch",
            "main",
        ],
        env=env,
        check=True,
    )
    print(json.dumps({"project": project_name, "live_url": f"https://{subdomain}"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
