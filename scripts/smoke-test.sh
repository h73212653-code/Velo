#!/usr/bin/env bash
# Check that a Velo build actually blocks ads, without a display or a GitHub runner.
#
# Usage: scripts/smoke-test.sh [path to Velo-x86_64.AppImage | path to velo binary]
#        VELO_BIN=... scripts/smoke-test.sh
#        VELO_SMOKE_PROFILE=/path/to/profile scripts/smoke-test.sh   (test a profile)
#
# A tiny local server serves a probe page that fetches well-known third-party ad
# URLs and reports the outcome back to itself. First-party reporting is never
# blocked, so whatever shows up in the log is the adblock engine's own verdict.
# The page repeats the probe a few times because a profile builds its filter
# sets shortly after startup.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BROWSER="${1:-${VELO_BIN:-}}"

if [ -z "${BROWSER}" ]; then
  if [ -x "${ROOT_DIR}/dist/Velo-x86_64.AppImage" ]; then
    BROWSER="${ROOT_DIR}/dist/Velo-x86_64.AppImage"
  else
    BROWSER="${ROOT_DIR}/src/out/Release/velo"
  fi
fi
[ -e "${BROWSER}" ] || { echo "[error] no browser at ${BROWSER}" >&2; exit 1; }

WORK="$(mktemp -d "${TMPDIR:-/tmp}/velo-smoke.XXXXXX")"
cleanup() {
  # kill 0 signals the whole process group, so only pass a PID that exists.
  if [ -n "${SERVER_PID:-}" ]; then kill "${SERVER_PID}" 2>/dev/null || true; fi
  if [ -n "${BROWSER_PID:-}" ]; then
    # setsid put the browser in its own process group; killing the group takes
    # the renderer children with it instead of leaving them writing the profile.
    kill -TERM -- "-${BROWSER_PID}" 2>/dev/null || true
    wait "${BROWSER_PID}" 2>/dev/null || true
  fi
  # Renderer children can still be writing their profile when the parent exits;
  # rm -rf then races with them and fails with "Directory not empty". The probe
  # result is already printed, so cleanup must never turn a pass into a failure.
  sleep 1
  rm -rf "${WORK}" 2>/dev/null || true
}
trap cleanup EXIT

echo "[info] browser: ${BROWSER}"

python3 - "${ROOT_DIR}/scripts/adblock-probe.html" "${WORK}" <<'PY' &
import http.server, pathlib, socketserver, sys

probe_path, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
probe_html = probe_path.read_bytes()
log = (work / 'reports.log').open('ab', buffering=0)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/report'):
            log.write(('REPORT ' + self.path[1:] + '\n').encode())
            body = b'ok'
        else:
            body = probe_html
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


with open(work / 'port', 'w') as f:
    server = socketserver.TCPServer(('127.0.0.1', 0), Handler)
    f.write(str(server.server_address[1]))
    f.flush()
    server.serve_forever()
PY
SERVER_PID=$!

for _ in $(seq 1 60); do
  [ -s "${WORK}/port" ] && break
  sleep 0.25
done
[ -s "${WORK}/port" ] || { echo "[error] probe server did not start" >&2; exit 1; }
PORT="$(cat "${WORK}/port")"
echo "[info] probe server on http://127.0.0.1:${PORT}"

# Point VELO_SMOKE_PROFILE at an existing profile to check that one instead. Close
# the browser that uses it first: two instances cannot share a single profile.
PROFILE="${VELO_SMOKE_PROFILE:-${WORK}/profile}"
if [ "${PROFILE}" != "${WORK}/profile" ]; then
  mkdir -p "${PROFILE}"
  echo "[info] profile: ${PROFILE} (reusing its existing state)"
fi
BROWSER_ARGS=(
  --headless=new
  --user-data-dir="${PROFILE}"
  --no-first-run
  --no-default-browser-check
  --disable-extensions
  --disable-component-update
  --lang=en-US
  "http://127.0.0.1:${PORT}/"
)

case "${BROWSER}" in
  *.AppImage) APPIMAGETOOL_RUN=(--appimage-extract-and-run) ;;
  *) APPIMAGETOOL_RUN=() ;;
esac

# Keep the AppImage runtime's extraction directory and Chromium's own temp
# files inside WORK: the runtime otherwise leaves ~800 MB in $TMPDIR after a
# killed browser, which is enough to fill /tmp on a small machine.
setsid env TMPDIR="${WORK}" "${BROWSER}" "${APPIMAGETOOL_RUN[@]}" "${BROWSER_ARGS[@]}" \
  >"${WORK}/browser.log" 2>&1 &
BROWSER_PID=$!

TOTAL=3
ROUNDS=0
RESULT=""
for _ in $(seq 1 240); do
  if [ -f "${WORK}/reports.log" ]; then
    RESULT="$(grep -o 'blocked=[0-9]*&total=[0-9]*&control=[a-z]*' "${WORK}/reports.log" | tail -1 || true)"
    ROUNDS="$(wc -l < "${WORK}/reports.log")"
    if [ "${RESULT}" = "blocked=${TOTAL}&total=${TOTAL}&control=loaded" ]; then
      echo "[ok] all ${TOTAL} third-party ad URLs blocked after ${ROUNDS} probe round(s)"
      exit 0
    fi
    case "${RESULT}" in
      *control=blocked*)
        echo "[fail] the control request (https://www.gstatic.com/generate_204) was"
        echo "       blocked or unreachable: no network, or the blocklists are wrong."
        echo "       last report: ${RESULT}"
        exit 1
        ;;
    esac
  fi
  if ! kill -0 "${BROWSER_PID}" 2>/dev/null; then
    # The browser exited before the probes finished; nothing more to wait for.
    sleep 1
    break
  fi
  sleep 0.25
done

echo "[fail] expected ${TOTAL}/${TOTAL} blocked; last report: ${RESULT:-none}"
tail -5 "${WORK}/reports.log" 2>/dev/null || true
echo "[fail] browser log:"
tail -15 "${WORK}/browser.log" 2>/dev/null || true
exit 1
