<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nothing unnecessary.**

A minimal, privacy-focused browser for Linux.

`no wallet` · `no rewards` · `no Brave Ads` · `no AI extras` · `no project telemetry`

[![release](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![packages](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![license](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Install](#install) · [Documentation](#documentation) · [Verified facts](#verified-facts-100) ·
[FAQ](#faq) · [Roadmap](#roadmap) · [Español](README.es.md)

</div>

![Velo 1.0 showing the release page](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 on Arch Linux (Wayland) · Chromium 160 · Brave Shields · one tab · no extensions</sub></p>

---

## What is Velo?

Velo is a minimal browser built on `brave-core`. It keeps the Chromium engine and
Brave Shields, and compiles out the rest: wallet, rewards, Brave Ads, Leo AI,
News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine, Containers and the
stats updater. They are not hidden behind a setting; they are not in the binary.

It is not a new engine and not a fork with its own security model. Every release
is built from one pinned `brave-core` commit, so Chromium fixes arrive with the
base.

## Why Velo?

Brave is a good browser wrapped in a lot of things most people never asked for.
All of it ships in the binary and runs code, even when it is switched off.

Velo keeps the two pieces that matter — the engine and the ad blocker — and
removes the ecosystem around them. Less surface, fewer processes, and a browser
that gets out of the way.

## Key features

| | |
| :--- | :--- |
| **Chromium** | Web compatibility, extensions and the renderer you already know. |
| **Brave Shields** | The real `adblock-rust` engine, fed by EasyList, EasyPrivacy, uBlock filters and Brave Unbreak. |
| **Minimal surface** | No wallet, no rewards, no Brave Ads, no AI extras, no vendor services. |
| **Separate profile** | `~/.config/Velo/`, isolated from Brave and Chrome. |
| **Your CSS** | `~/.config/Velo/userContent.css`, re-read on every page load. |
| **Three formats** | AppImage, `.deb` and `.rpm` from one build. |

## Install

Linux x86_64. Pick the shape that matches your system. Asset names are stable, so
these links keep working across releases.

### AppImage

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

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

The packages are **not signed** yet: the checksum proves integrity, not
authorship. There is no auto-updater and no distribution repository, so a new
release is installed by hand. The full guide — verification, removal, FUSE,
Ubuntu's `t64` libraries, openSUSE — is in
[docs/installation.md](docs/installation.md).

## Current status

- **1.0.0**, built from Brave `1.103.27` / Chromium `160.1.103.0`.
- Built **locally by the maintainer**. CI validates packaging and patches; a
  separate workflow installs and tests the published assets. The full Chromium
  build needs a runner with 80+ GB and is not a stock hosted-runner capability.
  See [build.md](docs/build.md#ci-and-runners).
- **No auto-update.** Only the latest release is supported; see
  [maintenance.md](docs/maintenance.md).
- **Unsigned artifacts.** Checksums only; see [security.md](docs/security.md).

## Limitations

- **No Widevine / DRM**, so Netflix, Spotify and similar services do not play
  protected content out of the box.
- **No cloud sync** and no Velo account.
- **No automatic updates** and no APT/DNF repository yet.
- **The AppImage has no setuid sandbox fallback.** It relies on unprivileged user
  namespaces; see [sandbox.md](docs/sandbox.md).
- **Linux x86_64 only.** Windows is future work, after Linux releases are routine.
- **No published performance results yet.** The methodology exists; the numbers
  do not. See [benchmarks.md](docs/benchmarks.md).

## Verified facts (1.0.0)

| **39** | **3/3** | **31** | **671** | **160** |
| :---: | :---: | :---: | :---: | :---: |
| patches checked against the pin | third-party ad URLs blocked, control loaded | runtime libraries, matched to `DT_NEEDED` | files and symlinks identical in the `.deb` and `.rpm` | Chromium base |

The download is **268 MB** for the AppImage and **212 MB** for each package,
about **810 MB** installed. These are checks, not comparative performance
results. There is no published RAM or CPU claim until
[benchmarks.md](docs/benchmarks.md) contains measured numbers. The commands behind
every row are in [release-gates.md](docs/release-gates.md).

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
| [Benchmarks](docs/benchmarks.md) | Method and comparison rules; results when measured. |
| [Build](docs/build.md) | Requirements, patches, GN, packaging, runners. |
| [Release gates](docs/release-gates.md) | The command behind every release claim. |
| [Roadmap](docs/roadmap.md) | What comes next, and what is deliberately not planned. |

## Roadmap

| Version | Goal |
| :--- | :--- |
| **1.1** | Signing, AUR, distribution, release verification |
| **1.2** | Measured benchmarks, with method and raw samples |
| **1.3** | Documentation, contributions, issue and PR templates |
| **Future** | Windows, if the Linux process stays sustainable |

The detailed plan, with a "Done when" for each item, is in
[docs/roadmap.md](docs/roadmap.md).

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

License: [MPL-2.0](LICENSE). *Less. But better.*
