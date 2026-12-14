#!/bin/sh
# The same payload as the .deb, moved to where Flatpak expects it: /opt/velo
# becomes /app/velo, and the desktop entry, icons, metainfo and license are
# installed under the Flatpak app ID, because that is the only name the shell
# matches an installed application against.
set -eu

test "${FLATPAK_ID:?FLATPAK_ID is set by flatpak-builder}"

# GNU ar reads the .deb container and tar reads the xz member inside it. Both
# are in the Flatpak SDK, and neither needs dpkg - the machine that builds this
# is usually an Arch box.
ar x velo.deb data.tar.xz
tar -xf data.tar.xz

# The payload lives in /app/velo, the layout the Chromium BaseApp expects (Brave
# uses /app/brave). /app/extra is where flatpak mounts extension directories, so
# content installed there is not what the running app sees.
install -d /app/velo
cp -a opt/velo/. /app/velo/

# Flatpak does not honour the setuid bit, and zypak redirects this helper into
# the Flatpak sandbox. The copy stays only so Chromium finds the name it looks
# for beside the binary instead of failing before zypak is involved.
chmod 755 /app/velo/chrome-sandbox

install -Dm 755 velo.sh /app/bin/velo
install -Dm 644 cobalt.ini /app/etc/cobalt.ini
install -Dm 644 "${FLATPAK_ID}.desktop" "/app/share/applications/${FLATPAK_ID}.desktop"
install -Dm 644 "${FLATPAK_ID}.metainfo.xml" "/app/share/metainfo/${FLATPAK_ID}.metainfo.xml"

# The deb's icons are named velo.png; the icon theme resolves the app by its ID.
for size in 16x16 24x24 32x32 48x48 64x64 128x128 256x256; do
  src="usr/share/icons/hicolor/${size}/apps/velo.png"
  [ -f "${src}" ] || continue
  install -Dm 644 "${src}" "/app/share/icons/hicolor/${size}/apps/${FLATPAK_ID}.png"
done

install -Dm 644 usr/share/licenses/velo/LICENSE "/app/share/licenses/${FLATPAK_ID}/LICENSE"
