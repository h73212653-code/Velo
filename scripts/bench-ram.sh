#!/usr/bin/env bash
# Reproducible memory and idle-CPU benchmark for Velo / Brave / Chromium / Firefox.
#
# Each browser is started with a fresh profile and the same number of tabs.
# After the settle time we sum the PSS (proportional set size) of the whole
# browser process tree, which avoids double-counting shared pages between the
# browser, GPU, network and renderer processes. CPU time is sampled over a
# second interval and reported as a percentage of one core.
#
# Usage:
#   ./scripts/bench-ram.sh [options] -- Velo=/path/to/velo Brave=/path/to/brave Firefox=/path/to/firefox
#   ./scripts/bench-ram.sh --runs 3 --tabs 3 --urls "about:blank,about:blank,about:blank" -- velo=...
#
# It needs a running graphical session (Wayland or X11). For a headless machine,
# see docs/benchmarks.md for a nested KWin recipe.
set -euo pipefail

RUNS=3
TABS=3
WAIT=20
CPU_WAIT=5
URLS=""
OUT=""
TMP_ROOT="${TMPDIR:-/tmp}/velo-bench"
BROWSERS=()
CLK_TCK="$(getconf CLK_TCK 2>/dev/null || echo 100)"

usage() {
  sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
}

while [ $# -gt 0 ]; do
  case "$1" in
    --runs) RUNS="$2"; shift 2 ;;
    --tabs) TABS="$2"; shift 2 ;;
    --wait) WAIT="$2"; shift 2 ;;
    --cpu-wait) CPU_WAIT="$2"; shift 2 ;;
    --urls) URLS="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    -h|--help) usage ;;
    --) shift; BROWSERS=("$@"); break ;;
    *=*) BROWSERS+=("$1"); shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [ ${#BROWSERS[@]} -eq 0 ]; then
  BROWSERS=(
    "Velo=$HOME/Velo/src/out/Release/velo"
  )
fi

command -v setsid >/dev/null || { echo "setsid not found" >&2; exit 1; }
command -v pgrep >/dev/null || { echo "pgrep not found" >&2; exit 1; }

URL_LIST=()
if [ -n "$URLS" ]; then
  IFS=',' read -r -a URL_LIST <<<"$URLS"
else
  for _ in $(seq 1 "$TABS"); do URL_LIST+=("about:blank"); done
fi

mkdir -p "$TMP_ROOT"
RESULTS="$TMP_ROOT/results.tsv"
SUMMARY="$TMP_ROOT/summary.tsv"
printf 'browser\trun\tpss_mb\tprocesses\tidle_cpu_pct\n' > "$RESULTS"
: > "$SUMMARY"

# Return the browser process, its descendants, and any process still referencing
# the throwaway profile. Chromium replaces the environment of its children, so
# an env tag is not reliable. The profile path is unique per run.
collect_pids() {
  local root="$1" profile="$2" pid child
  local -A children=() seen=()
  local -a queue=("$root")

  while read -r pid child; do
    [ -n "${pid:-}" ] && [ -n "${child:-}" ] && children[$child]+=" $pid"
  done < <(ps -eo pid=,ppid= 2>/dev/null)

  while [ ${#queue[@]} -gt 0 ]; do
    pid="${queue[0]}"
    queue=("${queue[@]:1}")
    [ -n "${seen[$pid]:-}" ] && continue
    seen[$pid]=1
    for child in ${children[$pid]:-}; do
      queue+=("$child")
    done
  done

  while read -r pid; do
    [ -n "$pid" ] && seen[$pid]=1
  done < <(pgrep -f -- "$profile" 2>/dev/null || true)

  printf '%s\n' "${!seen[@]}"
}

pss_kb_for_tree() {
  local root="$1" profile="$2" pid kb total=0 count=0

  while read -r pid; do
    [ -n "$pid" ] || continue
    [ -r "/proc/$pid/smaps_rollup" ] || continue
    kb="$(awk '/^Pss:/ {s+=$2} END {printf "%d", s+0}' "/proc/$pid/smaps_rollup" 2>/dev/null)" || continue
    total=$((total + kb))
    count=$((count + 1))
  done < <(collect_pids "$root" "$profile")

  printf '%s %s' "$total" "$count"
}

cpu_ticks_for_tree() {
  local root="$1" profile="$2" pid ticks total=0

  while read -r pid; do
    [ -n "$pid" ] || continue
    [ -r "/proc/$pid/stat" ] || continue
    ticks="$(awk '{print $14+$15}' "/proc/$pid/stat" 2>/dev/null)" || continue
    total=$((total + ticks))
  done < <(collect_pids "$root" "$profile")

  printf '%s' "$total"
}

median() {
  sort -n | awk '{a[NR]=$1} END {
    if (NR==0) {print 0; exit}
    if (NR%2) print a[(NR+1)/2]; else printf "%.0f", (a[NR/2]+a[NR/2+1])/2
  }'
}

is_firefox() {
  case "$(basename "$1" | tr '[:upper:]' '[:lower:]')" in
    *firefox*|*librewolf*|*waterfox*) return 0 ;;
  esac
  return 1
}

for entry in "${BROWSERS[@]}"; do
  name="${entry%%=*}"
  bin="${entry#*=}"
  if [ ! -x "$bin" ]; then
    echo "[skip] $name: $bin is not executable" >&2
    continue
  fi

  pss_samples=()
  proc_samples=()
  cpu_samples=()

  for run in $(seq 1 "$RUNS"); do
    profile="$TMP_ROOT/profile-$name-$run"
    log="$TMP_ROOT/$name-$run.log"
    rm -rf "$profile"; mkdir -p "$profile"

    args=()
    case "$bin" in
      *.AppImage) args+=("--appimage-extract-and-run") ;;
    esac
    if is_firefox "$bin"; then
      cat > "$profile/user.js" <<'EOF'
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("toolkit.telemetry.reportingpolicy.firstRun", false);
EOF
      args+=("-profile" "$profile" "-no-remote")
    else
      args+=("--user-data-dir=$profile" "--no-first-run" "--no-default-browser-check"
             "--disable-sync" "--disable-background-networking")
    fi
    args+=("${URL_LIST[@]}")

    echo "[bench] $name run $run/$RUNS (${#URL_LIST[@]} tabs, ${WAIT}s settle, ${CPU_WAIT}s CPU)" >&2
    setsid "$bin" "${args[@]}" >"$log" 2>&1 &
    launcher_pid=$!

    startup_wait=2
    [ "$WAIT" -lt "$startup_wait" ] && startup_wait="$WAIT"
    sleep "$startup_wait"
    if ! kill -0 "$launcher_pid" 2>/dev/null; then
      echo "[fail] $name exited before the settle time; last log lines:" >&2
      tail -n 25 "$log" >&2 || true
      exit 1
    fi
    sleep "$((WAIT - startup_wait))"

    read -r pss_kb proc_count <<<"$(pss_kb_for_tree "$launcher_pid" "$profile")"
    if [ "${pss_kb:-0}" -eq 0 ] || [ "${proc_count:-0}" -eq 0 ]; then
      echo "[fail] $name produced no readable PSS; is the display reachable?" >&2
      tail -n 25 "$log" >&2 || true
      exit 1
    fi

    ticks_before="$(cpu_ticks_for_tree "$launcher_pid" "$profile")"
    if [ "$CPU_WAIT" -gt 0 ]; then
      sleep "$CPU_WAIT"
    fi
    ticks_after="$(cpu_ticks_for_tree "$launcher_pid" "$profile")"
    cpu_pct="$(awk -v d="$((ticks_after - ticks_before))" -v w="$CPU_WAIT" -v hz="$CLK_TCK" \
      'BEGIN { if (w <= 0) print "0.0"; else printf "%.1f", d * 100 / (w * hz) }')"

    pss_mb=$((pss_kb / 1024))
    pss_samples+=("$pss_mb")
    proc_samples+=("$proc_count")
    cpu_samples+=("$cpu_pct")
    printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$run" "$pss_mb" "$proc_count" "$cpu_pct" >> "$RESULTS"

    kill -TERM -- "-$launcher_pid" 2>/dev/null || true
    sleep 2
    kill -KILL -- "-$launcher_pid" 2>/dev/null || true
    wait "$launcher_pid" 2>/dev/null || true
    pgrep -f -- "$profile" >/dev/null 2>&1 && pkill -9 -f -- "$profile" 2>/dev/null || true
    rm -rf "$profile" 2>/dev/null || true
  done

  med_pss="$(printf '%s\n' "${pss_samples[@]}" | median)"
  med_proc="$(printf '%s\n' "${proc_samples[@]}" | median)"
  med_cpu="$(printf '%s\n' "${cpu_samples[@]}" | sort -n | awk '{a[NR]=$1} END {
    if (NR==0) {print "0.0"; exit}
    if (NR%2) printf "%.1f", a[(NR+1)/2]; else printf "%.1f", (a[NR/2]+a[NR/2+1])/2
  }')"
  printf '%s\t%s\t%s\t%s\n' "$name" "$med_pss" "$med_proc" "$med_cpu" >> "$SUMMARY"
done

echo
echo "Median after ${WAIT}s settle, ${#URL_LIST[@]} tab(s), ${RUNS} run(s):"
echo
printf '| Browser | PSS (MB) | Processes | Idle CPU (%%) |\n'
printf '| :--- | ---: | ---: | ---: |\n'
while IFS=$'\t' read -r name pss procs cpu; do
  printf '| %s | %s | %s | %s |\n' "$name" "$pss" "$procs" "$cpu"
done < <(sort -t$'\t' -k2,2n "$TMP_ROOT/summary.tsv")
echo

if [ -n "$OUT" ]; then
  cp "$RESULTS" "$OUT"
  echo "raw samples: $OUT"
else
  echo "raw samples: $RESULTS"
fi

rm -f "$SUMMARY"
