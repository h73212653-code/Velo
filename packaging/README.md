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

## Flatpak

Status: **built, installed from a local remote, probed and sandbox-verified; not
submitted to Flathub yet.**

- App ID `io.github.h73212653_code.Velo`, base `org.chromium.Chromium.BaseApp`
  25.08 — the same base upstream Chromium and Brave use on Flathub, which is
  where `cobalt` (the shared Chromium launcher) and the portal helpers come
  from. `zypak` v2025.09 is pinned by commit and built with plain `make`: its
  `configure` script is a no-op and there is no meson file.
- The payload is the published `velo_amd64.deb`, pinned by SHA-256, unpacked
  with `ar` + `tar` (no dpkg needed) into **`/app/velo`**, the layout the
  Chromium BaseApp expects. It must not go to `/app/extra`: that is where
  flatpak mounts extension directories, and content installed there is not what
  the running app sees.
- `cobalt.ini` sets `ExposePids=required`, like Brave, so the package fails
  instead of silently degrading on a host without unprivileged user
  namespaces. The file is parsed by GLib's keyfile reader, which does not
  accept `;` comments — only bare lines.
- The Flatpak sandbox replaces Chromium's setuid one, and that is checked, not
  assumed: `build.sh` starts the installed app headless and requires a
  `zypak-helper child` bubblewrap, `Seccomp: 2` and `CapEff: 0` on the browser
  child.
- Permissions are deliberately narrow: no home access — only `xdg-download` —
  plus network, IPC, dri, pulseaudio, cups, wayland with X11 fallback, and six
  D-Bus names. The profile lives in `~/.var/app/io.github.h73212653_code.Velo`.
  Like the `.deb`, it ships no Widevine.
- `build.sh` builds with `flatpak-builder` (or `org.flatpak.Builder`), exports
  to `dist/flatpak/repo`, adds it as the **unsigned** local remote `velo-local`
  (a directory repo has no summary signature, so the remote needs
  `--no-gpg-verify`), installs from it with `--user`, prints the version from
  inside the sandbox, runs the ad-block probe against it and checks the sandbox.

Verified locally on 2026-12-14 with the exported build of the 1.0.0 asset:

- `flatpak info` reports version `1.0.0`; inside the sandbox,
  `velo --version` prints `160.1.103.0`.
- `scripts/smoke-test.sh` against the installed sandbox: 3/3 ad URLs blocked.
- Sandbox check passed on repeated launches: nested bubblewrap present,
  `Seccomp=2`, `CapEff=0000000000000000`, `exe: /app/velo/velo`.
- `appstreamcli compose` accepted the metainfo and desktop entry during the
  finish stage (7 icon sizes, screenshot, `<release version="1.0.0">`).

```bash
./packaging/flatpak/build.sh              # build, install from local remote, probe
flatpak run io.github.h73212653_code.Velo  # the browser, sandboxed
```

Known flakes: the 1.0.0 binary carries fatal DCHECKs
([#13](https://github.com/h73212653-code/Velo/issues/13)); one launch in about
six aborts in `thread_restrictions.cc` on the power-monitor D-Bus path, so the
sandbox check retries four launches before declaring a failure.

CI (`flatpak.yml`) runs the same script on `ubuntu-24.04` (flatpak 1.14, which
is new enough for zypak's expose-pids strategy) with one addition: a GitHub
runner has no session bus and no portal, and `cobalt` refuses to exec the
browser before the `version` and `supports` properties of
`org.freedesktop.portal.Flatpak` answer on one — that name belongs to
`flatpak-portal`, which flatpak registers as an on-demand D-Bus service, and on
an empty private bus nothing ever requests it. `packaging/flatpak/ci-session.sh`
fabricates the missing desktop session (xvfb for the display,
`dbus-run-session` for a private session bus, `flatpak-portal` and
`xdg-desktop-portal` started by hand — the binaries are not on Ubuntu's PATH,
so they are found by path) and then gates on the same two portal properties
cobalt reads, so a broken sandbox capability fails with a number instead of a
hang. The job is green on `b189033`
([run 49412259455](https://github.com/h73212653-code/Velo/actions/runs/49412259455)):
build, local remote, `--user` install, file audit, version, ad-block probe 3/3
inside the sandbox, sandbox audit, `flatpak update` from the same remote, and
uninstall.

Flathub submission is the remaining step: a `flathub` pull request with this
directory. The runtime pin is settled — Flathub publishes
`org.chromium.Chromium.BaseApp` 25.08 (and 26.08), so the branch tested here is
a branch Flathub actually ships. The screenshot URL in the metainfo must be
stable. Only after Flathub accepts should `docs/installation.md` and the README
list Flatpak as an installation method.
