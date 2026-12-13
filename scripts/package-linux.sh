#!/usr/bin/env bash
# Build Velo's .deb and .rpm packages from src/out/Release.
#
# The AppImage carries its own runtime; these two install the same runtime under
# /opt/velo and put a small POSIX wrapper at /usr/bin/velo, so the browser
# behaves identically whichever way it arrived. Everything the package needs is
# derived here: the file list, the modes (including the setuid bit on the
# sandbox helper, installed as chrome-sandbox), the desktop entry, the icons, the
# AppStream metainfo and the license files. scripts/mk-package.py then writes
# both container formats using nothing but the Python standard library, because
# the machine that builds the release is usually an Arch box with neither dpkg
# nor rpm installed.
#
# Usage:
#   scripts/package-linux.sh                 # both formats, from a real build
#   scripts/package-linux.sh --deb           # only the .deb
#   scripts/package-linux.sh --fake          # tiny stub payload, for CI
#   scripts/package-linux.sh --check-deps    # config/runtime-libs vs the binary
#   scripts/package-linux.sh --no-strip      # keep symbols (debugging)
#
# Environment:
#   VELO_PKG_RELEASE   release suffix, default 1
#   VELO_PKG_COMPRESSION  xz (default) or gzip
#   SOURCE_DATE_EPOCH  fixed timestamp for reproducible packages
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/src/out/Release"
DIST_DIR="${ROOT_DIR}/dist"
PKGROOT="${DIST_DIR}/pkgroot"
VERSION="$(tr -d '[:space:]' < "${ROOT_DIR}/config/velo.version")"
RELEASE="${VELO_PKG_RELEASE:-1}"
ARCH="x86_64"
DEB_ARCH="amd64"
BUILD_ROOT="${PKGROOT}"

WANT_DEB=1
WANT_RPM=1
FAKE=0
STRIP=1
CHECK_ONLY=0

for arg in "$@"; do
  case "${arg}" in
    --deb) WANT_RPM=0 ;;
    --rpm) WANT_DEB=0 ;;
    --fake) FAKE=1 ;;
    --no-strip) STRIP=0 ;;
    --check-deps) CHECK_ONLY=1 ;;
    -h|--help) sed -n '2,26p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "[error] unknown argument: ${arg}" >&2; exit 2 ;;
  esac
done

# ---------------------------------------------------------------- dependencies
#
# The packages declare every library the binary actually asks the loader for.
# config/runtime-libs is that list, and this compares it with the DT_NEEDED
# entries of the built binary: a browser that gains a library dependency has to
# gain it in the package metadata too, or the install will look fine and then
# fail to start.
check_dependencies() {
  local declared found
  declared="$(awk '{ sub(/#.*/, ""); gsub(/[[:space:]]/, ""); if (length) print }' \
    "${ROOT_DIR}/config/runtime-libs" | sort -u)"

  if [ "${FAKE}" = 1 ]; then
    echo "[info] --fake: skipping the dependency check (stub payload)"
    return 0
  fi
  if ! command -v objdump >/dev/null 2>&1; then
    echo "[warn] objdump is missing; cannot verify config/runtime-libs" >&2
    return 0
  fi

  found="$(objdump -p "${OUT_DIR}/velo" | awk '/NEEDED/ {print $2}' | sort -u |
    grep -v -e '^ld-linux' -e '^libvelo' || true)"

  if [ "${declared}" = "${found}" ]; then
    echo "[ok] config/runtime-libs matches the binary ($(printf '%s\n' "${found}" | wc -l) libraries)"
    return 0
  fi

  echo "[error] config/runtime-libs does not match $(basename "${OUT_DIR}")/velo" >&2
  echo "--- only in config/runtime-libs:" >&2
  comm -23 <(printf '%s\n' "${declared}") <(printf '%s\n' "${found}") | sed 's/^/- /' >&2 || true
  echo "--- only in the binary:" >&2
  comm -13 <(printf '%s\n' "${declared}") <(printf '%s\n' "${found}") | sed 's/^/+ /' >&2 || true
  echo "    update config/runtime-libs, then re-run with --check-deps" >&2
  return 1
}

