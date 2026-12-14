# Packaging

Recipes for distribution channels that wrap the published release assets. They
do not replace the release workflow: every version here must download the asset
from a published tag and pin its checksum.

## AUR: `velo-browser-bin`

Status: **built, installed, probed and removed in CI; not submitted to the AUR
yet.**

- The AUR name `velo-bin` is already taken by an unrelated MIT-licensed desktop
  email client, so the package is `velo-browser-bin` and declares
  `provides=('velo-browser')`.
- `PKGBUILD` extracts the published AppImage at package time into
  `/opt/velo-browser-bin/`, installs `/usr/bin/velo-browser`, the icon, a desktop
  entry and the MPL-2.0 license. It does not compile anything; `options=(!strip)`
  keeps the binary byte-identical to the signed release asset.
- The AppImage ships no setuid `chrome-sandbox`, so the package uses the
  unprivileged user-namespace sandbox, like the AppImage. Enable
  `kernel.unprivileged_userns_clone` if your system restricts namespaces.
- `depends` was checked against `pacman -Qoq` for every shared library the binary
  links to on Arch, plus `gtk3` for dialogs and `xdg-utils` as an optdepend.

Build locally (the release assets are downloaded into `$SRCDEST`):

```bash
cd packaging/aur/velo-browser-bin
makepkg --printsrcinfo > .SRCINFO
makepkg -f
```

Checks run on the 1.0.0 build:

- `sha256sums` match the published AppImage and the tag's `LICENSE`.
- The packaged `/opt/velo-browser-bin/velo` has the same SHA-256 as the payload
  inside the published AppImage and `.deb` (`e513913a…`), the bundled filter
  lists are present, `velo --version` prints `160.1.103.0`, and
  `desktop-file-validate` accepts the desktop entry.
- [`aur.yml`](../.github/workflows/aur.yml) repeats the build as an
  unprivileged user in a clean `archlinux:base-devel` container, compares the
  packaged binary with the AppImage payload, installs it with `pacman -U`, runs
  `desktop-file-validate` and `scripts/smoke-test.sh` against
  `/usr/bin/velo-browser`, then removes it and checks that nothing is left.
  Run [49335505733](https://github.com/h73212653-code/Velo/actions/runs/49335505733)
  is green.
- Not covered: `devtools`' `makechrootpkg` specifically, and a real install on a
  non-container Arch desktop. The remaining step is the AUR submission itself.

Publishing needs an AUR account with the SSH key registered in its profile:

```bash
git clone ssh://aur@aur.archlinux.org/velo-browser-bin.git
cp packaging/aur/velo-browser-bin/{PKGBUILD,.SRCINFO} velo-browser-bin/
cd velo-browser-bin && git add PKGBUILD .SRCINFO && git commit -m "velo-browser-bin 1.0.0"
git push
```

Only after the package is in the AUR and installs from there should
`docs/installation.md` and the README list it as an installation method.
