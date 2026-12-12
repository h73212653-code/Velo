#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BRAVE_CORE_URL="${BRAVE_CORE_URL:-https://github.com/brave/brave-core.git}"
REF_FILE="${ROOT_DIR}/config/brave-core.ref"
SRC_DIR="${ROOT_DIR}/src"
BRAVE_DIR="${SRC_DIR}/brave"

# Priority: BRAVE_CORE_REF env > config/brave-core.ref > master
if [ -z "${BRAVE_CORE_REF:-}" ] && [ -f "${REF_FILE}" ]; then
  BRAVE_CORE_REF="$(grep -vE '^[[:space:]]*(#|$)' "${REF_FILE}" | head -1 | tr -d '[:space:]')"
fi
BRAVE_CORE_REF="${BRAVE_CORE_REF:-master}"

for cmd in git node python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "[error] Missing required tool: $cmd" >&2
    exit 1
  fi
done

if ! command -v pnpm >/dev/null 2>&1; then
  echo "[info] pnpm not found; enabling via corepack or npm..."
  if command -v corepack >/dev/null 2>&1; then
    corepack enable pnpm
  else
    npm install -g pnpm
  fi
fi

# Check free disk space (require at least 80 GB)
FREE_KB="$(df -Pk "${ROOT_DIR}" | awk 'NR==2 {print $4}')"
FREE_GB="$((FREE_KB / 1024 / 1024))"
if [ "${FREE_GB}" -lt 80 ]; then
  echo "[warn] Only ${FREE_GB} GB free on ${ROOT_DIR}. Recommended >= 80 GB for Chromium + Brave."
fi

mkdir -p "${SRC_DIR}"

if [ -d "${BRAVE_DIR}/.git" ]; then
  echo "[info] brave-core already exists at ${BRAVE_DIR} (leaving it untouched)."
elif [[ "${BRAVE_CORE_REF}" =~ ^[0-9a-f]{40}$ ]]; then
  echo "[info] Fetching brave-core commit ${BRAVE_CORE_REF}..."
  mkdir -p "${BRAVE_DIR}"
  cd "${BRAVE_DIR}"
  git init -q
  git remote add origin "${BRAVE_CORE_URL}" 2>/dev/null || git remote set-url origin "${BRAVE_CORE_URL}"
  git fetch --depth=1 origin "${BRAVE_CORE_REF}"
  git checkout -q --detach FETCH_HEAD
else
  echo "[info] Cloning brave-core (${BRAVE_CORE_REF}) into ${BRAVE_DIR}..."
  git clone --depth=1 --branch "${BRAVE_CORE_REF}" "${BRAVE_CORE_URL}" "${BRAVE_DIR}"
fi

cd "${BRAVE_DIR}"
echo "[info] brave-core at $(git rev-parse --short HEAD) (${BRAVE_CORE_REF})"
echo "[info] Running pnpm init (downloads depot_tools & Chromium)..."
pnpm run init

echo "[info] Initialization complete. Next run:"
echo "  python3 ${ROOT_DIR}/scripts/apply-velo.py"
echo "  ${ROOT_DIR}/scripts/build-local.sh"
