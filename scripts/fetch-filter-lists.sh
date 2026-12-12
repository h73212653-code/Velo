#!/usr/bin/env bash
# Refresh the filter lists that Velo ships next to the binary.
#
# The copy in resources/filter-lists is what makes ad blocking work on the very
# first page load, before anything has been downloaded. It is refreshed from the
# upstream URLs on demand (and periodically by the browser at runtime), so a
# checkout stays usable offline while releases can be refreshed before packing.
#
# Usage: scripts/fetch-filter-lists.sh [--offline]
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIST_DIR="${ROOT_DIR}/resources/filter-lists"
OFFLINE="${1:-}"

# Must match kDefaultFilterLists in
# src/brave/components/brave_shields/core/browser/ad_block_service.cc
LISTS=(
  "easylist.txt|https://easylist.to/easylist/easylist.txt"
  "easyprivacy.txt|https://easylist.to/easylist/easyprivacy.txt"
  "brave-unbreak.txt|https://raw.githubusercontent.com/brave/adblock-lists/master/brave-unbreak.txt"
  "ublock-filters.txt|https://raw.githubusercontent.com/uBlockOrigin/uAssets/master/filters/filters.txt"
)

mkdir -p "${LIST_DIR}"

if [ "${OFFLINE}" = "--offline" ]; then
  echo "[info] --offline given; keeping the filter lists already in the checkout"
  exit 0
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "[warn] curl not found; keeping the filter lists already in the checkout"
  exit 0
fi

for entry in "${LISTS[@]}"; do
  name="${entry%%|*}"
  url="${entry#*|}"
  tmp="${LIST_DIR}/${name}.tmp"
  if ! curl -fsSL --retry 3 --retry-delay 2 --max-time 120 -o "${tmp}" "${url}"; then
    rm -f "${tmp}"
    echo "[warn] could not refresh ${name}; keeping the copy in the checkout"
    continue
  fi
  if [ ! -s "${tmp}" ]; then
    rm -f "${tmp}"
    echo "[warn] ${name} came back empty; keeping the copy in the checkout"
    continue
  fi
  mv "${tmp}" "${LIST_DIR}/${name}"
  echo "[info] refreshed ${name} ($(wc -c < "${LIST_DIR}/${name}") bytes)"
done

echo "[info] filter lists in ${LIST_DIR}:"
for entry in "${LISTS[@]}"; do
  name="${entry%%|*}"
  version="$(sed -n 's/^! Version: *\([0-9]*\).*/\1/p; s/^! Last modified: *\(.*\)/\1/p' "${LIST_DIR}/${name}" 2>/dev/null | head -1)"
  echo "  ${name} ${version:-unknown}"
done
