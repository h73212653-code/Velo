# Roadmap

The order is deliberate: maintenance and release verification before
distribution, distribution before performance claims, and Windows last. Nothing
here is marked done until it is published in a release and the check that proves
it runs.

Items link to the GitHub issue that tracks them. The current release is **1.0.0**,
built locally from Brave `1.103.27` / Chromium `160.1.103.0`.

## 1. Maintenance policy

**Goal:** make the cost of one release visible and keep security fixes on a
stated clock.

- Policy, response targets (14 days for a stable security fix, 7 for an actively
  exploited one) and the per-bump metrics: [maintenance.md](maintenance.md).
- The log starts empty, because 1.0.0 is an initial release, not a bump:
  [maintenance-log.md](maintenance-log.md).
- State the update story in the README and `SECURITY.md`: written for 1.0.0
  ([#5](https://github.com/h73212653-code/Velo/issues/5)); it now points at this
  policy instead of promising an automatic channel.

**Done when:** the next base update has a filled log row, and the release notes
say whether the target was met.

## 2. Build infrastructure

**Goal:** a release always comes from a real build, on a machine that can hold it.

- Separate hosted runners (PRs, scripts, fake packages) from the build machine
  (`workflow_dispatch`, protected tags, no fork code). Documented in
  [build.md](build.md#ci-and-runners) and [maintenance.md](maintenance.md#runners-and-untrusted-code).
- The build workflow refuses to start with less than 80 GB free and names
  `VELO_RUNNER` instead of dying on `ENOSPC`.
- Fail CI when the package size or the runtime library count grows
  ([#7](https://github.com/h73212653-code/Velo/issues/7)).

**Done when:** a tag build on the documented runner produces the three formats
and the job is green without manual retries.

## 3. Release verification

**Goal:** test the files users download, not a stub.

- [`verify-release.yml`](../.github/workflows/verify-release.yml) is dispatched by
  `sign-release` after the bundle is uploaded, or by hand. It downloads the
  published assets, verifies the Sigstore signature and the checksums, installs
  the `.deb` on Debian 12 and the `.rpm` on Fedora 43, runs `dpkg -V` / `rpm -V`,
  validates the desktop entry, checks the sandbox helper, runs the ad-block probe
  against the installed binary, and removes the package.
- The workflow is green for 1.0.0: Debian 12 and Fedora 43 downloaded the
  published assets, verified the Sigstore signature over `checksums.txt`,
  installed them, ran `dpkg -V`/`rpm -V`, the desktop check, the sandbox-helper
  check and the ad-block probe, and removed them.
- The checksums are signed keyless with Sigstore by [`sign-release.yml`](../.github/workflows/sign-release.yml).
  The bundle is published as `checksums.txt.bundle` and the verification command
  is in [security.md](security.md#downloads). This closes
  [#2](https://github.com/h73212653-code/Velo/issues/2).
- Generate `CHANGELOG.md` from the release notes
  ([#8](https://github.com/h73212653-code/Velo/issues/8)).

**Done when:** a published release is signed and the dispatched
`verify-release` run is green without a local run, and the signatures verify with
a documented command.

## 4. Distribution

**Goal:** stop asking users to install files by hand.

| Order | Channel | Why |
| ---: | :--- | :--- |
| 1 | AUR `velo-browser-bin` ([#3](https://github.com/h73212653-code/Velo/issues/3)) | Uses the existing release assets; no repository to host. `velo-bin` is already an unrelated email client. |
| 2 | Flatpak ([#4](https://github.com/h73212653-code/Velo/issues/4)) | Updates managed by the runtime; needs the zypak sandbox decision. |
| 3 | APT/DNF repositories | Only after signed metadata (`InRelease`, `repomd.xml`) can be maintained on a stable URL. |
| 4 | Windows ([#11](https://github.com/h73212653-code/Velo/issues/11)) | A second pipeline, installer and code-signing certificate. After Linux is routine. |

- [packaging/aur/velo-browser-bin](../packaging/aur/velo-browser-bin/PKGBUILD)
  is prepared and builds locally with pinned checksums; it is not published.
- [packaging/flatpak](../packaging/flatpak/io.github.h73212653_code.Velo.yaml)
  builds on the Chromium BaseApp, installs from a local remote, starts with the
  Flatpak sandbox (verified, not assumed) and blocks ads inside it; it is not on
  Flathub yet. See [packaging/README.md](../packaging/README.md#flatpak).
- Trim the locale payload ([#1](https://github.com/h73212653-code/Velo/issues/1)):
  `locales/` is roughly 190 MB of the ~810 MB installed tree.
- Give the AppImage a usable explanation when unprivileged user namespaces are
  blocked ([#12](https://github.com/h73212653-code/Velo/issues/12)); it has no
  setuid fallback by design.

**Done when:** `apt upgrade`, `dnf upgrade`, `flatpak update` or `yay -Syu`
installs a new Velo without visiting the release page, and the signature chain
is documented.

## 5. Performance

**Goal:** replace adjectives with measurements.

- The first baseline is published in [benchmarks.md](benchmarks.md#results-baseline-2026-12-14):
  PSS, process count and idle CPU for 1 and 3 blank tabs, five runs each, with
  raw samples. It is an idle-footprint measurement, not a speed claim.
- Still missing: startup, page-load, installed size comparison, a real-page
  workload and a quieter host for the CPU column
  ([#6](https://github.com/h73212653-code/Velo/issues/6)).
- Compare Velo against **Brave from the same `brave-core` pin**, with equivalent
  Shields settings, and Chromium from the same upstream revision as an
  independent reference. Firefox is an additional reference, not a same-engine
  comparison. The published Brave build reports `160.1.103.27` against Velo's
  `160.1.103.0`; that patch difference is a limitation, not a controlled
  variable.
- Measure first, optimize second. Do not trade the sandbox or Shields for a
  number.

**Done when:** [benchmarks.md](benchmarks.md) contains real results for memory,
CPU and startup, hardware and versions, and the README links to them without
repeating a claim the page does not support.

## 6. Documentation and contributions

**Goal:** the README answers five questions in 60 seconds; the engineering lives
in `docs/`.

- README split into [installation](installation.md), [build](build.md),
  [maintenance](maintenance.md), [sandbox](sandbox.md),
  [privacy](privacy.md), [security](security.md),
  [benchmarks](benchmarks.md) and [release gates](release-gates.md).
- `docs/installation.md` and `docs/privacy.md` are written
  ([#10](https://github.com/h73212653-code/Velo/issues/10)).
- Pull-request template, Discussions, and an issue form that asks for version and
  compositor ([#9](https://github.com/h73212653-code/Velo/issues/9)).

**Done when:** a new contributor can open a correct PR without asking where the
rules are, and an issue without the maintainer asking for the version twice.

## 7. Windows

**Goal:** only after Linux releases are routine.

A Windows build is a second full pipeline plus code-signing certificate. An
unsigned browser that cannot update is worse than no Windows build. Tracked as
[#11](https://github.com/h73212653-code/Velo/issues/11), ordered after phases 1–3
on purpose.

## Deliberately not planned

- **A Chromium UI fork.** Every UI patch is fragile and costs maintenance on each
  base update. Velo keeps Chromium's interface and Brave's Shields.
- **A Velo updater for Linux.** Package managers and Flatpak already do this.
- **Windows before signing and updates.**
- **Reorganising the repository for its own sake.** `scripts/`, `config/` and the
  overlay layout stay where they are until a change earns its cost.
- **Performance claims without measurements.** "Low memory" is a goal, not a
  published number.

Nothing here is marked done until it is published in a release and the check that
proves it runs.
