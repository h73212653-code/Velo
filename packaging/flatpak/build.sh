#!/usr/bin/env bash
# Build the Flatpak, publish it to a local remote and test what a user would get.
#
# Nothing here touches Flathub: the repository is a directory under dist/, the
# install is --user, and the ad-block probe runs against the installed sandbox.
#
# Usage:
#   packaging/flatpak/build.sh            # build, install, probe
#   packaging/flatpak/build.sh --no-test  # build and export only
#
# It needs flatpak, and either flatpak-builder or org.flatpak.Builder.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
HERE="${ROOT_DIR}/packaging/flatpak"
APP_ID="io.github.h73212653_code.Velo"
VERSION="$(tr -d '[:space:]' < "${ROOT_DIR}/config/velo.version")"
WORK="${ROOT_DIR}/dist/flatpak"
BUILD="${WORK}/build"
REPO="${WORK}/repo"
REMOTE="velo-local"
TEST=1

case "${1:-}" in
  --no-test) TEST=0 ;;
  "") ;;
  *) echo "[error] unknown argument: $1" >&2; exit 2 ;;
esac

command -v flatpak >/dev/null || { echo "[error] flatpak not found" >&2; exit 1; }

if command -v flatpak-builder >/dev/null 2>&1; then
  BUILDER=(flatpak-builder)
elif flatpak info org.flatpak.Builder >/dev/null 2>&1; then
  # The Builder image carries flatpak-builder itself; --user makes it look at the
  # runtimes installed for the current user instead of the system ones.
  BUILDER=(flatpak run org.flatpak.Builder)
else
  echo "[error] need flatpak-builder, or: flatpak install flathub org.flatpak.Builder" >&2
  exit 1
fi

mkdir -p "${WORK}"

echo "[info] building ${APP_ID} ${VERSION} into ${REPO}"
# --state-dir keeps the builder's cache under dist/ instead of dropping a
# .flatpak-builder directory in the working tree. -y answers the dependency
# prompts a first run on a new machine would ask.
"${BUILDER[@]}" --user -y --force-clean --repo="${REPO}" --state-dir="${WORK}/state" \
  --jobs "$(nproc)" "${BUILD}" "${HERE}/${APP_ID}.yaml"

if [ "${TEST}" = 0 ]; then
  echo "[done] exported to ${REPO}; --no-test given, nothing installed"
  exit 0
fi

echo "[info] publishing ${REPO} as the local remote ${REMOTE}"
# A directory repo has no summary signature, and flatpak verifies summaries by
# default. Flathub signs its own summary; a local repo is unsigned on purpose.
flatpak remote-add --user --if-not-exists --no-gpg-verify "${REMOTE}" "file://${REPO}"
flatpak remote-modify --user --no-gpg-verify "${REMOTE}"
flatpak uninstall --user --noninteractive "${APP_ID}" 2>/dev/null || true
flatpak install --user --noninteractive "${REMOTE}" "${APP_ID}"

echo "[info] the installed app:"
flatpak info "${APP_ID}" | sed -n '1,8p'

echo "[info] version reported from inside the sandbox:"
flatpak run --command=velo "${APP_ID}" --version

# The probe runs on the host: a browser in a Flatpak shares the host network
# namespace, so it reaches the local ad server the same way the .deb copy does.
# --command is not decoration: without it flatpak hands "velo" to the browser as
# a positional argument, and Chromium opens it as a second tab.
WRAPPER="${WORK}/velo-flatpak"
cat > "${WRAPPER}" <<EOF
#!/bin/sh
exec flatpak run --command=velo ${APP_ID} "\$@"
EOF
chmod +x "${WRAPPER}"

echo "[info] ad-block probe against the installed sandbox"
VELO_BIN="${WRAPPER}" "${ROOT_DIR}/scripts/smoke-test.sh"

# The sandbox is the point of the Flatpak, so it gets checked rather than
# assumed: a Chromium child must be inside a second bubblewrap (the Flatpak
# sandbox, started by zypak), with seccomp installed and no capabilities left.
#
# The attempt loop exists because of #13: the 1.0.0 binary is compiled with
# fatal DCHECKs and one launch in about six aborts in
# thread_restrictions.cc on the power-monitor D-Bus path. A packaging check
# must not fail on that upstream race, but it must not pass silently either.
sandbox_check_once() {
  rm -rf "${SB_PROFILE}"; mkdir -p "${SB_PROFILE}"
  "$WRAPPER" --headless=new --user-data-dir="${SB_PROFILE}" --no-first-run \
    --disable-extensions about:blank >"${SB_LOG}" 2>&1 &
  local sb_pid=$!

  local zygote=""
  for _ in $(seq 1 80); do
    zygote="$(ps -eo pid,args | grep -F "${SB_PROFILE}" | grep -F "type=zygote" \
      | grep -v grep | awk '{print $1}' | head -1)"
    [ -n "${zygote}" ] && break
    sleep 0.25
  done

  local fail=""
  if [ -z "${zygote}" ]; then
    fail="no browser process appeared"
  elif ! pgrep -f "zypak-helper child" >/dev/null; then
    fail="no zypak child sandbox is running: the browser is not using the Flatpak sandbox"
  else
    local seccomp capeff
    seccomp="$(awk '/^Seccomp:/{print $2}' "/proc/${zygote}/status")"
    capeff="$(awk '/^CapEff:/{print $2}' "/proc/${zygote}/status")"
    echo "       child ${zygote}: Seccomp=${seccomp} CapEff=${capeff}, nested bubblewrap present"
    [ "${seccomp}" = 2 ] || fail="the browser child has no seccomp filter"
    [ "${capeff}" = "0000000000000000" ] || fail="the browser child still has capabilities: ${capeff}"
  fi

  kill "${sb_pid}" 2>/dev/null || true
  sleep 2
  ps -eo pid,args | grep -F "${SB_PROFILE}" | grep -v grep | awk '{print $1}' \
    | while read -r pid; do kill -9 "${pid}" 2>/dev/null || true; done

  if [ -n "${fail}" ]; then
    echo "[warn] ${fail}; last log lines:" >&2
    tail -n 15 "${SB_LOG}" >&2
    return 1
  fi
  return 0
}

echo "[info] checking which sandbox the browser is actually using"
SB_PROFILE="${WORK}/sandbox-profile"
SB_LOG="${WORK}/sandbox.log"
SANDBOX_OK=0
for attempt in 1 2 3 4; do
  if sandbox_check_once; then SANDBOX_OK=1; break; fi
done
rm -rf "${SB_PROFILE}"
if [ "${SANDBOX_OK}" != 1 ]; then
  echo "[fail] four launches, no properly sandboxed browser child" >&2
  exit 1
fi

echo
echo "[done] ${APP_ID} ${VERSION} installed from ${REMOTE}."
echo "       Remove with: flatpak uninstall --user ${APP_ID} && flatpak remote-delete --user ${REMOTE}"
