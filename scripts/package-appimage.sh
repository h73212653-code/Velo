#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/src/out/Release"
DIST_DIR="${ROOT_DIR}/dist"
APPDIR="${DIST_DIR}/Velo.AppDir"
APPIMAGE_OUT="${DIST_DIR}/Velo-x86_64.AppImage"

if [ ! -x "${OUT_DIR}/velo" ]; then
  echo "[error] ${OUT_DIR}/velo not found. Run ./scripts/build-local.sh first." >&2
  exit 1
fi

rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/bin" "${APPDIR}/usr/share/icons/hicolor/256x256/apps"

echo "[info] Copying Velo runtime files into ${APPDIR}..."
cp -a "${OUT_DIR}/velo" "${APPDIR}/usr/bin/velo"
[ -f "${OUT_DIR}/velo_sandbox" ] && cp -a "${OUT_DIR}/velo_sandbox" "${APPDIR}/usr/bin/velo_sandbox"
cp -a "${OUT_DIR}/"*.pak "${OUT_DIR}/"*.bin "${OUT_DIR}/"*.dat "${APPDIR}/usr/bin/" 2>/dev/null || true
[ -d "${OUT_DIR}/locales" ] && cp -a "${OUT_DIR}/locales" "${APPDIR}/usr/bin/"
cp -a "${OUT_DIR}/"lib*.so* "${APPDIR}/usr/bin/" 2>/dev/null || true

# The browser loads its default filter lists from velo-filter-lists/ next to the
# binary; that is what makes ad blocking work before the first download.
if [ -d "${ROOT_DIR}/resources/filter-lists" ]; then
  echo "[info] Bundling default filter lists..."
  mkdir -p "${APPDIR}/usr/bin/velo-filter-lists"
  cp -f "${ROOT_DIR}"/resources/filter-lists/*.txt "${APPDIR}/usr/bin/velo-filter-lists/"
else
  echo "[warn] resources/filter-lists is missing; a new profile will download"
  echo "       the lists on first run instead of blocking immediately"
fi

if command -v strip >/dev/null 2>&1; then
  echo "[info] Stripping debug symbols from AppDir binaries..."
  strip --strip-unneeded "${APPDIR}/usr/bin/velo" || true
  [ -f "${APPDIR}/usr/bin/velo_sandbox" ] && strip --strip-unneeded "${APPDIR}/usr/bin/velo_sandbox" || true
fi

cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/velo.png"
cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/.DirIcon"
cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/usr/share/icons/hicolor/256x256/apps/velo.png"

cat > "${APPDIR}/velo.desktop" <<'EOF'
[Desktop Entry]
Version=1.0
Name=Velo
GenericName=Web Browser
Comment=Navegador web ultraligero con Brave Shields y bajo consumo de memoria
Exec=velo %U
Terminal=false
Type=Application
Icon=velo
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml_xml;x-scheme-handler/http;x-scheme-handler/https;
StartupNotify=true
StartupWMClass=velo
EOF

cat > "${APPDIR}/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="${HERE}/usr/bin:${PATH}"
exec "${HERE}/usr/bin/velo" "$@"
EOF
chmod +x "${APPDIR}/AppRun"

APPIMAGETOOL="$(command -v appimagetool || true)"
if [ -z "${APPIMAGETOOL}" ]; then
  APPIMAGETOOL="${DIST_DIR}/appimagetool-x86_64.AppImage"
  if [ ! -x "${APPIMAGETOOL}" ]; then
    echo "[info] Downloading appimagetool..."
    curl -fsSL -o "${APPIMAGETOOL}" \
      "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    chmod +x "${APPIMAGETOOL}"
  fi
fi

echo "[info] Building ${APPIMAGE_OUT}..."
ARCH=x86_64 "${APPIMAGETOOL}" --appimage-extract-and-run "${APPDIR}" "${APPIMAGE_OUT}"
(cd "${DIST_DIR}" && sha256sum "$(basename "${APPIMAGE_OUT}")" > "$(basename "${APPIMAGE_OUT}").sha256")
echo "[done] AppImage ready: ${APPIMAGE_OUT}"
echo "[done] SHA-256 ready: ${APPIMAGE_OUT}.sha256"
