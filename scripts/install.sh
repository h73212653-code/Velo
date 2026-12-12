#!/usr/bin/env bash
# Install (or remove) a Velo AppImage for the current user.
# Usage: install.sh [path/to/Velo-x86_64.AppImage] [--uninstall]
set -euo pipefail

BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/velo"
APP_DEST="$APP_DIR/Velo.AppImage"
ICON_DIR="$DATA_HOME/icons/hicolor/256x256/apps"
DESKTOP_FILE="$DATA_HOME/applications/velo.desktop"
LAUNCHER="$BIN_DIR/velo"

info() { printf '[velo] %s\n' "$*"; }
warn() { printf '[velo] warning: %s\n' "$*" >&2; }
die() { printf '[velo] error: %s\n' "$*" >&2; exit 1; }

uninstall() {
  rm -f "$APP_DEST" "$DESKTOP_FILE" "$ICON_DIR/velo.png"
  if [ -L "$LAUNCHER" ]; then rm -f "$LAUNCHER"; fi
  rmdir "$APP_DIR" 2>/dev/null || true
  refresh_caches || true
  info "Velo removed. Your profile in ~/.config/Velo was kept."
  exit 0
}

refresh_caches() {
  command -v update-desktop-database >/dev/null 2>&1 && \
    update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
  command -v gtk-update-icon-cache >/dev/null 2>&1 && \
    gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true
  if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  elif command -v kbuildsycoca5 >/dev/null 2>&1; then
    kbuildsycoca5 --noincremental >/dev/null 2>&1 || true
  fi
}

quote_exec() {
  case "$1" in
    *' '*|*'"'*|*'\'*) printf '"%s"' "$(printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g')" ;;
    *) printf '%s' "$1" ;;
  esac
}

INSTALL=1
APPIMAGE=""
for arg in "$@"; do
  case "$arg" in
    --uninstall) INSTALL=0 ;;
    -h|--help)
      sed -n '2,3p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) APPIMAGE="$arg" ;;
  esac
done

if [ "$INSTALL" -eq 0 ]; then
  uninstall
fi

if [ -z "$APPIMAGE" ]; then
  for candidate in "./Velo-x86_64.AppImage" "./dist/Velo-x86_64.AppImage"; do
    if [ -f "$candidate" ]; then APPIMAGE="$candidate"; break; fi
  done
  [ -n "$APPIMAGE" ] || die "no AppImage given. Run: bash install.sh /path/to/Velo-x86_64.AppImage"
fi

[ -f "$APPIMAGE" ] || die "file not found: $APPIMAGE"
APPIMAGE_DIR="$(cd "$(dirname "$APPIMAGE")" && pwd)"
APPIMAGE_NAME="$(basename "$APPIMAGE")"
APPIMAGE="$APPIMAGE_DIR/$APPIMAGE_NAME"

if [ -f "$APPIMAGE.sha256" ]; then
  info "verifying checksum..."
  ( cd "$APPIMAGE_DIR" && sha256sum -c "$APPIMAGE_NAME.sha256" >/dev/null ) \
    || die "checksum mismatch — download the AppImage again"
  info "checksum OK"
else
  warn "no .sha256 file found next to the AppImage; skipping verification"
fi

chmod +x "$APPIMAGE"
mkdir -p "$APP_DIR" "$BIN_DIR" "$ICON_DIR" "$DATA_HOME/applications"

info "installing to $APP_DEST"
cp -f "$APPIMAGE" "$APP_DEST"
chmod 755 "$APP_DEST"

# Extract the icon shipped inside the AppImage (does not need FUSE).
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
if ( cd "$TMP_DIR" && "$APP_DEST" --appimage-extract velo.png >/dev/null 2>&1 ) \
   && [ -f "$TMP_DIR/squashfs-root/velo.png" ]; then
  cp -f "$TMP_DIR/squashfs-root/velo.png" "$ICON_DIR/velo.png"
elif [ -f "$(dirname "$0")/../branding/icons/product_logo_256.png" ]; then
  cp -f "$(dirname "$0")/../branding/icons/product_logo_256.png" "$ICON_DIR/velo.png"
else
  warn "could not extract an icon; the menu entry will use a generic icon"
fi

EXEC_LINE="$(quote_exec "$APP_DEST") %U"
EXEC_NEW_WINDOW="$(quote_exec "$APP_DEST") --new-window"
EXEC_PRIVATE="$(quote_exec "$APP_DEST") --incognito"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Velo
GenericName=Web Browser
Comment=Ultralight browser with Brave Shields and low memory usage
Exec=$EXEC_LINE
TryExec=$APP_DEST
Terminal=false
X-MultipleArgs=false
Icon=velo
Categories=Network;WebBrowser;
MimeType=text/html;text/xml;application/xhtml_xml;x-scheme-handler/http;x-scheme-handler/https;
StartupNotify=true
StartupWMClass=velo
Actions=new-window;new-private-window;

[Desktop Action new-window]
Name=New Window
Exec=$EXEC_NEW_WINDOW

[Desktop Action new-private-window]
Name=New Private Window
Exec=$EXEC_PRIVATE
EOF

if [ -e "$LAUNCHER" ] && [ ! -L "$LAUNCHER" ]; then
  warn "$LAUNCHER already exists; not replacing it (launch with: $APP_DEST)"
else
  ln -sfn "$APP_DEST" "$LAUNCHER"
  info "command available: velo"
fi

refresh_caches
info "installed. Launch Velo from your app menu, or run: velo"
info "profile: ~/.config/Velo   (kept on uninstall)"
