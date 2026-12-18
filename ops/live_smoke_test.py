#!/usr/bin/env python3
"""Live end-to-end smoke test against all 5 official public APIs (pure stdlib)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = "OpenRegFoundry/1.0 (+https://openregfoundry.dev; public-data-research)"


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


def req_json(url: str, method: str = "GET", body: dict | None = None, timeout: int = 20):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def check_all() -> dict:
    load_env()
    out: dict = {}

    # 1. openFDA 510(k) + PDF HEAD + MAUDE
    fda_key = os.getenv("OPENFDA_API_KEY", "")
    key_q = f"&api_key={urllib.parse.quote(fda_key)}" if fda_key else ""
    try:
        st, data = req_json(f'https://api.fda.gov/device/510k.json?search=product_code:"QAS"&limit=2{key_q}')
        sample = (data.get("results") or [{}])[0]
        k_num = sample.get("k_number", "")
        # Check FDA PDF reachability
        pdf_status = None
        if k_num.startswith("K") and len(k_num) == 7:
            yy = int(k_num[1:3])
            folder = f"pdf{yy}" if yy >= 2 else "pdf"
            pdf_url = f"https://www.accessdata.fda.gov/cdrh_docs/{folder}/{k_num}.pdf"
            try:
                preq = urllib.request.Request(pdf_url, headers={"User-Agent": UA}, method="HEAD")
                with urllib.request.urlopen(preq, timeout=15) as presp:
                    pdf_status = presp.status
            except urllib.error.HTTPError as he:
                pdf_status = he.code
        out["fda_510k"] = {
            "status": st,
            "sample_k_number": k_num,
            "statement_or_summary": sample.get("statement_or_summary"),
            "pdf_head_status": pdf_status,
            "keys": sorted(sample.keys())[:12],
        }
    except Exception as exc:
        out["fda_510k"] = {"error": str(exc)}

    # 2. EU EUDAMED
    try:
        st, data = req_json(
            "https://ec.europa.eu/tools/eudamed/api/devices/udiDiData?page=0&pageSize=2&size=2&iso2Code=en&languageIso2Code=en"
        )
        items = data.get("content") or data.get("data") or data.get("results") or []
        first = items[0] if isinstance(items, list) and items else {}
        out["eu_eudamed"] = {
            "status": st,
            "top_keys": sorted(data.keys()) if isinstance(data, dict) else [],
            "count": len(items) if isinstance(items, list) else 0,
            "sample_keys": sorted(first.keys())[:15] if isinstance(first, dict) else [],
        }
    except Exception as exc:
        out["eu_eudamed"] = {"error": str(exc)}

    # 3. ClinicalTrials.gov v2
    try:
        st, data = req_json(
            "https://clinicaltrials.gov/api/v2/studies?query.term=radiology&filter.overallStatus=RECRUITING&pageSize=2"
        )
        studies = data.get("studies") or []
        first_nct = studies[0].get("protocolSection", {}).get("identificationModule", {}).get("nctId") if studies else ""
        out["clinicaltrials_v2"] = {"status": st, "count": len(studies), "sample_nct": first_nct}
    except Exception as exc:
        out["clinicaltrials_v2"] = {"error": str(exc)}

    # 4. CMS Health Deficiencies + Provider Info
    try:
        st1, d1 = req_json(
            "https://data.cms.gov/provider-data/api/1/datastore/query/r5ix-sfxw/0",
            method="POST",
            body={"limit": 2},
        )
        r1 = (d1.get("results") or [{}])[0]
        st2, d2 = req_json(
            "https://data.cms.gov/provider-data/api/1/datastore/query/4pq5-n9py/0",
            method="POST",
            body={"limit": 2},
        )
        r2 = (d2.get("results") or [{}])[0]
        out["cms"] = {
            "deficiencies_status": st1,
            "deficiencies_keys": sorted(r1.keys())[:15],
            "providers_status": st2,
            "providers_keys": sorted(r2.keys())[:15],
        }
    except Exception as exc:
        out["cms"] = {"error": str(exc)}

    # 5. Socrata 5 cities
    cities = {
        "nyc": "https://data.cityofnewyork.us/resource/rbx6-tga4.json?$limit=1",
        "chicago": "https://data.cityofchicago.org/resource/ydr8-5enu.json?$limit=1",
        "austin": "https://data.austintexas.gov/resource/3syk-w9eu.json?$limit=1",
        "seattle": "https://data.seattle.gov/resource/76t5-zqzr.json?$limit=1",
        "san_francisco": "https://data.sfgov.org/resource/p4e4-a5a7.json?$limit=1",
    }
    city_out = {}
    for name, url in cities.items():
        try:
            st, rows = req_json(url)
            first = rows[0] if isinstance(rows, list) and rows else {}
            city_out[name] = {"status": st, "keys": sorted(first.keys())[:12]}
        except Exception as exc:
            city_out[name] = {"error": str(exc)}
    out["socrata_cities"] = city_out

    return out


if __name__ == "__main__":
    print(json.dumps(check_all(), indent=2))
