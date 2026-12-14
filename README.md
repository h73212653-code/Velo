<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nothing else.**

A minimal, privacy-focused browser for Linux.

`no wallet` · `no rewards` · `no Brave Ads` · `no AI extras` · `no project telemetry`

[![release](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![packages](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
[![published assets](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/verify-release.yml?style=flat-square&label=published%20assets)](https://github.com/h73212653-code/Velo/actions/workflows/verify-release.yml)
[![checksums signed](https://img.shields.io/badge/checksums-Sigstore--signed-06B6D4?style=flat-square)](docs/security.md#downloads)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![license](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Install](#install) · [Documentation](#documentation) · [Status](#current-status) ·
[FAQ](#faq) · [Contributing](#contributing) · [Roadmap](#roadmap) · [Español](README.es.md)

</div>

<div align="center">

<img src="docs/screenshots/velo-release.png" alt="Velo 1.0 showing the release page" width="880" />

<sub>Velo 1.0 on Arch Linux (Wayland) · Chromium 160 · Brave Shields · one tab · no extensions</sub>

<br /><br />

<a href="https://github.com/h73212653-code/Velo/releases/latest"><b>Download the latest release</b></a>
· AppImage · deb · rpm · Linux x86_64

</div>

---

## What is Velo?

Velo is a Linux browser made of two things: the Chromium engine and Brave
Shields. Everything else Brave bundles around them is compiled out: wallet,
rewards, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback
Machine, Containers, P3A and the stats updater. They are not hidden behind a
setting; they are not in the binary.

It is not a new engine and not a fork with its own security model. Every release
is built from one pinned `brave-core` commit, so Chromium fixes arrive with the
base. The 39 patches are exact upstream snippets, checked against that pin.

## Why Velo?

Brave is a capable browser, but it also ships a wallet, rewards, ads, an AI
assistant, a news feed, a VPN and more. That code still ships, along with the
services behind it.

Velo keeps the engine and the ad blocker and removes the ecosystem. If you want
Rewards, Wallet, VPN, Leo or sync, use Brave. If you want the browser without the
ecosystem, Velo is for you.

## Key features

| What's in | What's out |
| :--- | :--- |
| Chromium engine | Wallet, Rewards, BAT |
| Brave Shields (`adblock-rust`) | Brave Ads |
| Extensions, Wayland and X11 | Leo AI, News, Talk |
| Separate profile and `userContent.css` | VPN, Tor, Playlist, Speedreader |
| AppImage, `.deb` and `.rpm` | Wayback Machine, Containers, P3A, stats updater |

## Install

Linux x86_64. All three formats are the same browser built from the same tree;
pick the one your system installs natively. Asset names are stable, so these
links keep working across releases.

Every release includes `checksums.txt` and a Sigstore bundle. The `.sha256`
files check integrity; the signature ties the checksums to the release workflow
in this repository. The verification command is in
[security.md](docs/security.md#downloads).

| Format | Best for | Download |
| :--- | :--- | ---: |
| [`Velo-x86_64.AppImage`](https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage) | Any distribution, no root, no install | 267 MB |
| [`velo_amd64.deb`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb) | Debian, Ubuntu, Mint, Pop!_OS | 212 MB |
| [`velo_x86_64.rpm`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm) | Fedora, RHEL, openSUSE | 212 MB |

CI installs and checks the packages on Debian 12 and Fedora 43; the AppImage is
tested on Arch Linux (Wayland).

### AppImage

No root, no installation:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

No FUSE 2? Run `./Velo-x86_64.AppImage --appimage-extract-and-run`.

The AppImage relies on unprivileged user namespaces: a mounted image cannot use
the setuid helper. If your system blocks them, use the `.deb` or `.rpm` (see
[sandbox.md](docs/sandbox.md)).

### Debian and Ubuntu (`.deb`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb.sha256
sha256sum -c velo_amd64.deb.sha256
sudo apt install ./velo_amd64.deb
```

### Fedora, RHEL and openSUSE (`.rpm`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm.sha256
sha256sum -c velo_x86_64.rpm.sha256
sudo dnf install ./velo_x86_64.rpm
```

The packages install under `/opt/velo`, add `/usr/bin/velo` and register the
desktop entry. The containers themselves are not individually signed;
`checksums.txt` is, so integrity and origin are checked together. There is no
auto-updater and no distribution repository, so a new release is installed by
hand. The full guide — verification, removal, FUSE, Ubuntu's `t64` libraries,
openSUSE — is in [docs/installation.md](docs/installation.md).

## Current status

- **1.0.0**, built from Brave `1.103.27` / Chromium `160.1.103.0`.
- Built **locally by the maintainer**. CI validates packaging and patches; a
  separate workflow installs and tests the published assets. The full Chromium
  build needs a runner with 80+ GB and is not a stock hosted-runner capability.
  See [build.md](docs/build.md#ci-and-runners).
- **Published assets verified.** `verify-release` downloads the files from this
  release, installs them on Debian 12 and Fedora 43, runs `dpkg -V`/`rpm -V`,
  checks the desktop entry and the sandbox helper, probes ad blocking, and
  removes them. See the
  [workflow](https://github.com/h73212653-code/Velo/actions/workflows/verify-release.yml).
- **No auto-update.** Only the latest release is supported; see
  [maintenance.md](docs/maintenance.md).
- **Signed checksums.** `checksums.txt` is signed keyless with Sigstore, and
  `verify-release` refuses to install without a valid bundle. See
  [security.md](docs/security.md#downloads).

### Verified numbers

| Check | 1.0.0 |
| :--- | :--- |
| Patches | **39**, all match the pin |
| Ad blocking | **3/3** third-party ad URLs blocked, control loaded |
| Runtime libraries | **31**, matched to `DT_NEEDED` |
| Payload parity | **671** files and symlinks identical in `.deb` and `.rpm` |
| Chromium base | **160** |

The download is **267 MB** for the AppImage and **212 MB** for each package,
about **810 MB** installed. These are checks, not comparative performance
results.

### Measured baseline

Five runs per browser on 2026-12-14, blank tabs, same Wayland session: Velo used
**327 MB** PSS with one tab and **366 MB** with three; Brave `1.103.27` used
**401 MB** and **406 MB**. Process counts were equal (9 and 11). This is an idle
footprint measurement, **not a speed claim**; startup and page-load numbers are
not published. Method, hardware, caveats and raw samples are in
[benchmarks.md](docs/benchmarks.md#results-baseline-2026-12-14). The commands
behind every verified row are in [release-gates.md](docs/release-gates.md).

## Limitations

- **No Widevine / DRM**, so Netflix, Spotify and similar services do not play
  protected content out of the box.
- **No cloud sync** and no Velo account.
- **No automatic updates** and no APT/DNF repository yet.
- **The AppImage has no setuid sandbox fallback.** It relies on unprivileged user
  namespaces; see [sandbox.md](docs/sandbox.md).
- **Linux x86_64 only.** Windows is planned after the Linux release process is
  routine.
- **Only an idle memory baseline is published.** Startup, page-load and
  real-workload numbers are not measured yet; the idle PSS comparison is in
  [benchmarks.md](docs/benchmarks.md#results-baseline-2026-12-14).

## FAQ

**What is Velo?**
A minimal Linux browser built from `brave-core`: Chromium plus Brave Shields,
without Brave's crypto, ads, AI and services.

**Is Velo affiliated with Brave?**
No. It is an independent build overlay. Brave, Brave Shields and Chromium are
upstream projects; Velo is not endorsed by them.

**Does Velo support Chrome extensions?**
Yes, Chromium extensions load. Velo does not run its own extension store or
curate a list.

**Does Velo include Widevine or sync?**
No. DRM-protected video and cloud sync are not bundled.

**Does Velo update automatically?**
No. Install the new asset by hand until a repository or Flatpak remote exists.
Only the latest release is supported.

**Which platforms are supported?**
Linux x86_64 only. Windows is planned after the Linux release process is routine;
see the [roadmap](docs/roadmap.md).

## Documentation

| Document | What it answers |
| :--- | :--- |
| [Installation](docs/installation.md) | Every format, verification, updates, removal. |
| [Maintenance](docs/maintenance.md) | Update policy, response targets, per-bump cost. |
| [Sandbox](docs/sandbox.md) | Which sandbox each format uses, and the AppImage limitation. |
| [Privacy](docs/privacy.md) | What is compiled out and what still uses the network. |
| [Security](docs/security.md) | Supported versions, disclosure, signatures. |
| [Benchmarks](docs/benchmarks.md) | Method, first baseline results and raw samples. |
| [Build](docs/build.md) | Requirements, patches, GN, packaging, runners. |
| [Release gates](docs/release-gates.md) | The command behind every release claim. |
| [Roadmap](docs/roadmap.md) | What comes next, and what is deliberately not planned. |

## Roadmap

| Version | Goal |
| :--- | :--- |
| **1.1** | AUR, Flatpak, distribution |
| **1.2** | Startup, CPU and real-page benchmarks |
| **1.3** | Documentation, contributions, issue and PR templates |
| **Future** | Windows, if the Linux process stays sustainable |

Release verification is already green for 1.0.0 and the checksums are signed;
what remains in 1.1 is distribution. The detailed plan, with a "Done when" for
each item, is in [docs/roadmap.md](docs/roadmap.md).

## Contributing

Patches are exact upstream snippets, not a branch. Before changing one, run:

```bash
python3 scripts/check-patches.py --replay --verbose
```

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow. For a security
issue, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Credits

Built on [Brave](https://github.com/brave/brave-core) and
[Chromium](https://www.chromium.org/), with `adblock-rust` and filter lists from
the EasyList and uBlock projects. Not affiliated with or endorsed by Brave
Software.

## License

Velo is released under the [Mozilla Public License 2.0](LICENSE). *Less. But better.*
