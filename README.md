<div align="center">
  <img src="branding/icons/product_logo_128.png" alt="Velo" width="112" />
  <h1>Velo</h1>
  <p><strong>Chromium + Brave Shields. Nothing else.</strong></p>
  <p>A fast, quiet, low-memory web browser for Linux.<br/>
  No crypto · No AI · No ads · No telemetry · No upsells</p>

  <p>
    <a href="https://github.com/h73212653-code/Velo/releases">
      <img src="https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release" alt="Latest release" />
    </a>
    <img src="https://img.shields.io/badge/platform-Linux%20x86__64-0F172A?style=flat-square" alt="Linux x86_64" />
    <img src="https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square" alt="Chromium 160" />
    <img src="https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square" alt="MPL-2.0" />
  </p>

  <p>
    <a href="#install">Install</a> ·
    <a href="#custom-css">Custom CSS</a> ·
    <a href="#build-from-source">Build</a> ·
    <a href="README.es.md">Español</a>
  </p>
</div>

![Velo 1.0 showing the release page](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 on Arch Linux (Wayland). Chromium 160, Brave Shields, one tab, no extensions.</sub></p>

---

## Why another browser?

Brave is a great browser wrapped in a lot of things most people never asked for: a
wallet, a rewards program, its own ads, an AI assistant, a VPN, a news feed, a
crypto token. All of that ships in the binary, runs code, and takes memory.

**Velo keeps the two pieces that actually matter** — the Chromium engine and
**Brave Shields** (`adblock-rust`) — and compiles everything else out. It is not a
new engine and not a fork with its own security model: every release is built from
a pinned `brave-core` commit, so Chromium security fixes arrive with the base.

The result is a browser with fewer processes, less background work, no crypto
prompts, no newsletter popups, and no "upgrade now" nags. It opens, browses, blocks
ads, and gets out of the way.

## What you get

| Feature | What it means |
| :--- | :--- |
| **Brave Shields** | The real thing: ads, trackers, fingerprinting and HTTPS upgrades via `adblock-rust`. Same engine as Brave. |
| **No bloat** | Wallet, BAT/Rewards, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine, Containers and the stats updater are removed at compile time. |
| **Low memory** | No background mode, no network prediction, memory saver available as a system policy. Fewer services than a stock Brave build. |
| **Your CSS** | Drop a `userContent.css` in the profile and restyle any site — no extension, no restart, no extra process. |
| **Isolated profile** | Lives in `~/.config/Velo/`, separate from Brave and Chrome. Nothing is shared or migrated silently. |
| **Portable** | A single AppImage. No install, no root, no dependency hunting. |

### Is Velo for you?

**A good fit if…**

- you want Chromium compatibility and real ad blocking without a crypto dashboard;
- you are on a laptop with 4–8 GB of RAM and want fewer background services;
- you like tweaking CSS, auditing processes, or running a predictable minimal browser;
- you prefer a portable AppImage you can delete without leaving a system behind.

**Look elsewhere if…**

- you need Netflix/Spotify DRM out of the box;
- you rely on cloud sync or a vendor-managed update channel;
- you are on Windows, macOS or ARM;
- you want an auto-updating browser with a support team behind it.

## How it works

This repository is the **build overlay**, not a copy of Chromium. It contains the
GN flags, branding, patches and packaging scripts. The actual browser is compiled
from upstream sources:

1. `scripts/init.sh` checks out `brave-core` at a pinned commit and downloads Chromium.
2. `scripts/apply-velo.py` applies the Velo branding and the de-bloat patches.
3. `config/velo.gn` disables the features that should not exist.
4. `scripts/package-appimage.sh` produces the AppImage.

That is why GitHub shows Python and Shell here: the C++ and Rust code lives upstream.

## Install

### AppImage (recommended)

Requires Linux x86_64, GTK3 and NSS (present on every major desktop).

```bash
# Download
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256

# Verify and run
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

If the AppImage complains about FUSE 2 (common on newer Ubuntu), install
`libfuse2`/`libfuse2t64`, or run it without FUSE:

```bash
./Velo-x86_64.AppImage --appimage-extract-and-run
```

### Add it to your app menu

```bash
curl -LO https://raw.githubusercontent.com/h73212653-code/Velo/main/scripts/install.sh
bash install.sh ./Velo-x86_64.AppImage
```

The script verifies the checksum (when the `.sha256` file is next to the AppImage),
copies it to `~/.local/share/velo`, adds a `velo` command in `~/.local/bin`, installs
the icon and creates `velo.desktop` with the correct paths. You can also use
**Gearlever** or **AppImageLauncher** if you prefer a GUI.

### Update

Velo does not self-update. Download the new AppImage from
[Releases](https://github.com/h73212653-code/Velo/releases) and replace the old one
(or re-run `install.sh`). Your profile and settings are kept.

### Uninstall

```bash
rm -f ~/.local/share/velo/Velo.AppImage \
      ~/.local/bin/velo \
      ~/.local/share/applications/velo.desktop \
      ~/.local/share/icons/hicolor/256x256/apps/velo.png
rmdir ~/.local/share/velo 2>/dev/null || true
rm -rf ~/.config/Velo   # optional: removes profile, bookmarks and settings
```

## First run

Velo starts with a clean, isolated profile. A few useful things:

- **Set it as default browser** if you want links from other apps to open in Velo
  (the first-run prompt, or *Settings → Default browser*).
- **Extensions** install from the Chrome Web Store, as in Brave/Chromium.
- **Widevine/DRM is not bundled**, so some streaming services (Netflix, Spotify web)
  may not play protected content out of the box.

## Ad blocking

Shields works out of the box, with no download and no account. Velo ships a copy
of four filter lists next to the binary — EasyList, EasyPrivacy, uBlock Origin's
filters and Brave Unbreak — and loads them into the adblock engine as the profile
starts, so blocking is already active on the first page load.

Those lists are seeded as ordinary filter-list subscriptions, so the browser keeps
them current on its own: the first refresh runs a few seconds after startup and
then follows the expiry each list asks for (usually daily). Everything lives in
your profile, under `~/.config/Velo/Velo-Browser-Development/`. Custom rules and
your own list URLs work as they do in Brave.

Velo deliberately does not fetch lists from Brave's component server. That service
answers 403 to builds without a Brave services key, and self-built binaries do not
have one; bundled defaults plus public subscriptions are the replacement. If a
refresh fails, blocking continues with the copy you already have.

## Low memory

Velo already ships without Brave's background services. For a system-wide,
belt-and-braces policy, install the included JSON:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

It enables *Memory Saver*, disables background mode, disables network prediction,
and turns off the Brave-specific services that no longer exist in Velo.

> RAM use still depends on tabs, extensions and sites. If you want numbers for your
> machine, use [`scripts/bench-ram.sh`](scripts/bench-ram.sh) (see
> [docs/benchmarks.md](docs/benchmarks.md)) instead of trusting a screenshot.

## Custom CSS

Create the file:

```bash
mkdir -p ~/.config/Velo
$EDITOR ~/.config/Velo/userContent.css
```

Example — calmer selection colour, thinner scrollbars, no smooth scrolling:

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

Every page load re-reads the file, so you can iterate without restarting. If a site
uses a strict Content-Security-Policy, it may ignore injected styles. More recipes
live in [`examples/userContent.css`](examples/userContent.css).

## Build from source

**Requirements:** Linux x86_64, `git`, `node` (20+), `pnpm`, `python3`,
`libcurl-gnutls` on Arch, **80+ GB** free disk, and **24+ GB** of RAM + swap for
linking.

```bash
git clone https://github.com/h73212653-code/Velo.git
cd Velo
./scripts/init.sh          # clones brave-core + Chromium (long, ~100 GB)
./scripts/build-local.sh   # applies patches, builds Release
./scripts/package-appimage.sh
./scripts/smoke-test.sh    # headless check that Shields really blocks ads
```

The build is pinned by [`config/brave-core.ref`](config/brave-core.ref) to the exact
commit used for the current release (Brave 1.103.27 / Chromium 160). Override it with
`BRAVE_CORE_REF=<tag-or-commit> ./scripts/init.sh` to test another base.

`smoke-test.sh` needs no display: it starts a tiny local server, loads a probe page
headlessly and checks that three well-known third-party ad URLs are blocked while a
control URL still loads. Run it against any build — `./scripts/smoke-test.sh
dist/Velo-x86_64.AppImage` or `./scripts/smoke-test.sh src/out/Release/velo`.

To check the profile you already use, point it at that profile (close Velo first):

```bash
VELO_SMOKE_PROFILE=~/.config/Velo/Velo-Browser-Development ./scripts/smoke-test.sh
```

Output: `src/out/Release/velo`, then `dist/Velo-x86_64.AppImage` (about 267 MB).

### Why so heavy?

Chromium is huge. The first checkout and build need time, disk and RAM; incremental
builds are much faster. `build-local.sh` caps Ninja jobs to avoid OOM and warns if
RAM + swap is below 24 GB. Add temporary swap on NVMe if your machine is small.

## Security

- Velo uses Chromium's sandbox (`velo_sandbox`) and Brave's Shields engine.
- Telemetry is off by default; the Brave stats updater is not compiled in.
- Ad blocking starts from filter lists bundled with the binary, then refreshes them
  from the list authors' own URLs. Certificate revocation data and other Chromium
  components still update as usual.
- AppImages are checksummed. Release assets are built from the public sources here.
- Velo does **not** auto-update. If you need guaranteed patch cadence, use upstream
  Brave/Chromium until Velo has automated builds.

Found a vulnerability? Please follow [SECURITY.md](SECURITY.md) instead of opening a
public issue.

## FAQ

**Is Velo affiliated with Brave?**
No. It is an independent build overlay for `brave-core`. Brave, Brave Shields and the
Brave logo are trademarks of Brave Software; Velo is not endorsed by them.

**Does it block YouTube ads?**
Same Shields engine as Brave, fed by EasyList, EasyPrivacy, uBlock filters and Brave
Unbreak instead of Brave's private component lists. Video ads and most overlays go
away; a promotional card can slip through where Brave's own list would have caught
it. Aggressive blocking can break sites.

**Why not just disable Brave's extras in Settings?**
Disabling a setting hides the UI; the code and its services still ship. Velo removes
the wallet, ads, rewards and AI at compile time, so they never start. The upgrade
nags are patched out too.

**Does it support Chrome extensions?**
Yes, through the Chrome Web Store, inherited from Chromium.

**Is it lighter than Firefox?**
Different engines, different trade-offs. Velo trims Brave's services; Firefox is also
very efficient with a handful of tabs. Measure both with
[`scripts/bench-ram.sh`](scripts/bench-ram.sh) on your machine instead of trusting a
table you found online.

**Does sync work?**
There is no Velo account or cloud service. Export/import bookmarks or use your own
sync setup; keeping the browser local is the point.

**Windows, macOS, ARM?**
Not today. Linux x86_64 only. ARM64 and other platforms are possible but untested.

**Why is it called Velo?**
Short for velocity. Also short enough to type.

**Can I help?**
Yes — test it, report what breaks, and keep the scope small. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap

- [ ] Reproducible builds in CI with a pinned `brave-core` ref
- [ ] Automated RAM benchmark table, published with methodology
- [ ] AUR package and Flatpak
- [ ] Optional translucent window / compositor experiments (Zen-style)
- [ ] More `userContent.css` examples

## Credits

Built on the shoulders of [Brave](https://github.com/brave/brave-core) and
[Chromium](https://www.chromium.org/). Ad blocking by
[`adblock-rust`](https://github.com/brave/adblock-rust). Velo is an independent
project and is not affiliated with or endorsed by Brave Software.

Licensed under the [Mozilla Public License 2.0](LICENSE).

---

If Velo saves you some RAM, a ⭐ helps other people find it.
