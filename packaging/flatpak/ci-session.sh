#!/bin/sh
# GitHub's runners have no desktop session, but the Chromium BaseApp cannot run
# without one: cobalt reads the version and "supports" properties of
# org.freedesktop.portal.Flatpak from the session bus before it execs the
# browser - that is how it proves the portal can spawn child sandboxes with
# exposed PIDs - and flatpak only gives the sandbox a session bus when the host
# has one to proxy from. A runner has neither bus nor portal.
#
# The Flatpak portal is not xdg-desktop-portal's: flatpak itself ships
# /usr/share/dbus-1/services/org.freedesktop.portal.Flatpak.service, which
# dbus-daemon activates on demand by running /usr/libexec/flatpak-portal.
# "On demand" is the trap: nothing in the gate itself would request the name,
# and a private bus with no requester just sits there. So this script starts
# flatpak-portal by hand and then asks it the very two questions cobalt asks,
# which also proves expose-pids works instead of hoping until the browser dies.
#
# xdg-desktop-portal is started too: cobalt does not need it, but Chromium reads
# the settings portal for the GTK theme and prints warnings without it. The
# binary is not on PATH on Ubuntu (only the D-Bus service file knows it), so
# everything is found by path.
#
# Usage: xvfb-run -a dbus-run-session -- packaging/flatpak/ci-session.sh CMD ...
set -eu

if [ "$#" -eq 0 ]; then
  echo "usage: $0 command [args...]" >&2
  exit 2
fi

find_binary() {
  for candidate in "$(command -v "$1" 2>/dev/null || true)" \
    "/usr/libexec/$1" "/usr/lib/$1"; do
    if [ -n "${candidate}" ] && [ -x "${candidate}" ]; then
      printf '%s\n' "${candidate}"
      return 0
    fi
  done
  return 1
}

# flatpak refuses to work with a world-readable runtime directory, and the
# portal and the session helper both want one.
if [ -z "${XDG_RUNTIME_DIR:-}" ] || [ ! -w "${XDG_RUNTIME_DIR:-/nonexistent}" ]; then
  XDG_RUNTIME_DIR="$(mktemp -d /tmp/velo-ci-runtime-XXXXXX)"
  chmod 700 "${XDG_RUNTIME_DIR}"
  export XDG_RUNTIME_DIR
fi
LOGS="${XDG_RUNTIME_DIR}/logs"
mkdir -p "${LOGS}"

cleanup() {
  # flatpak-session-helper is D-Bus activated (it is what flatpak-spawn/
  # zypak's host strategy ends up talking to) and does not exit when its
  # client leaves. Left running, it keeps the step's stdout open and the
  # CI job hangs after the script itself has finished. It is only used by
  # the sandbox we ran here, so reaping it on a throwaway session is safe.
  pkill -f '/flatpak-session-helper$' 2>/dev/null || true
  for pid in ${CHILDREN:-}; do
    kill "${pid}" 2>/dev/null || true
  done
}
trap cleanup EXIT

CHILDREN=""
start() {
  name=$1
  if bin="$(find_binary "${name}")"; then
    "${bin}" >"${LOGS}/${name}.log" 2>&1 &
    CHILDREN="${CHILDREN} $!"
    echo "[info] started ${name}: ${bin}"
  else
    echo "[info] ${name} not installed, skipping"
  fi
}

start xdg-desktop-portal
start flatpak-portal

# The gate is a method call, not a name watcher: it makes dbus activate the
# service if nothing has yet, and it reads exactly the properties cobalt reads.
# Version >= 4 with bit 0 of "supports" set is what cobalt requires for
# expose-pids; the values and the lowercase property names come from
# cobalt-host.c. dbus-send, not busctl: busctl fails to even compose the call
# on a plain dbus-daemon (which is what dbus-run-session starts), while
# dbus-send works on both broker and daemon buses and ships with dbus itself.
portal_version=""
portal_supports=""
portal_get() {
  dbus-send --session --print-reply \
    --dest=org.freedesktop.portal.Flatpak \
    /org/freedesktop/portal/Flatpak \
    org.freedesktop.DBus.Properties.Get \
    string:org.freedesktop.portal.Flatpak "string:${1}" 2>/dev/null |
    awk '/variant/{print $NF; exit}'
}
for _ in $(seq 1 60); do
  portal_version="$(portal_get version)"
  if [ -n "${portal_version}" ]; then
    portal_supports="$(portal_get supports)"
    break
  fi
  sleep 1
done

if [ -z "${portal_version}" ]; then
  echo "[fail] org.freedesktop.portal.Flatpak never answered on the session bus" >&2
  busctl --user list >&2 || true
  for log in "${LOGS}"/*.log; do
    echo "--- ${log##*/} ---" >&2
    tail -n 20 "${log}" >&2 || true
  done
  exit 1
fi

echo "[info] Flatpak portal: version=${portal_version} supports=${portal_supports:-0}"
if [ "${portal_version}" -lt 4 ]; then
  echo "[fail] portal version ${portal_version} < 4: too old for expose-pids (flatpak >= 1.11)" >&2
  exit 1
fi
if [ $(( ${portal_supports:-0} & 1 )) -ne 1 ]; then
  echo "[fail] portal reports no expose-pids support (supports=${portal_supports:-0}); cobalt.ini requires it" >&2
  exit 1
fi

rc=0
"$@" || rc=$?
exit "${rc}"
