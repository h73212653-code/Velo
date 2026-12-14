# Building Velo

This repository is the **build overlay**, not a copy of Chromium: GN flags,
branding, patches and packaging. The engine is compiled from upstream
`brave-core` sources.

## Requirements

- Linux x86_64.
- `git`, `python3`, `pnpm`, and **Node 26** (brave-core declares
  `devEngines.runtime >=26.13.1 <27` and pnpm enforces it).
- `libcurl-gnutls` on Arch.
- **80+ GB** of free disk for the checkout and build, plus **24+ GB** of RAM and
  swap for linking.
- A graphical session only for `scripts/bench-ram.sh`; the build and the smoke
  test are headless.

## From a clean checkout

```bash
git clone https://github.com/h73212653-code/Velo.git
cd Velo
./scripts/init.sh            # brave-core + Chromium (long, ~100 GB)
./scripts/build-local.sh     # applies the patches, builds Release
./scripts/package-appimage.sh
./scripts/package-linux.sh   # .deb and .rpm from the same tree
./scripts/smoke-test.sh      # headless proof that Shields blocks ads
```

[`config/brave-core.ref`](../config/brave-core.ref) pins the exact commit used for
the current release. Try another base with:

```bash
BRAVE_CORE_REF=<tag-or-commit> ./scripts/init.sh
```

## The patches have to keep fitting

Velo has no branch of `brave-core`. Every change is an exact upstream snippet plus
its replacement, applied by [`scripts/apply-velo.py`](../scripts/apply-velo.py).
A snippet that stopped matching upstream would fail *quietly* and produce an
unpatched browser, so [`scripts/check-patches.py`](../scripts/check-patches.py) is
the gate:

```bash
./scripts/check-patches.py            # every snippet vs. the pinned sources
./scripts/check-patches.py --replay   # rebuild the tree in a sandbox and diff it
```

`--replay` reproduces the whole patched tree from a pristine checkout plus the
upstream patch series and compares it byte for byte with the working tree, so
"clean" cannot mean "matches a file nobody rebuilt". CI runs the check on every
change.

## GN configuration

The build arguments live in [`config/velo.gn`](../config/velo.gn) and
[`scripts/build-local.sh`](../scripts/build-local.sh). They disable the Brave
services, set the product name, and use a lean release configuration
(`is_component_build = false`, `symbol_level = 0`, `enable_reporting = false`).
The result is not an official Chromium build; that is deliberate.

### Assertions are on, and that is a known problem

`is_official_build = false` has a side effect nobody chose on purpose: Chromium
computes `dcheck_always_on = (build_with_chromium && !is_official_build)`, so
every C++ file of the shipped binary is compiled with `-DDCHECK_ALWAYS_ON=1`
(108 occurrences in `out/Release/toolchain.ninja`). Debug assertions are fatal.
One headless launch of the 1.0.0 payload aborted in
`base/threading/thread_restrictions.cc:62` on the power-monitor D-Bus path, a
race that an official build only logs. This is tracked in
[#13](https://github.com/h73212653-code/Velo/issues/13): the fix is
`dcheck_always_on = false`, not `is_official_build = true`, because the latter
would also re-enable ThinLTO and PGO, which the low-RAM build host cannot do.
Until a rebuild, every 1.0.0 asset is a release build with assertions enabled.

The Linux binary is named `velo`. The sandbox helper is built as `velo_sandbox`
and installed as `chrome-sandbox`, because Chromium looks for the latter name.
See [sandbox.md](sandbox.md).

## Packaging

`scripts/package-linux.sh` stages one install tree and writes both containers with
[`scripts/mk-package.py`](../scripts/mk-package.py), using only the Python
standard library. Asset names are stable:

- `dist/velo_amd64.deb`
- `dist/velo_x86_64.rpm`

The version lives in the package metadata and in the release tag, so
`/releases/latest/download/velo_amd64.deb` keeps working across releases.

`--fake` stages a stub runtime with the same layout and writes both packages in
about a second. It is for packaging CI, not for users: a fake package installs
and removes, but it is not a browser. The full build runs the real packaging.

Packaging is reproducible: the same staged tree and the same
`SOURCE_DATE_EPOCH` produce byte-identical files. Full Chromium binary
reproducibility is **not** claimed. See
[release-gates.md](release-gates.md#what-reproducible-means-here).

## Tests that do not need a display

```bash
./scripts/smoke-test.sh /path/to/velo          # ad blocking
python3 scripts/compare-payloads.py            # .deb == .rpm, file by file
python3 scripts/rpm-dump.py --strict dist/velo_x86_64.rpm
```

`compare-payloads.py` reads the `.deb` with `tarfile` and the `.rpm` with Velo's
own reader, then compares every file and symlink. Directories are the only
allowed difference: dpkg lists every parent, rpm creates them at install time.

## CI and runners

Two environments, deliberately separate:

- **GitHub-hosted runners** run pull requests, script tests, patch checks, fake
  packages, and the release verification. They are cheap and replaceable.
- **A runner with 80+ GB free** builds the browser. Set the repository variable
  `VELO_RUNNER` to its label; otherwise the workflow uses `ubuntu-24.04`, checks
  the free space, and stops in ten seconds with an explanation instead of
  downloading 80 GB and dying on `ENOSPC`.

The build workflow runs on `workflow_dispatch` and protected tags only. Do not
run pull-request code from forks on a self-hosted runner: it is arbitrary code
with access to the machine and its network.

## Release procedure

The step-by-step procedure, the gates and the commands are in
[maintenance.md](maintenance.md) and [release-gates.md](release-gates.md).

## Troubleshooting

- **`No space left on device` during `gclient sync`**: the checkout is larger
  than the disk. Free 80+ GB or use a bigger runner; do not retry the same
  command.
- **`ERR_PNPM_BAD_RUNTIME_VERSION`**: Node is not 26. Install Node 26 and rerun
  `./scripts/init.sh`.
- **AppImage will not start**: FUSE 2 is missing or user namespaces are blocked.
  Try `--appimage-extract-and-run`; see [sandbox.md](sandbox.md).
- **A patch reports `drift`**: upstream changed the snippet. Update the patch
  against the new source; do not delete the check.
