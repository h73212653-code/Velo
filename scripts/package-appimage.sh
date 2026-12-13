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

# appimagetool needs scratch space: the runtime unpacks itself, and mksquashfs
# wants room for the image plus its lookup tables. /tmp is a small tmpfs on many
# desktops - it ran full here once and produced an AppImage full of empty files
# while still exiting 0 - so keep the working area on the filesystem that holds
# the output, and clean it up whatever happens.
TMP_WORK="${DIST_DIR}/.tmp"
mkdir -p "${TMP_WORK}"
export TMPDIR="${TMP_WORK}"
trap 'rm -rf "${TMP_WORK}"' EXIT

rm -rf "${APPDIR}"
mkdir -p "${APPDIR}/usr/bin" "${APPDIR}/usr/share/icons/hicolor/256x256/apps"

echo "[info] Copying Velo runtime files into ${APPDIR}..."
cp -a "${OUT_DIR}/velo" "${APPDIR}/usr/bin/velo"
# No SUID helper here on purpose. A mounted AppImage cannot honour the setuid
# bit, so Chromium falls back to unprivileged user namespaces; shipping a helper
# that cannot gain root would only make the failure look like a packaging bug.
# The .deb and .rpm install chrome-sandbox setuid root next to the binary.
# crashpad is looked up by its upstream name next to the binary
cp -a "${OUT_DIR}/chrome_crashpad_handler" "${APPDIR}/usr/bin/chrome_crashpad_handler"
cp -a "${OUT_DIR}/"*.pak "${OUT_DIR}/"*.bin "${OUT_DIR}/"*.dat "${APPDIR}/usr/bin/" 2>/dev/null || true
cp -a "${OUT_DIR}/"lib*.so* "${APPDIR}/usr/bin/" 2>/dev/null || true
# the SwiftShader ICD sits next to libvk_swiftshader.so and is not a *.pak/*.dat
[ -f "${OUT_DIR}/vk_swiftshader_icd.json" ] && cp -a "${OUT_DIR}/vk_swiftshader_icd.json" "${APPDIR}/usr/bin/"

# Data directories the browser loads lazily from the binary's own directory.
for runtime_dir in locales angledata hyphen-data IwaKeyDistribution MEIPreload resources; do
  if [ -d "${OUT_DIR}/${runtime_dir}" ]; then
    echo "[info] Copying ${runtime_dir}/..."
    cp -a "${OUT_DIR}/${runtime_dir}" "${APPDIR}/usr/bin/"
  fi
done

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
  [ -f "${APPDIR}/usr/bin/chrome_crashpad_handler" ] &&
    strip --strip-unneeded "${APPDIR}/usr/bin/chrome_crashpad_handler" || true
fi

cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/velo.png"
cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/.DirIcon"
cp -a "${ROOT_DIR}/branding/icons/product_logo_256.png" "${APPDIR}/usr/share/icons/hicolor/256x256/apps/velo.png"

cat > "${APPDIR}/velo.desktop" <<'EOF'
[Desktop Entry]
Version=1.0
Name=Velo
GenericName=Web Browser
Comment=Navegador web minimalista con Brave Shields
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
# A silent appimagetool failure looks exactly like a successful one: an AppImage of
# the right size whose every file is zero bytes. Read AppRun back out of the image
# and compare the sizes before calling it done.
echo "[info] Checking that ${APPIMAGE_OUT} really contains the app..."
CHECK_DIR="$(mktemp -d "${TMP_WORK}/check.XXXXXX")"
if ! (
  cd "${CHECK_DIR}" &&
  "${APPIMAGE_OUT}" --appimage-extract AppRun >/dev/null 2>&1 &&
  [ -s squashfs-root/AppRun ]
); then
  echo "[error] ${APPIMAGE_OUT} does not contain a readable AppRun: packing failed" >&2
  exit 1
fi
rm -rf "${CHECK_DIR}"

appdir_kb="$(du -sk "${APPDIR}" | cut -f1)"
image_kb="$(du -sk "${APPIMAGE_OUT}" | cut -f1)"
if [ "${image_kb}" -lt "$(( appdir_kb / 10 ))" ]; then
  echo "[error] ${APPIMAGE_OUT} is ${image_kb} KB for a ${appdir_kb} KB AppDir:" >&2
  echo "        the squashfs is missing its contents" >&2
  exit 1
fi

(cd "${DIST_DIR}" && sha256sum "$(basename "${APPIMAGE_OUT}")" > "$(basename "${APPIMAGE_OUT}").sha256")
echo "[done] AppImage ready: ${APPIMAGE_OUT}"
echo "[done] SHA-256 ready: ${APPIMAGE_OUT}.sha256"
