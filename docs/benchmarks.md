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
| Browser | PSS (MB) | Processes | Idle CPU (%) |
| :--- | ---: | ---: | ---: |
| Velo | 412 | 12 | 0.4 |
| Brave | 468 | 16 | 0.3 |
| Firefox | 390 | 9 | 0.6 |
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
2. Starts the browser with `setsid` and a unique profile path.
3. Waits `--wait` seconds for the page load and background work to settle.
4. Sums `/proc/<pid>/smaps_rollup` → `Pss` for the browser tree and any process
   still pointing at that profile.
5. Samples `utime + stime` over `--cpu-wait` seconds and reports idle CPU.
6. Kills the whole process group and deletes the profile.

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
| Idle CPU | Sample `utime + stime` over a fixed interval after the settle time; run it on a quiet host and publish the load average with the number. |
| Startup | Wall-clock time from launch to a fixed page being ready; same page, same profile state. |
| Installed size | `du -sh` on the install tree or the package's installed size. |
| Download size | `ls -l` on the exact asset a user downloads, not the uncompressed tree. |

The script automates PSS, the process count and idle CPU. Startup and download
size are still recorded by hand in the results table. Issue
[#6](https://github.com/h73212653-code/Velo/issues/6) tracks the published set.
Measure first, optimize second.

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

## Results: baseline, 2026-12-14

The first published measurement uses blank tabs: it measures the browser's idle
footprint, not page-load speed. Raw samples are in
[1 tab](benchmarks/2026-12-14-baseline-1tab.tsv) and
[3 tabs](benchmarks/2026-12-14-baseline-3tabs.tsv).

### Environment

| | |
| :--- | :--- |
| CPU | Intel Core i7-10510U, 4 cores / 8 threads |
| RAM | 15 GiB |
| GPU | Intel UHD Graphics (CometLake-U) |
| OS | Arch Linux, kernel 7.3.8 |
| Session | nested KWin 6.8.4, Wayland, 1280×800 |
| Velo | 160.1.103.0, `velo` from the published 1.0.0 AppImage and `.deb` (payload `sha256:e513913a…`, BuildID `5ed08f45…`) |
| Brave | 1.103.27 Nightly, binary reports 160.1.103.27 (`brave-browser-nightly_1.103.27_amd64` zip) |
| Settings | fresh profile, no extensions, each browser's own default blocker active (Brave Shields Standard, Velo's bundled lists), `--disable-sync --disable-background-networking` |
| Runs | 5 per browser and workload, 20 s settle, 5 s CPU sample, median |
| Host load | 6.3–7.3 on 8 threads during the runs |

Both binaries are Chromium `160.1.103.x`. Velo is the exact file users download:
the stripped `velo` inside the published AppImage and `.deb` is the same build
(BuildID `5ed08f45…`) as the `out/Release` binary that was measured, and the
AppImage and `.deb` digests match the release assets. Brave's `v1.103.27` build
is the closest same-engine reference available. It reports Chromium
`160.1.103.27` while Velo reports `160.1.103.0`: same `160.1.103` branch, not a
byte-identical build. Treat that patch difference as a limitation, not as a
controlled version experiment.

### Median results

| Tabs | Browser | PSS (MB) | Processes |
| ---: | :--- | ---: | ---: |
| 1 | Velo | 327 | 9 |
| 1 | Brave | 401 | 9 |
| 3 | Velo | 366 | 11 |
| 3 | Brave | 406 | 11 |

### What this says

- With one blank tab, Velo's median PSS is 327 MB against Brave's 401 MB: 74 MB
  lower, about 18%.
- With three blank tabs, Velo is at 366 MB against 406 MB: 40 MB lower, about
  10%.
- The process count is the same in both workloads.
- Idle CPU was sampled and kept in the raw TSVs, but **no CPU result is
  published**: the host was busy (load average 6.3–7.3 on 8 threads, plus a
  software-rendered nested compositor), which is not a fair CPU environment.
  Issue [#6](https://github.com/h73212653-code/Velo/issues/6) tracks a quiet-host
  CPU measurement.
- This is an idle baseline. It does not measure startup, page-load speed, video,
  a many-tab workload or a full desktop session. None of those numbers are
  claimed.

## Publishing results

If you publish a table, include:

- CPU, RAM, distro, kernel, session (Wayland/X11), compositor.
- Browser versions (`velo --version`, `brave --version`, `firefox --version`).
- Number of tabs, URLs, extensions and `--wait`.
- Median of at least 3 runs, plus the raw samples if possible.

Please don't present a single cherry-picked run as a general claim. Velo removes
services, and the point of this page is to find out what that is worth on a given
workload — not to assume a number before measuring it.
