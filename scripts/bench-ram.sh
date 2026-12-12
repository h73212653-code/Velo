#!/usr/bin/env bash
# Reproducible memory benchmark for Velo / Brave / Chromium / Firefox.
#
# Each browser is started with a fresh profile and the same number of tabs.
# After the settle time we sum the PSS (proportional set size) of the whole
# browser process tree, which avoids double-counting shared pages between the
# browser, GPU, network and renderer processes.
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
URLS=""
OUT=""
TMP_ROOT="${TMPDIR:-/tmp}/velo-bench"
BROWSERS=()

usage() {
  sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
}

while [ $# -gt 0 ]; do
  case "$1" in
    --runs) RUNS="$2"; shift 2 ;;
    --tabs) TABS="$2"; shift 2 ;;
    --wait) WAIT="$2"; shift 2 ;;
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

URL_LIST=()
if [ -n "$URLS" ]; then
  IFS=',' read -r -a URL_LIST <<<"$URLS"
else
  for _ in $(seq 1 "$TABS"); do URL_LIST+=("about:blank"); done
fi

mkdir -p "$TMP_ROOT"
RESULTS="$TMP_ROOT/results.tsv"
SUMMARY="$TMP_ROOT/summary.tsv"
: > "$RESULTS"
: > "$SUMMARY"


# Sum PSS for the browser process tree plus any process whose command line
# mentions the throwaway profile. Chromium replaces the environment of its
# child processes, so an env tag is not reliable; the process tree is.
pss_kb_for_tree() {
  local root="$1" profile="$2" pid child cmdline
  local -A children=()
  local -a queue=("$root")
  local seen=" " total=0 count=0 kb

  while read -r pid child; do
    [ -n "$pid" ] && [ -n "$child" ] && children[$child]+=" $pid"
  done < <(ps -eo pid=,ppid= 2>/dev/null)

  while [ ${#queue[@]} -gt 0 ]; do
    pid="${queue[0]}"
    queue=("${queue[@]:1}")
    case " $seen " in *" $pid "*) continue ;; esac
    seen+="$pid "
    for child in ${children[$pid]:-}; do
      queue+=("$child")
    done
  done

  for pid in /proc/[0-9]*; do
    pid="${pid#/proc/}"
    cmdline="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null)" || continue
    case "$cmdline" in
      *"$profile"*) case " $seen " in *" $pid "*) ;; *) seen+="$pid " ;; esac ;;
    esac
  done

  for pid in $seen; do
    [ -r "/proc/$pid/smaps_rollup" ] || continue
    kb="$(awk '/^Pss:/ {s+=$2} END {printf "%d", s+0}' "/proc/$pid/smaps_rollup" 2>/dev/null)" || continue
    total=$((total + kb))
    count=$((count + 1))
  done

  printf '%s %s' "$total" "$count"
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

  for run in $(seq 1 "$RUNS"); do
    profile="$TMP_ROOT/profile-$name-$run"
    log="$TMP_ROOT/$name-$run.log"
    rm -rf "$profile"; mkdir -p "$profile"

    args=()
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

    echo "[bench] $name run $run/$RUNS (${#URL_LIST[@]} tabs, ${WAIT}s settle)" >&2
    setsid "$bin" "${args[@]}" >"$log" 2>&1 &
    launcher_pid=$!

    sleep "$WAIT"

    read -r pss_kb proc_count <<<"$(pss_kb_for_tree "$launcher_pid" "$profile")"
    pss_mb=$((pss_kb / 1024))
    pss_samples+=("$pss_mb")
    proc_samples+=("$proc_count")
    printf '%s\t%s\t%s\t%s\n' "$name" "$run" "$pss_mb" "$proc_count" >> "$RESULTS"

    kill -TERM -- "-$launcher_pid" 2>/dev/null || true
    sleep 2
    kill -KILL -- "-$launcher_pid" 2>/dev/null || true
    pgrep -f "$profile" >/dev/null 2>&1 && pkill -9 -f "$profile" 2>/dev/null || true
    rm -rf "$profile"
  done

  med_pss="$(printf '%s\n' "${pss_samples[@]}" | median)"
  med_proc="$(printf '%s\n' "${proc_samples[@]}" | median)"
  printf '%s\t%s\t%s\n' "$name" "$med_pss" "$med_proc" >> "$SUMMARY"
done

echo
echo "Median PSS after ${WAIT}s, ${#URL_LIST[@]} tab(s), ${RUNS} run(s):"
echo
printf '| Browser | PSS (MB) | Processes |\n'
printf '| :--- | ---: | ---: |\n'
while IFS=$'\t' read -r name pss procs; do
  printf '| %s | %s | %s |\n' "$name" "$pss" "$procs"
done < <(sort -t$'\t' -k2,2n "$TMP_ROOT/summary.tsv")
echo

if [ -n "$OUT" ]; then
  cp "$RESULTS" "$OUT"
  echo "raw samples: $OUT"
else
  echo "raw samples: $RESULTS"
fi

rm -f "$SUMMARY"