if [ "${CHECK_ONLY}" = 1 ]; then
  check_dependencies
  exit 0
fi

if [ "${FAKE}" = 0 ] && [ ! -x "${OUT_DIR}/velo" ]; then
  echo "[error] ${OUT_DIR}/velo not found. Run ./scripts/build-local.sh first," >&2
  echo "        or use --fake to package a stub payload." >&2
  exit 1
fi
if [ -z "${VERSION}" ]; then
  echo "[error] config/velo.version is empty" >&2
  exit 1
fi

# Before anything is compressed: a package whose dependency list does not match
# the binary installs cleanly and then refuses to start, which is the worst way
# to find out.
if [ "${FAKE}" = 0 ]; then
  check_dependencies
fi

rm -rf "${PKGROOT}"
mkdir -p "${PKGROOT}/opt/velo" \
  "${PKGROOT}/usr/bin" \
  "${PKGROOT}/usr/share/applications" \
  "${PKGROOT}/usr/share/licenses/velo" \
  "${PKGROOT}/usr/share/metainfo"

# ---------------------------------------------------------------- runtime tree
if [ "${FAKE}" = 1 ]; then
  echo "[info] --fake: staging a stub runtime (packaging check, not a browser)"
  printf '#!/bin/sh\necho "Velo %s (packaging stub)"\n' "${VERSION}" > "${PKGROOT}/opt/velo/velo"
  printf 'sandbox helper\n' > "${PKGROOT}/opt/velo/chrome-sandbox"
  printf 'crashpad handler\n' > "${PKGROOT}/opt/velo/chrome_crashpad_handler"
  printf 'resource bundle\n' > "${PKGROOT}/opt/velo/velo_100_percent.pak"
  mkdir -p "${PKGROOT}/opt/velo/locales" "${PKGROOT}/opt/velo/velo-filter-lists"
  printf 'locale pack\n' > "${PKGROOT}/opt/velo/locales/en-US.pak"
  printf '! EasyList stub\n' > "${PKGROOT}/opt/velo/velo-filter-lists/easylist.txt"
  # A relative symlink, so the stub exercises the symlink handling of both
  # containers (FILELINKTOS in the RPM file table, the symlink member in the tar).
  ln -sf velo "${PKGROOT}/opt/velo/velo-stub"
  chmod 755 "${PKGROOT}/opt/velo/velo" "${PKGROOT}/opt/velo/chrome_crashpad_handler"
  chmod 644 "${PKGROOT}/opt/velo/velo_100_percent.pak" \
    "${PKGROOT}/opt/velo/locales/en-US.pak" "${PKGROOT}/opt/velo/velo-filter-lists/easylist.txt"
else
  echo "[info] Staging the Velo runtime into ${PKGROOT}/opt/velo..."
  cp -a "${OUT_DIR}/velo" "${PKGROOT}/opt/velo/velo"
  # The crashpad handler is looked up by this exact name, next to the binary.
  if [ -f "${OUT_DIR}/chrome_crashpad_handler" ]; then
    cp -a "${OUT_DIR}/chrome_crashpad_handler" "${PKGROOT}/opt/velo/chrome_crashpad_handler"
  else
    echo "[warn] chrome_crashpad_handler is missing from the build output" >&2
  fi
  # Chromium looks for the setuid helper as "chrome-sandbox" in the directory of
  # the executable. Velo's build calls its copy "velo_sandbox" (so two browsers
  # cannot overwrite each other's helper), so install it under the name Chromium
  # actually opens. Without this, the helper is dead weight and systems that
  # disable unprivileged user namespaces cannot start the browser at all.
  if [ -f "${OUT_DIR}/velo_sandbox" ]; then
    cp -a "${OUT_DIR}/velo_sandbox" "${PKGROOT}/opt/velo/chrome-sandbox"
  else
    echo "[warn] velo_sandbox is missing from the build output" >&2
  fi
  find "${OUT_DIR}" -maxdepth 1 -type f \( -name '*.pak' -o -name '*.bin' -o -name '*.dat' \) \
    -exec cp -a -t "${PKGROOT}/opt/velo/" {} +
  find "${OUT_DIR}" -maxdepth 1 -type f -name 'lib*.so*' -exec cp -a -t "${PKGROOT}/opt/velo/" {} +
  # The SwiftShader ICD belongs beside libvk_swiftshader.so and matches neither glob.
  if [ -f "${OUT_DIR}/vk_swiftshader_icd.json" ]; then
    cp -a "${OUT_DIR}/vk_swiftshader_icd.json" "${PKGROOT}/opt/velo/"
  fi

  # Data directories the browser loads lazily from its own directory.
  for runtime_dir in locales angledata hyphen-data IwaKeyDistribution MEIPreload resources; do
    if [ -d "${OUT_DIR}/${runtime_dir}" ]; then
      echo "[info] Copying ${runtime_dir}/..."
      cp -a "${OUT_DIR}/${runtime_dir}" "${PKGROOT}/opt/velo/"
    fi
  done
