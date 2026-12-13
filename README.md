<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nothing else.**

A fast, quiet, low-memory web browser for Linux.

`no crypto` · `no AI` · `no ads` · `no telemetry` · `no upsells`

[![release](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![packages](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
[![build](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/build-linux.yml?style=flat-square&label=build)](https://github.com/h73212653-code/Velo/actions/workflows/build-linux.yml)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![license](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Install](#install) · [Ad blocking](#ad-blocking) · [Custom CSS](#custom-css) ·
[Build](#build-from-source) · [Security](#security) · [FAQ](#faq) ·
[Roadmap](docs/roadmap.md) · [Español](README.es.md)

</div>

![Velo 1.0 showing the release page](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 on Arch Linux (Wayland) · Chromium 160 · Brave Shields · one tab · no extensions</sub></p>

---

## The short version

| | |
| :--- | :--- |
| **Ad blocking** | Brave Shields — the real `adblock-rust` engine from Brave, fed by EasyList, EasyPrivacy, uBlock filters and Brave Unbreak, bundled so it works before any download. |
| **What is missing** | Wallet, BAT and rewards, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback, Containers, the stats updater: gone at compile time, not hidden in a setting. |
| **Where it lives** | `~/.config/Velo/`, isolated from Brave and Chrome. Nothing shared, nothing migrated in the night. |
| **Your styles** | `~/.config/Velo/userContent.css`, re-read on every page load. No extension, no restart, no extra process. |
| **Three ways to install** | A portable AppImage, a `.deb` for Debian and Ubuntu, an `.rpm` for Fedora and openSUSE. Same browser, same runtime, one build. |
| **What it is not** | Not a new engine, not a fork with its own security model: every release is built from one pinned `brave-core` commit, so Chromium fixes arrive with the base. |

---

## Why another browser?

Brave is a very good browser wrapped in a lot of things most people never asked
for: a wallet, a rewards programme, its own ads, an AI assistant, a VPN, a news
feed, a crypto token. All of that ships in the binary, runs code, and takes
memory — even when you switch every one of it off in Settings.

**Velo keeps the two pieces that actually matter** — the Chromium engine and
**Brave Shields** — and compiles the rest out. What is left opens, browses,
blocks ads and gets out of the way: fewer processes, less background work, no
crypto prompts, no newsletter popups, no "upgrade now" nags.

### Is Velo for you?

**A good fit if…**

- you want Chromium compatibility and real ad blocking without a crypto dashboard;
- your laptop has 4–8 GB of RAM and you would like fewer background services;
- you like tweaking CSS, auditing process lists, running a predictable browser;
- you want an AppImage you can delete without leaving anything behind — or a
  `.deb` / `.rpm` that installs like a normal package.

**Look elsewhere if…**

- you need Netflix or Spotify DRM out of the box (Widevine is not bundled);
- you rely on cloud sync or a vendor-managed update channel;
- you are on Windows, macOS or ARM;
- you want an auto-updating browser with a support team behind it.

---

## Install

**Linux x86_64, GTK3 and NSS** — the libraries a normal desktop already has. Pick
the shape that matches how your system installs software:

| Format | Best for | Install | Update | Uninstall |
| :--- | :--- | :--- | :--- | :--- |
| **AppImage** | any Linux, no root, no trace | `chmod +x` and run | replace the file | delete the file |
| **`.deb`** | Debian, Ubuntu, Linux Mint, Zorin | `sudo apt install ./velo_*.deb` | install the new file by hand until Velo is in a repository | `sudo dpkg -r velo` |
| **`.rpm`** | Fedora, RHEL, openSUSE, Rocky | `sudo dnf install ./velo-*.x86_64.rpm` | install the new file by hand until Velo is in a repository | `sudo dnf remove velo` |

Every asset has a `.sha256` next to it in
[Releases](https://github.com/h73212653-code/Velo/releases). Check it once:

```bash
sha256sum -c Velo-x86_64.AppImage.sha256
```

### AppImage (recommended)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

> [!TIP]
> If an AppImage complains about FUSE 2 — common on newer Ubuntu — install
> `libfuse2` / `libfuse2t64`, or run it without FUSE:
> `./Velo-x86_64.AppImage --appimage-extract-and-run`

Want it in the application menu? This installs the AppImage for your user, adds a
`velo` command in `~/.local/bin`, the icon and a `.desktop` entry with the right
paths (it verifies the checksum when the `.sha256` sits next to the file):

```bash
curl -LO https://raw.githubusercontent.com/h73212653-code/Velo/main/scripts/install.sh
bash install.sh ./Velo-x86_64.AppImage
```

Prefer a GUI? **Gearlever** or **AppImageLauncher** do the same job.

### Debian and Ubuntu (`.deb`)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/velo_1.0.0_amd64.deb
sha256sum -c velo_1.0.0_amd64.deb.sha256   # download the .sha256 too
sudo apt install ./velo_1.0.0_amd64.deb    # dpkg -i works too; apt pulls the deps
velo
```

The package installs the browser under `/opt/velo`, puts a small POSIX wrapper at
`/usr/bin/velo`, and registers the desktop entry, seven icon sizes, the AppStream
metainfo (so GNOME Software and the KDE Discoverer can show Velo) and the
licenses. `dpkg -V velo` verifies every installed file against the checksums in
the package.

> [!NOTE]
> Ubuntu 24.04 renamed some libraries to `t64` variants
> (`libasound2t64`, `libcups2t64`, …). Those still provide the classic names, so
> the same `.deb` resolves on Debian 12, Ubuntu 22.04 and Ubuntu 24.04.

### Fedora, RHEL and openSUSE (`.rpm`)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/velo-1.0.0-1.x86_64.rpm
sha256sum -c velo-1.0.0-1.x86_64.rpm.sha256
sudo dnf install ./velo-1.0.0-1.x86_64.rpm   # or: sudo rpm -Uvh ./velo-*.x86_64.rpm
rpm -V velo
velo
```

The RPM asks for its libraries as file requirements — `libnss3.so()(64bit)`,
`libgbm.so.1()(64bit)`, and so on — so each distribution resolves them from its
own package set instead of trusting a hard-coded list of package names.
Everything else is the same layout as the `.deb`.

> [!TIP]
> Building the packages yourself? `scripts/package-linux.sh` writes both from a
> real build, and `--fake` packages a stub payload in a second so CI can install
> and remove them with the real tools. See [Build from
> source](#build-from-source).

### Update and removal

Velo does not self-update. With the AppImage, download the new file and replace
the old one (or re-run `install.sh`). With the packages, your package manager
does it once Velo is in a repository; until then, install the new release by
hand. The profile survives either way.

```bash
# AppImage installed via install.sh
rm -f ~/.local/share/velo/Velo.AppImage ~/.local/bin/velo \
      ~/.local/share/applications/velo.desktop \
      ~/.local/share/icons/hicolor/256x256/apps/velo.png
rmdir ~/.local/share/velo 2>/dev/null || true

# Packages
sudo dpkg -r velo        # or: sudo apt remove velo
sudo dnf remove velo     # or: sudo rpm -e velo

# Optional: the profile, bookmarks and settings
rm -rf ~/.config/Velo
```

## First run

Velo starts with a clean, isolated profile in `~/.config/Velo/` (the browser's
own state is under `Velo-Browser-Development/`, which is what Shields and your
settings use). A few things worth knowing:

- **Make it the default browser** if you want links from other apps to land here:
  the first-run prompt, or *Settings → Default browser*.
- **Extensions** install from the Chrome Web Store, exactly as in Brave.
- **Widevine is not bundled**, so Netflix and Spotify web may not play protected
  content. Regular video, YouTube and HTML5 streams are fine.
- **No account, no sync.** Bookmarks export and import; keeping the browser local
  is part of the design.

## Ad blocking

Shields works on the first page load, with no download and no account. Velo ships
copies of four filter lists next to the binary — **EasyList, EasyPrivacy, uBlock
Origin's filters and Brave Unbreak** — and loads them into the adblock engine as
the profile starts.

Those lists are seeded as ordinary subscriptions, so the browser keeps them fresh
on its own: the first refresh runs a few seconds after startup and then follows
the expiry each list asks for, usually daily. Everything lives in your profile.
Custom rules and your own list URLs work as they do in Brave.

Velo deliberately does not fetch lists from Brave's component server: that
service answers 403 to builds without a Brave services key, and self-built
binaries do not have one. Bundled defaults plus public subscriptions are the
replacement, and if a refresh fails, blocking continues with the copy you already
have.

The claim is tested, not asserted. [`scripts/smoke-test.sh`](scripts/smoke-test.sh)
starts a tiny local server, loads a probe page headlessly and checks that three
well-known third-party ad URLs are blocked while a control URL still loads:

```console
[ok] all 3 third-party ad URLs blocked after 1 probe round(s)
```

Run it against any build — the AppImage, the raw binary, or the profile you
actually use (`VELO_SMOKE_PROFILE=…`, with Velo closed).

## Low memory

Velo already ships without Brave's background services, network prediction and
background mode. For a system-wide, belt-and-braces policy, install the included
JSON:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

It turns on *Memory Saver*, keeps background mode off, and disables the
Brave-specific services that no longer exist in Velo.

> [!WARNING]
> RAM use depends on tabs, extensions and sites. If you want numbers for your
> machine, measure them with [`scripts/bench-ram.sh`](scripts/bench-ram.sh)
> ([docs/benchmarks.md](docs/benchmarks.md)) instead of trusting a screenshot —
> including the ones on this page.

## Custom CSS

```bash
mkdir -p ~/.config/Velo
$EDITOR ~/.config/Velo/userContent.css
```

Calmer selection colour, thinner scrollbars, no smooth scrolling:

```css
::selection {
  background: #06b6d4;
  color: #001018;
}

* {
  scrollbar-width: thin;
}

html {
  scroll-behavior: auto !important;
}
```

Every page load re-reads the file, so you can iterate without restarting. A site
with a strict Content-Security-Policy may ignore injected styles. More recipes:
[`examples/userContent.css`](examples/userContent.css).

## Build from source

**Requirements:** Linux x86_64, `git`, `node` 26 (brave-core declares
`devEngines.runtime >=26.13.1 <27` and pnpm enforces it), `pnpm`, `python3`,
`libcurl-gnutls` on Arch, **80+ GB** of free disk and **24+ GB** of RAM plus swap
for linking.

This repository is the **build overlay**, not a copy of Chromium: GN flags,
branding, patches and packaging. The browser itself is compiled from upstream
sources.

```bash
git clone https://github.com/h73212653-code/Velo.git
cd Velo
./scripts/init.sh            # brave-core + Chromium (long, ~100 GB)
./scripts/build-local.sh     # applies the patches, builds Release
./scripts/package-appimage.sh
./scripts/package-linux.sh   # .deb and .rpm from the same tree
./scripts/smoke-test.sh      # headless proof that Shields blocks ads
```

[`config/brave-core.ref`](config/brave-core.ref) pins the exact commit used for
the current release (Brave 1.103.27 / Chromium 160). Try another base with
`BRAVE_CORE_REF=<tag-or-commit> ./scripts/init.sh`.

### The patches have to keep fitting

Velo has no branch of brave-core. Every change is an exact upstream snippet plus
its replacement, applied by [`scripts/apply-velo.py`](scripts/apply-velo.py) —
which means a snippet that stopped matching upstream would fail *quietly*, and
the release you downloaded would have been built from an unpatched browser.

[`scripts/check-patches.py`](scripts/check-patches.py) is the gate:

```bash
./scripts/check-patches.py            # every snippet vs. the pinned sources
./scripts/check-patches.py --replay   # rebuild the tree in a sandbox and diff it
```

```console
[info] checked 39 patches against the pinned checkouts
  clean    39
[ok] every patch applies to the pinned sources
```

`--replay` reproduces the whole patched tree from a pristine checkout plus the
upstream patch series and compares it byte for byte with the working tree, so
"clean" cannot mean "matches a file nobody rebuilt". CI runs the check on every
release build.

### Packaging, and how it is checked

```bash
./scripts/package-linux.sh --check-deps   # config/runtime-libs vs. DT_NEEDED
./scripts/package-linux.sh                # dist/velo_*_amd64.deb + .rpm + .sha256
./scripts/package-linux.sh --fake         # a stub payload, for CI
```

Both containers are written by
[`scripts/mk-package.py`](scripts/mk-package.py) using only the Python standard
library, because the machine that makes a release is often an Arch box with
neither `dpkg` nor `rpm` installed. Since a hand-written container deserves no
trust, [`.github/workflows/packages.yml`](.github/workflows/packages.yml) opens,
installs, verifies and removes each format with its own distribution's tools:
`dpkg-deb`, `apt`, `dpkg -V` and `dpkg -r` in a Debian 12 container, and `rpm
-qpl`, `rpm2cpio | cpio`, `dnf install`, `rpm -V` and `rpm -e` on Fedora 43 — with
Fedora 45 (rpm 6) running informationally, so a new rpm can warn about the format
without blocking a release.

The `.rpm` is held to a measurement rather than to a list of expectations: the job
downloads the `hello` package that the Fedora release running it built with its own
rpm, and requires Velo's package to earn every digest verdict that one earns. Today
that is `Header SHA256 digest: OK` and `Payload SHA256 digest: OK`, and nothing
`rpm -K -v` wants to complain about.

[`scripts/compare-payloads.py`](scripts/compare-payloads.py) closes the other gap:
it opens the `.deb`'s `data.tar.xz` and the `.rpm`'s payload independently and
requires the same paths, types, modes, owners, sizes and SHA-256 for every file and
symlink in both, so "the same browser in two containers" is a test and not a
sentence.

The build workflow installs the real `.deb`, runs `dpkg -V`, validates the desktop
entry, and runs the ad-block probe against the installed browser. The AppImage job
re-extracts its own output and compares sizes before publishing it, because a full
`/tmp` once produced an image of zero-byte files while the packer exited 0.

`config/runtime-libs` is the dependency contract. The script compares it with the
`DT_NEEDED` entries of the built binary, so a new link-time dependency cannot
slip into a package without somebody noticing.

## Security

- Velo uses Chromium's sandbox (`velo_sandbox`, setuid root in the packages) and
  Brave's Shields engine.
- Telemetry is off by default and the Brave stats updater is not compiled in.
- Ad blocking starts from bundled lists, then refreshes them from the list
  authors' own URLs. Certificate revocation data and other Chromium components
  update as usual.
- Release assets are built from the public sources in this repository, and every
  one has a `.sha256`.
- Velo does **not** auto-update. If you need a guaranteed patch cadence, use
  upstream Brave or Chromium until Velo has automated builds.

Found a vulnerability? Follow [SECURITY.md](SECURITY.md) instead of opening a
public issue.

## Numbers we will stand behind

Everything here was measured on the machine that built the release, and you can
reproduce it. Sizes are approximate; `bench-ram.sh` prints memory on *your*
machine.

| | |
| :--- | :--- |
| Patches in the overlay | 39, all checked against the pinned sources |
| Pinned base | Brave 1.103.27 / Chromium 160.1.103.0 |
| Download, AppImage | ~268 MB |
| Download, `.deb` and `.rpm` | ~212 MB each, ~810 MB installed |
| Same payload in both containers | every path, mode and SHA-256 compared by `scripts/compare-payloads.py` in CI |
| Runtime libraries required | 31, verified against `DT_NEEDED` |
| Ad-block probe | 3/3 third-party ad URLs blocked, control URL loaded |
| `.deb` install | installed, `dpkg -V` clean, desktop entry valid, removed again — Debian 12 |
| `.rpm` digests | the same verdicts from `rpm -K -v` as Fedora's own `hello` — Fedora 43 |

## FAQ

**Is Velo affiliated with Brave?**
No. It is an independent build overlay for `brave-core`. Brave, Brave Shields and
the Brave logo are trademarks of Brave Software, and Velo is not endorsed by them.

**Does it block YouTube ads?**
Same Shields engine as Brave, fed by EasyList, EasyPrivacy, uBlock filters and
Brave Unbreak instead of Brave's private component lists. Video ads and most
overlays go away; a promotional card can slip through where Brave's own list
would have caught it. Aggressive blocking can break sites — that is what the
Shields panel and custom rules are for.

**Why not just turn off Brave's extras in Settings?**
A setting hides the UI; the code and its services still ship and still run. Velo
removes the wallet, ads, rewards and AI at compile time, so they never start. The
upgrade nags are patched out too.

**Does it support Chrome extensions?**
Yes, through the Chrome Web Store, inherited from Chromium.

**Is it lighter than Firefox?**
Different engines, different trade-offs. Velo trims Brave's services; Firefox is
also efficient with a handful of tabs. Measure both with
[`scripts/bench-ram.sh`](scripts/bench-ram.sh) on your machine instead of trusting
a table you found online.

**Is the `.deb` signed, and why `apt install ./…`?**
The packages are built by a public CI run, not by a distribution, so they carry no
distribution key: install with `apt install ./…` / `dnf install ./…` (or
`rpm -Uvh`), which is how self-built packages are installed everywhere. Each one
is accompanied by a `.sha256`, and `dpkg -V velo` / `rpm -V velo` verify the
installed files afterwards.

**How do I know the `.deb` and the `.rpm` are the same browser?**
Because CI compares them instead of trusting the script that wrote them:
[`scripts/compare-payloads.py`](scripts/compare-payloads.py) opens each container
with a different reader and requires the same paths, modes and SHA-256 for every
file in both. The two directories differ by design — dpkg's tar lists each parent
directory, rpm creates them at install time — and nothing else does.

**Is Velo updated on a schedule?**
No. The base is pinned in [`config/brave-core.ref`](config/brave-core.ref), and a
release means moving that pin, rebuilding, and letting CI verify the result. That
is deliberate: the alternative is an updater service and a signing
infrastructure, which Velo does not have yet. Subscribe to releases if you want to
know when the pin moves.

**Why is the profile called `Velo-Browser-Development`?**
Because the browser's product name is *Velo Browser* and the build is not
"official" in Chromium's sense: that directory is where the profile state lives,
and `~/.config/Velo/` is where Velo itself looks for `userContent.css` and its
bundled lists.

**Windows, macOS, ARM?**
Not today: Linux x86_64 only. ARM64 and other platforms are possible but untested.

**Why "Velo"?**
Short for velocity. Also short enough to type.

**Can I help?**
Yes — test it, report what breaks, and keep the scope small.
[CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap

The full plan, with the reasoning and what would count as done for each item, is
[`docs/roadmap.md`](docs/roadmap.md). The short version:

- **1.1** — smaller download (trim `locales/`), signed release artifacts, AUR
  `velo-bin` and Flatpak so installing and updating is one command.
- **1.2** — published memory benchmarks measured on stated hardware, with the
  method in `docs/benchmarks.md`; nothing in the table invented.
- **1.3** — `CHANGELOG.md`, a pull-request template and GitHub Discussions, so
  contributing does not require reading the whole repository first.

Windows is not on that list: it needs a second full build pipeline and a signing
certificate, and it should come after artifacts that can be verified and updated.

## Credits

Built on the shoulders of [Brave](https://github.com/brave/brave-core) and
[Chromium](https://www.chromium.org/). Ad blocking by
[`adblock-rust`](https://github.com/brave/adblock-rust). Filter lists by the EasyList
and uBlock projects. Velo is an independent project and is not affiliated with or
endorsed by Brave Software.

Licensed under the [Mozilla Public License 2.0](LICENSE).

---

<p align="center">
  If Velo saves you some RAM, a <strong>★</strong> helps other people find it.
</p>
