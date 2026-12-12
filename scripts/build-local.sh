#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="${ROOT_DIR}/src"
BRAVE_DIR="${SRC_DIR}/brave"
OUT_DIR="${SRC_DIR}/out/Release"

if [ ! -d "${BRAVE_DIR}" ]; then
  echo "[error] ${BRAVE_DIR} not found. Run ./scripts/init.sh first." >&2
  exit 1
fi

# Check total memory (RAM + swap) for safe Chromium linking
MEM_MB="$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)"
SWAP_MB="$(awk '/SwapTotal/ {print int($2/1024)}' /proc/meminfo)"
TOTAL_MB="$((MEM_MB + SWAP_MB))"
echo "[info] Detected RAM: ${MEM_MB} MB, Swap: ${SWAP_MB} MB (Total: ${TOTAL_MB} MB)"

if [ "${TOTAL_MB}" -lt 24000 ]; then
  echo "[warn] Total RAM+Swap (${TOTAL_MB} MB) is below 24 GB; linking Chromium may OOM."
  echo "       Recommended: add temporary 16 GB swap on NVMe before building:"
  echo "         sudo fallocate -l 16G /swapfile_velo && sudo chmod 600 /swapfile_velo"
  echo "         sudo mkswap /swapfile_velo && sudo swapon /swapfile_velo"
fi

echo "[info] Applying Velo branding, de-bloat, and low-RAM patches..."
python3 "${ROOT_DIR}/scripts/apply-velo.py" --brave-dir "${BRAVE_DIR}"

mkdir -p "${OUT_DIR}"
{
  echo 'import("//out/Release/args_generated.gni")'
  echo ''
  cat "${ROOT_DIR}/config/velo.gn"
  cat <<'EOF'

# --- Local Low-RAM Linker Overrides ---
is_official_build = false
use_thin_lto = false
concurrent_links = 1
EOF
} > "${OUT_DIR}/args.gn"

# Cap ninja/siso jobs conservatively to avoid OOM
CORES="$(nproc)"
JOBS="${VELO_BUILD_JOBS:-$(( CORES > 4 ? 4 : CORES ))}"

cd "${BRAVE_DIR}"
echo "[info] Generating Ninja files and building Velo (jobs=${JOBS})..."
pnpm run build Release --ninja "j:${JOBS}"

# The browser looks for its default filter lists next to the binary, so keep a
# copy in the out directory as well as in the AppImage.
echo "[info] Installing bundled filter lists..."
"${ROOT_DIR}/scripts/fetch-filter-lists.sh" || true
mkdir -p "${OUT_DIR}/velo-filter-lists"
cp -f "${ROOT_DIR}"/resources/filter-lists/*.txt "${OUT_DIR}/velo-filter-lists/"

echo "[done] Build finished. Output binary: ${OUT_DIR}/velo"
echo "       Optional low-RAM system policy: sudo install -Dm644 ${ROOT_DIR}/policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json"
