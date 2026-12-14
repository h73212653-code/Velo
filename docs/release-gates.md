# Release gates

Every claim in a release has to be a command someone else can run. A checkbox
without a command is an opinion.

These are the gates for a release. The first table is what must pass; the second
is what is **not** claimed yet.

## Gates that must pass

| Gate | Command | What it proves |
| :--- | :--- | :--- |
| Base pin | `cat config/brave-core.ref` | The release is built from the commit written down, not from "whatever was on disk". |
| Patches | `python3 scripts/check-patches.py --replay --verbose` | All 39 patches still match the pinned sources and rebuild the tree byte for byte. |
| Disk and RAM | `df -h /` · `free -g` | The machine can hold a Chromium build (80+ GB free, 24+ GB RAM plus swap). |
| Real build | `./scripts/build-local.sh` | A browser binary exists, built from that tree. `--fake` packages are not a build. |
| Shields | `./scripts/smoke-test.sh` | Three third-party ad URLs are blocked and the control URL loads, headless. |
| `.deb` opens | `dpkg-deb --info dist/velo_amd64.deb` | dpkg reads the container and its metadata. |
| `.rpm` opens | `rpm -K -v --nosignature dist/velo_x86_64.rpm` | rpm gives the file the same digest verdicts as the package Fedora built with its own rpm. |
| Installed integrity | `dpkg -V velo` · `rpm -V velo` | Every installed file matches the size, mode and digest recorded in the package. |
| Desktop entry | `desktop-file-validate /usr/share/applications/velo.desktop` | The launcher entry is valid, so the browser appears in the app menu. |
| Payload parity | `python3 scripts/compare-payloads.py dist/velo_amd64.deb dist/velo_x86_64.rpm` | The `.deb` and the `.rpm` carry the same 671 files and symlinks: paths, types, modes, owners, sizes and SHA-256. |
| Sandbox helper | `stat -c '%a %U' /opt/velo/chrome-sandbox` | The setuid helper is `4755 root` in both packages; Chromium looks for this exact name next to the binary. |
| Download | `sha256sum -c velo_amd64.deb.sha256` | The bytes served are the bytes that were built. |
| Signed checksums | `cosign verify-blob --bundle checksums.txt.bundle … checksums.txt` | The release checksums carry a Sigstore signature from the `sign-release` workflow, and every asset matches them. `verify-release` refuses to install without a valid bundle. |
| Published assets | `gh workflow run verify-release.yml -f tag=v1.0.0` | Debian 12 and Fedora 43 download the **published** files, verify the signature, install them, verify them, run the ad-block probe and remove them. |
| Packaging reproducibility | `cmp build-a/velo_amd64.deb build-b/velo_amd64.deb` | Two packaging runs of the same payload with the same `SOURCE_DATE_EPOCH` produce identical bytes. |

The `.deb`/`.rpm` installation and removal is automated in
[`packages.yml`](../.github/workflows/packages.yml) against a fake payload on
every packaging change, and in
[`verify-release.yml`](../.github/workflows/verify-release.yml) against the real
published files. The RPM digest check is calibrated against Fedora's own `hello`
package: Velo must receive every verdict Fedora's package receives, not a list
of strings someone wrote down.

## Not claimed yet

| Gate | Status |
| :--- | :--- |
| Binary reproducibility of the whole browser | Not claimed. Packaging is reproducible; two full Chromium builds have not been shown to be. |
| Signed repository metadata | No APT/DNF repository yet. AUR and Flatpak come first; see the [roadmap](roadmap.md). |
| Automatic updates | None. The package manager or the user replaces the file. |
| Windows installer | Future work, after Linux releases are routine. |

## What "reproducible" means here

Two different claims are often mixed together:

1. **Packaging is reproducible.** The same staged tree, the same
   `SOURCE_DATE_EPOCH` and the same packaging script are meant to produce
   byte-identical `.deb`/`.rpm` files. That is what the `cmp` gate checks; it has
   not been run twice on a real payload in this release, so treat it as a design
   target, not a result.
2. **The browser build is reproducible.** Two independent Chromium builds from
   the same source produce the same binary. That is a much larger claim and is
   not made. If two builds differ, the difference is investigated and reported,
   not hidden.

## Related

- [Maintenance policy](maintenance.md)
- [Benchmarks](benchmarks.md)
- [Sandbox by format](sandbox.md)