fi

# Default filter lists, so ad blocking works before the first list download.
if [ -d "${ROOT_DIR}/resources/filter-lists" ]; then
  mkdir -p "${PKGROOT}/opt/velo/velo-filter-lists"
  cp -f "${ROOT_DIR}"/resources/filter-lists/*.txt "${PKGROOT}/opt/velo/velo-filter-lists/"
elif [ "${FAKE}" = 0 ]; then
  echo "[warn] resources/filter-lists is missing; a new profile will download" >&2
  echo "       the lists on first run instead of blocking immediately" >&2
fi

# A shared install tree: dpkg keeps the mode bits and rpm needs the setuid bit
# recorded in the file table, so both are set here once.
find "${PKGROOT}" -type d -exec chmod 755 {} +
find "${PKGROOT}" -type f -exec chmod 644 {} +
chmod 755 "${PKGROOT}/opt/velo/velo" "${PKGROOT}/opt/velo/chrome_crashpad_handler" 2>/dev/null || true
if [ "${STRIP}" = 1 ] && command -v strip >/dev/null 2>&1; then
  echo "[info] Stripping debug symbols..."
  for binary in velo chrome-sandbox chrome_crashpad_handler; do
    if [ -f "${PKGROOT}/opt/velo/${binary}" ]; then
      strip --strip-unneeded "${PKGROOT}/opt/velo/${binary}" 2>/dev/null || true
    fi
  done
fi
# 4755, not 6755: strip rewrites the file, and a sandbox helper that is not
# setuid root makes the browser refuse to start unprivileged.
if [ -f "${PKGROOT}/opt/velo/chrome-sandbox" ]; then
  chmod 4755 "${PKGROOT}/opt/velo/chrome-sandbox"
fi

# ------------------------------------------------------------------ wrapper
cat > "${PKGROOT}/usr/bin/velo" <<'EOF'
#!/bin/sh
# Velo is installed under /opt/velo; this is what the desktop entry and the
# user's PATH point at.
if [ "$(id -u)" = 0 ]; then
  # Running as real root, which happens in containers and chroots. The setuid
  # sandbox helper cannot drop privileges when it is already root and the
  # browser refuses to start, so ask for the namespaces sandbox instead.
  set -- --no-sandbox "$@"
fi
exec /opt/velo/velo "$@"
EOF
chmod 755 "${PKGROOT}/usr/bin/velo"

# ------------------------------------------------------ desktop, icons, meta
# Absolute Exec paths: launcher-independent, and desktop-file-validate never has
# a reason to complain about them. branding/velo.desktop keeps the bare
# "velo %U" form used by the AppImage and scripts/install.sh.
cat > "${PKGROOT}/usr/share/applications/velo.desktop" <<'EOF'
[Desktop Entry]
Version=1.0
Type=Application
Name=Velo
GenericName=Web Browser
Comment=Minimal browser with Brave Shields
Exec=/usr/bin/velo %U
TryExec=/usr/bin/velo
Terminal=false
Icon=velo
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml_xml;x-scheme-handler/http;x-scheme-handler/https;
StartupNotify=true
StartupWMClass=velo
Actions=new-window;new-private-window;

[Desktop Action new-window]
Name=New Window
Exec=/usr/bin/velo --new-window

[Desktop Action new-private-window]
Name=New Private Window
Exec=/usr/bin/velo --incognito
EOF
chmod 644 "${PKGROOT}/usr/share/applications/velo.desktop"

declare -A ICON_SIZES=([16]=16x16 [24]=24x24 [32]=32x32 [48]=48x48 [64]=64x64 [128]=128x128 [256]=256x256)
for size in "${!ICON_SIZES[@]}"; do
  icon="${ROOT_DIR}/branding/icons/product_logo_${size}.png"
  [ -f "${icon}" ] || continue
  target="${PKGROOT}/usr/share/icons/hicolor/${ICON_SIZES[$size]}/apps"
  mkdir -p "${target}"
  cp -f "${icon}" "${target}/velo.png"
  chmod 644 "${target}/velo.png"
done
find "${PKGROOT}/usr/share/icons" -type d -exec chmod 755 {} + 2>/dev/null || true

# AppStream metainfo, so GNOME Software and the KDE discoverer can show Velo.
# The version is filled in here rather than hard-coded in a file that would go
# stale between releases.
cat > "${PKGROOT}/usr/share/metainfo/velo.appdata.xml" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>velo.desktop</id>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>MPL-2.0</project_license>
  <name>Velo</name>
  <summary>Ultralight web browser with Brave Shields</summary>
  <description>
    <p>Velo blocks ads, trackers and fingerprinting with Brave Shields and
    ships its filter lists, so a new profile starts blocking immediately. No
    crypto, no AI features, no telemetry, no ads: the browser profile stays in
    ~/.config/Velo, where you can restyle anything with userContent.css.</p>
  </description>
  <categories>
    <category>Network</category>
    <category>WebBrowser</category>
  </categories>
  <keywords>
    <keyword>browser</keyword>
    <keyword>web</keyword>
    <keyword>adblock</keyword>
    <keyword>privacy</keyword>
  </keywords>
  <url type="homepage">https://github.com/h73212653-code/Velo</url>
  <url type="bugtracker">https://github.com/h73212653-code/Velo/issues</url>
  <url type="help">https://github.com/h73212653-code/Velo/blob/main/README.md</url>
  <launchable type="desktop-id">velo.desktop</launchable>
  <releases>
    <release version="${VERSION}" date="$(date -u -d "@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y-%m-%d)">
      <description>
        <p>First packaged release: AppImage, .deb and .rpm, with ad blocking
        verified by a headless smoke test.</p>
      </description>
    </release>
  </releases>
  <content_rating type="oars-1.1"/>
</component>
EOF
chmod 644 "${PKGROOT}/usr/share/metainfo/velo.appdata.xml"

# Licences, in the two places the two distributions look. RPM wants the licence
# files under /usr/share/licenses/velo. Debian policy 12.5 wants the licence inside
# the package at /usr/share/doc/velo/copyright, and the control archive's copyright
# member is not it: dpkg keeps that in its own metadata and never writes it to the
# filesystem, so the file has to be part of the payload (mk-package.py still writes
# the control member too, because apt and dnf read their metadata from there). RPM
# carries the doc file as well, which costs a text file and keeps the two containers
# carrying the same set of files.
mkdir -p "${PKGROOT}/usr/share/doc/velo"
cp -f "${ROOT_DIR}/LICENSE" "${PKGROOT}/usr/share/licenses/velo/LICENSE"
if [ -f "${ROOT_DIR}/NOTICE" ]; then
  cp -f "${ROOT_DIR}/NOTICE" "${PKGROOT}/usr/share/licenses/velo/NOTICE"
fi
chmod 644 "${PKGROOT}"/usr/share/licenses/velo/*
{
  printf 'Velo %s is distributed under the Mozilla Public License 2.0.\n' "${VERSION}"
  printf 'Its sources are Chromium and brave-core; see https://github.com/h73212653-code/Velo.\n\n'
  cat "${ROOT_DIR}/LICENSE"
  if [ -f "${ROOT_DIR}/NOTICE" ]; then printf '\n'; cat "${ROOT_DIR}/NOTICE"; fi
} > "${PKGROOT}/usr/share/doc/velo/copyright"
chmod 644 "${PKGROOT}/usr/share/doc/velo/copyright"
# rpm and dpkg both create parent directories that belong to other packages, so
# only the directories Velo owns are staged: the rest is created on install.
chmod 755 "${PKGROOT}/usr/share/licenses/velo" "${PKGROOT}/usr/share/doc/velo"

# ------------------------------------------------------------------- packages
# Reproducibility. Every timestamp in a package - the tar and cpio mtimes, rpm's
# build time, the gzip and xz headers - comes from SOURCE_DATE_EPOCH when it is set.
# When it is not, use the pinned brave-core commit's own committer date: that is the
# snapshot of the sources the binary was built from, which is what the
# reproducible-builds spec says to use, and it means rebuilding the same tree gives
# the same bytes without anybody remembering to set a variable.
if [ -z "${SOURCE_DATE_EPOCH:-}" ]; then
  BRAVE_REF="$(grep -oE '\b[0-9a-f]{40}\b' "${ROOT_DIR}/config/brave-core.ref" 2>/dev/null | head -1)"
  if [ -n "${BRAVE_REF}" ] && [ -d "${ROOT_DIR}/src/brave/.git" ]; then
    SOURCE_DATE_EPOCH="$(git -C "${ROOT_DIR}/src/brave" show -s --format=%ct "${BRAVE_REF}" 2>/dev/null || true)"
    if [ -n "${SOURCE_DATE_EPOCH}" ]; then
      export SOURCE_DATE_EPOCH
      echo "[info] SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH} ($(date -u -d "@${SOURCE_DATE_EPOCH}" '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null) UTC, the pinned brave-core commit)"
    fi
  fi
fi

if ! command -v xz >/dev/null 2>&1 && [ "${VELO_PKG_COMPRESSION:-xz}" = "xz" ]; then
  echo "[info] xz is not installed; falling back to gzip"
  export VELO_PKG_COMPRESSION=gzip
fi

if command -v desktop-file-validate >/dev/null 2>&1; then
  echo "[info] Validating the desktop entry..."
  desktop-file-validate "${PKGROOT}/usr/share/applications/velo.desktop"
fi

# Stable asset names. The version lives in the package metadata and in the
# release tag, not in the file name: /releases/latest/download/velo_amd64.deb
# has to keep working after every release.
DEB_OUT="${DIST_DIR}/velo_${DEB_ARCH}.deb"
RPM_OUT="${DIST_DIR}/velo_${ARCH}.rpm"

if [ "${WANT_DEB}" = 1 ]; then
  echo "[info] Writing ${DEB_OUT}..."
  python3 "${ROOT_DIR}/scripts/mk-package.py" --format deb --arch "${ARCH}" \
    --root "${PKGROOT}" --out "${DEB_OUT}" --version "${VERSION}" --release "${RELEASE}"
fi
if [ "${WANT_RPM}" = 1 ]; then
  echo "[info] Writing ${RPM_OUT}..."
  python3 "${ROOT_DIR}/scripts/mk-package.py" --format rpm --arch "${ARCH}" \
    --root "${PKGROOT}" --out "${RPM_OUT}" --version "${VERSION}" --release "${RELEASE}"
fi

for artifact in "${DEB_OUT}" "${RPM_OUT}"; do
  [ -f "${artifact}" ] || continue
  (cd "${DIST_DIR}" && sha256sum "$(basename "${artifact}")" > "$(basename "${artifact}").sha256")
done

if [ "${FAKE}" = 0 ]; then
  check_dependencies || echo "[warn] packages were written anyway: fix config/runtime-libs" >&2
fi

echo "[done] Packages in ${DIST_DIR} (version ${VERSION}-${RELEASE}):"
[ "${WANT_DEB}" = 1 ] && echo "       deb: sudo apt install ./$(basename "${DEB_OUT}")"
[ "${WANT_RPM}" = 1 ] && echo "       rpm: sudo dnf install ./$(basename "${RPM_OUT}")"
exit 0
