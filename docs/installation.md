# Installing Velo

Velo is a Linux x86_64 browser. The same build ships as an AppImage, a `.deb`
and a `.rpm`. Download links stay stable across releases:

| Format | Asset |
| :--- | :--- |
| AppImage | [`Velo-x86_64.AppImage`](https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage) |
| Debian / Ubuntu | [`velo_amd64.deb`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb) |
| Fedora / RHEL / openSUSE | [`velo_x86_64.rpm`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm) |

Every asset has a `.sha256` next to it, and `checksums.txt` is signed keyless with
Sigstore. The checksum proves integrity; the signature ties the checksums to the
release workflow in this repository. See [security.md](security.md#downloads).

## Verify before installing

Install [cosign](https://github.com/sigstore/cosign/releases), then verify the
signed checksums and the asset you downloaded:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt.bundle
cosign verify-blob \
  --bundle checksums.txt.bundle \
  --certificate-identity-regexp '^https://github\.com/h73212653-code/Velo/\.github/workflows/sign-release\.yml@refs/(heads/main|tags/v[0-9]+\.[0-9]+\.[0-9]+)$' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  checksums.txt
sha256sum -c checksums.txt --ignore-missing
```

The `--ignore-missing` flag checks only the assets you actually downloaded. If
you prefer the per-asset `.sha256` file, it works too; the signed `checksums.txt`
is the stronger check.

## AppImage

No root, no installation, no trace in the system:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

If FUSE 2 is missing (common on newer Ubuntu), install `libfuse2` /
`libfuse2t64`, or run without FUSE:

```bash
./Velo-x86_64.AppImage --appimage-extract-and-run
```

To add it to the application menu, install it for your user:

```bash
curl -fLO https://raw.githubusercontent.com/h73212653-code/Velo/main/scripts/install.sh
bash install.sh ./Velo-x86_64.AppImage
```

`install.sh` copies the image to `~/.local/share/velo`, creates a `velo` command
in `~/.local/bin`, and installs the icon and desktop entry.

**Sandbox note:** a mounted AppImage cannot use the setuid sandbox helper. It
relies on unprivileged user namespaces. If your system blocks them, use the
`.deb`/`.rpm`, or read [sandbox.md](sandbox.md) before reaching for
`--no-sandbox`.

## Debian and Ubuntu (`.deb`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb.sha256
sha256sum -c velo_amd64.deb.sha256
sudo apt install ./velo_amd64.deb
velo
```

`apt` pulls the runtime dependencies; `dpkg -i` works too, but you then have to
run `apt-get -f install` yourself. The package installs:

- `/opt/velo/` — the browser and its runtime;
- `/usr/bin/velo` — a small wrapper;
- `/usr/share/applications/velo.desktop`, seven icon sizes and the AppStream
  metainfo;
- the licenses under `/usr/share/doc/velo` and `/usr/share/licenses/velo`.

Check the installation:

```bash
dpkg -s velo | grep '^Status:'
dpkg -V velo                                  # no output means every file matches
desktop-file-validate /usr/share/applications/velo.desktop
stat -c '%a %U:%G' /opt/velo/chrome-sandbox   # 4755 root:root
```

Ubuntu 24.04 renamed some libraries to `t64` variants (`libasound2t64`,
`libcups2t64`, …). They still provide the classic names, so the same `.deb`
resolves on Debian 12, Ubuntu 22.04 and Ubuntu 24.04.

## Fedora, RHEL and openSUSE (`.rpm`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm.sha256
sha256sum -c velo_x86_64.rpm.sha256
sudo dnf install ./velo_x86_64.rpm
velo
```

On openSUSE, use `sudo zypper install ./velo_x86_64.rpm`. Fedora 43 is the
distribution the RPM is tested on; the requirements are sonames
(`libnss3.so()(64bit)`, `libgbm.so.1()(64bit)`, …), so each distribution resolves
them from its own package set.

Check the installation:

```bash
rpm -q velo
rpm -V velo                                   # no output means every file matches
desktop-file-validate /usr/share/applications/velo.desktop
stat -c '%a %U:%G' /opt/velo/chrome-sandbox   # 4755 root:root
```

## Updates

Velo does not auto-update and is not in a distribution repository yet. Download
the new asset and install it over the old one. The profile in `~/.config/Velo`
survives.

```bash
# .deb
sudo apt install ./velo_amd64.deb

# .rpm
sudo dnf upgrade ./velo_x86_64.rpm

# AppImage
# replace the file, or re-run install.sh
```

The policy and the response targets are in [maintenance.md](maintenance.md).

## Removal

```bash
# AppImage installed with install.sh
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

## Related

- [Sandbox by format](sandbox.md)
- [Security](security.md)
- [Troubleshooting the build](build.md#troubleshooting)
