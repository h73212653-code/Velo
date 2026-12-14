#!/bin/sh
# GitHub's runners have no desktop session, but the Chromium BaseApp cannot run
# without one: cobalt queries org.freedesktop.portal.Flatpak on the session bus
# before it execs the browser - the portal is how it proves user namespaces work
# - and flatpak only gives the sandbox a session bus when the host has one to
# proxy from. Without those, flatpak run dies with "Failed to get portal proxy";
# a bare dbus-run-session is not enough either, because activating the portal
# on an empty bus waits for a portal backend that never shows up.
#
# So: xvfb-run supplies the display, dbus-run-session the private session bus,
# this script starts xdg-desktop-portal on it and waits for the portal name
# before running the command. If the name never appears, it dumps the bus state
# instead of letting flatpak hang until the job times out.
#
# Usage: xvfb-run -a dbus-run-session -- packaging/flatpak/ci-session.sh CMD ...
set -eu

if [ "$#" -eq 0 ]; then
  echo "usage: $0 command [args...]" >&2
  exit 2
fi

# Ubuntu ships the portal as /usr/libexec/xdg-desktop-portal with no PATH entry
# (only the D-Bus service file knows where it is), so look for it instead of
# trusting command -v.
PORTAL_BIN=""
for candidate in \
  "$(command -v xdg-desktop-portal 2>/dev/null || true)" \
  /usr/libexec/xdg-desktop-portal \
  /usr/lib/xdg-desktop-portal; do
  if [ -n "${candidate}" ] && [ -x "${candidate}" ]; then
    PORTAL_BIN="${candidate}"
    break
  fi
done
if [ -z "${PORTAL_BIN}" ]; then
  echo "[error] xdg-desktop-portal binary not found" >&2
  exit 1
fi

"${PORTAL_BIN}" >/dev/null 2>&1 &
PORTAL=$!

ok=""
for _ in $(seq 1 60); do
  if busctl --user status org.freedesktop.portal.Flatpak >/dev/null 2>&1; then
    ok=1
    break
  fi
  sleep 1
done
if [ -z "${ok}" ]; then
  echo "[fail] org.freedesktop.portal.Flatpak never registered on the session bus" >&2
  busctl --user list >&2 || true
  kill "${PORTAL}" 2>/dev/null || true
  exit 1
fi
echo "[info] session bus ready: Flatpak portal registered"

rc=0
"$@" || rc=$?
kill "${PORTAL}" 2>/dev/null || true
exit "${rc}"
