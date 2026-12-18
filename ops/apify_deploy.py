#!/usr/bin/env python3
"""Deploy and build all 5 OpenReg Foundry Actors directly via Apify REST API v2 (zero CLI install required)."""

from __future__ import annotations

import json
import os
if os.path.exists("/etc/ssl/cert.pem"):
    os.environ.setdefault("SSL_CERT_FILE", "/etc/ssl/cert.pem")
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTORS = [
    "fda-510k-predicate-graph",
    "eu-eudamed-device-extractor",
    "clinicaltrials-device-intel",
    "cms-facility-deficiencies",
    "us-commercial-permits-unified",
]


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


def apify_req(path: str, token: str, method: str = "GET", body: dict | None = None):
    sep = "&" if "?" in path else "?"
    url = f"https://api.apify.com/v2{path}{sep}token={urllib.parse.quote(token)}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        err_body = he.read().decode("utf-8", errors="replace")
        if he.code != 404:
            print(f"Apify API error {he.code} on {method} {path}: {err_body}", file=sys.stderr)
        raise


def collect_source_files(actor_dir: Path) -> list[dict]:
    files = []
    for p in sorted(actor_dir.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        rel = p.relative_to(actor_dir).as_posix()
        files.append({
            "name": rel,
            "format": "TEXT",
            "content": p.read_text(encoding="utf-8"),
        })
    return files


def upsert_and_build_actor(slug: str, token: str, username: str) -> dict:
    actor_dir = ROOT / "actors" / slug
    actor_meta = json.loads((actor_dir / ".actor" / "actor.json").read_text(encoding="utf-8"))
    readme = (actor_dir / "README.md").read_text(encoding="utf-8")
    source_files = collect_source_files(actor_dir)

    version_obj = {
        "versionNumber": "1.0",
        "buildTag": "latest",
        "sourceType": "SOURCE_FILES",
        "sourceFiles": source_files,
        "envVars": [],
    }
    if slug == "fda-510k-predicate-graph" and os.getenv("OPENFDA_API_KEY"):
        version_obj["envVars"].append({
            "name": "OPENFDA_API_KEY",
            "value": os.getenv("OPENFDA_API_KEY"),
            "isSecret": True,
        })

    actor_payload = {
        "name": slug,
        "title": actor_meta["title"],
        "description": actor_meta["description"],
        "defaultRunOptions": {
            "build": "latest",
            "timeoutSecs": 300,
            "memoryMbytes": actor_meta.get("minMemoryMbytes", 256),
        },
        "versions": [version_obj],
    }

    actor_ref = f"{username}~{slug}"
    actor_id = None
    try:
        existing = apify_req(f"/acts/{urllib.parse.quote(actor_ref)}", token, method="GET")
        actor_id = existing["data"]["id"]
        # Update metadata
        apify_req(
            f"/acts/{actor_id}",
            token,
            method="PUT",
            body={
                "title": actor_meta["title"],
                "description": actor_meta["description"],
                "defaultRunOptions": actor_payload["defaultRunOptions"],
            },
        )
        # Upsert version 1.0
        try:
            apify_req(f"/acts/{actor_id}/versions/1.0", token, method="PUT", body=version_obj)
        except urllib.error.HTTPError:
            apify_req(f"/acts/{actor_id}/versions", token, method="POST", body=version_obj)
    except urllib.error.HTTPError as he:
        if he.code != 404:
            raise
        created = apify_req("/acts", token, method="POST", body=actor_payload)
        actor_id = created["data"]["id"]

    # Trigger cloud build
    build = apify_req(f"/acts/{actor_id}/builds?version=1.0&tag=latest", token, method="POST", body={})
    build_id = build["data"]["id"]
    return {
        "slug": slug,
        "actor_id": actor_id,
        "build_id": build_id,
        "console_url": f"https://console.apify.com/actors/{actor_id}",
    }


def wait_for_builds(deployed: list[dict], token: str, timeout_secs: int = 240) -> list[dict]:
    deadline = time.time() + timeout_secs
    pending = {d["slug"]: d for d in deployed}
    final = {}
    while pending and time.time() < deadline:
        for slug, info in list(pending.items()):
            b = apify_req(f"/actor-builds/{info['build_id']}", token, method="GET")["data"]
            st = b.get("status")
            if st in ("SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"):
                info["build_status"] = st
                final[slug] = info
                pending.pop(slug)
        if pending:
            time.sleep(5)
    for slug, info in pending.items():
        info["build_status"] = "TIMEOUT_WAITING"
        final[slug] = info
    return [final[d["slug"]] for d in deployed]


def main() -> int:
    load_env()
    token = os.getenv("APIFY_TOKEN", "").strip()
    username = os.getenv("APIFY_USERNAME", "openreg-foundry").strip()
    if not token:
        print("ERROR: APIFY_TOKEN missing in .env", file=sys.stderr)
        return 1

    target_slugs = sys.argv[1:] if len(sys.argv) > 1 else ACTORS
    deployed = [upsert_and_build_actor(slug, token, username) for slug in target_slugs]
    results = wait_for_builds(deployed, token)
    print(json.dumps(results, indent=2))
    return 0 if all(r.get("build_status") == "SUCCEEDED" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
