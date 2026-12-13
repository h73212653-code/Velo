# Memory benchmarks

Velo exists to be lean, so it should be measured, not assumed. This page explains
how `scripts/bench-ram.sh` works and how to get numbers you can trust.

## The short version

```bash
./scripts/bench-ram.sh --runs 3 --tabs 3 --wait 20 -- \
  Velo=/path/to/velo \
  Brave=/path/to/brave \
  Firefox=/path/to/firefox
```

The script prints a median table:

```
| Browser | PSS (MB) | Processes |
| :--- | ---: | ---: |
| Velo | 412 | 12 |
| Brave | 468 | 16 |
| Firefox | 390 | 9 |
```

(The numbers above are an example of the output format, not a published result.)

## Why PSS and not RSS

RSS counts every shared page once per process, so a browser that shares more
memory between its renderer, GPU and network processes can look *worse* than it
is. PSS (proportional set size) divides shared pages between the processes that
map them, which is the closest single number to "how much RAM this browser
actually costs".

The script sums the PSS of the browser process and all of its descendants, plus
any process whose command line still points at the throwaway profile. That
includes the browser process, zygote, GPU, network service, utility processes and
renderers, and avoids matching unrelated browsers you have open.

## What the script does

For every browser and every run:

1. Creates a fresh profile in `$TMPDIR/velo-bench`.
2. Starts the browser with `setsid` and `VELO_BENCH_TAG=<unique>`.
3. Waits `--wait` seconds for the page load and background work to settle.
4. Sums `/proc/<pid>/smaps_rollup` → `Pss` for all processes with that tag.
5. Kills the whole process group and deletes the profile.

Then it takes the **median** of the runs. Raw samples are written to a TSV file
(`--out samples.tsv`) so you can inspect variance.

## What to compare

The comparison has to be between the same engine revision and the same
protection settings, or the result measures version drift instead of Velo.

| Reference | Why |
| :--- | :--- |
| **Velo** from the pinned `brave-core` commit | The build being measured. |
| **Brave** `1.103.27` (the same pin) | Same engine and Shields, different product surface. A newer Brave would measure a different Chromium. |
| **Chromium** from the same upstream revision | An independent reference without Shields. Do not present it as an equivalent configuration: it does not block the same requests. |
| **Firefox** (optional) | A useful second engine, not a same-engine comparison. |

Record Shields state for every run. "Velo with Shields" against "Chromium
without a blocker" is two variables, not one.

## Metrics to publish

| Metric | How |
| :--- | :--- |
| PSS | `scripts/bench-ram.sh` (median of 3–5 runs, raw samples kept). |
| Processes | The same script prints the process count. |
| Idle CPU | Sample `%CPU` after the settle time, same interval for every browser. |
| Startup | Wall-clock time from launch to a fixed page being ready; same page, same profile state. |
| Installed size | `du -sh` on the install tree or the package's installed size. |
| Download size | `ls -l` on the exact asset a user downloads, not the uncompressed tree. |

The script currently automates PSS and the process count. CPU, startup and
download size are recorded by hand in the results table until they are scripted;
issue [#6](https://github.com/h73212653-code/Velo/issues/6) tracks the published
set. Measure first, optimize second.

## Fair comparison checklist

- Same machine, same session, same power profile. Laptop on battery ≠ plugged in.
- Close other browsers and heavy apps before measuring.
- Same window size and same pages. `--urls` accepts a comma-separated list.
- Same number of runs (3–5 is sane). Report the median, not the best run.
- Disable extensions, or install the same set in every browser.
- Don't compare Velo on Wayland with Firefox on X11 and call it a day.
- Chromium versions differ between browsers; mention the versions you used.

The default URL is `about:blank` for every tab. That measures the browser's
baseline footprint (processes, services, preload) rather than network luck. For a
real-world test, pass fixed URLs:

```bash
./scripts/bench-ram.sh --tabs 5 \
  --urls "https://en.wikipedia.org/wiki/Web_browser,https://news.ycombinator.com/,https://github.com/,https://www.theguardian.com/,https://www.youtube.com/" \
  -- Velo=... Brave=...
```

Note that network location and cache state then become part of the measurement.

## Headless / CI recipe

The script needs a graphical session. On a headless machine you can create a
throwaway nested KWin (Plasma 6) session:

```bash
export XDG_RUNTIME_DIR=/tmp/velo-bench-runtime
mkdir -p "$XDG_RUNTIME_DIR" && chmod 700 "$XDG_RUNTIME_DIR"
export WAYLAND_DISPLAY=wayland-bench

kwin_wayland --virtual --width 1280 --height 800 --socket wayland-bench --xwayland &
sleep 2

./scripts/bench-ram.sh --runs 3 --tabs 3 -- Velo=...
kill %1
```

`kwin_wayland` is part of KDE Plasma. Any compositor with a virtual/headless
output works; the point is that all browsers render on the same display server.

## Publishing results

If you publish a table, include:

- CPU, RAM, distro, kernel, session (Wayland/X11), compositor.
- Browser versions (`velo --version`, `brave --version`, `firefox --version`).
- Number of tabs, URLs, extensions and `--wait`.
- Median of at least 3 runs, plus the raw samples if possible.

Please don't present a single cherry-picked run as a general claim. Velo removes
services, and the point of this page is to find out what that is worth on a given
workload — not to assume a number before measuring it.
