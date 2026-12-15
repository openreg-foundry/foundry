#!/usr/bin/env bash
set -euo pipefail

# OpenReg Foundry — Push all 5 Apify PPE Actors via apify-cli
# Requires APIFY_TOKEN in environment (or `apify login`).

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ACTORS=(
  "fda-510k-predicate-graph"
  "eu-eudamed-device-extractor"
  "clinicaltrials-device-intel"
  "cms-facility-deficiencies"
  "us-commercial-permits-unified"
)

if ! command -v apify >/dev/null 2>&1; then
  echo "apify-cli not found. Install with: npm install -g apify-cli"
  exit 1
fi

for slug in "${ACTORS[@]}"; do
  echo "==> Deploying actor: ${slug}"
  (cd "${ROOT_DIR}/actors/${slug}" && apify push)
done

echo "All 5 actors pushed. Next: configure Pay-Per-Event slugs in Apify Console > Monetization before setting public."
