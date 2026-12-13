# Contributing to Velo

Thanks for taking a look. Velo is intentionally small: the goal is to keep
Chromium and Brave Shields and remove everything else. Please keep that in mind
before opening a pull request.

## Good contributions

- Bug reports with the exact version, distro, desktop (Wayland/X11), and steps to
  reproduce.
- Build fixes for a pinned `brave-core` commit.
- Packaging: AUR, Flatpak, distro packages, desktop integration.
- Documentation, translations, `userContent.css` examples.
- Small patches that reduce memory use, startup time, or background work.
- Security fixes (please read [SECURITY.md](SECURITY.md) first).

## Out of scope

- Adding crypto, wallets, BAT, ads, AI assistants, VPN, Tor, news feeds, playlists,
  telemetry or accounts.
- Replacing Brave Shields with a different blocker. Velo's value is that it uses
  the same `adblock-rust` engine as Brave.
- Large UI redesigns. This is a browser, not a desktop environment.
- Adding a new runtime dependency unless it is unavoidable.

## Building and testing

See the [build guide](docs/build.md). In short:

```bash
./scripts/init.sh
./scripts/build-local.sh
./scripts/package-appimage.sh
```

Before sending a patch:

1. Build a Release binary.
2. Run `./scripts/smoke-test.sh` (no display needed): it loads a probe page headlessly
   and fails if the adblock engine does not block three known third-party ad URLs.
3. Open a few real sites (news, video, a site with a login) and check that Shields
   still blocks and that pages render.
4. Run `./scripts/bench-ram.sh --runs 1 --tabs 2 -- Velo=src/out/Release/velo` if
   your change could affect memory or process count.
5. If you changed `userContent.css`, test with and without the file present.

### Patches

Every C++ change lives in `scripts/apply-velo.py` rather than in a branch of
`brave-core`: a patch is an exact upstream snippet plus its Velo replacement, so a
fresh checkout reproduces the build. After a `brave-core` bump, fix the snippet
instead of editing the checkout by hand, and run
`./scripts/apply-velo.py --dry-run` to confirm the patches still match.

### Filter lists

`resources/filter-lists/` holds the copies of EasyList, EasyPrivacy, uBlock filters
and Brave Unbreak that a new profile starts from. Refresh them with
`./scripts/fetch-filter-lists.sh` before packing a release and update the version
table in `resources/filter-lists/README.md` in the same commit. The seeded
subscription URLs and the bundled file names live in `VELO_ADBLOCK_PATCHES`
(`scripts/apply-velo.py`) and must match `scripts/fetch-filter-lists.sh`.

## Pull requests

- Keep the diff focused. Separate "fix" and "refactor" commits.
- Explain *why* in the description, not only *what*.
- Update the README or the relevant page in `docs/` if user-facing behaviour
  changes.
- Do not bump the pinned `brave-core` commit and add features in the same PR.

## Commit messages

Short imperative subject, then a body if needed:

```
Fix containers build when enable_containers = false

The browser_navigator include is guarded by the feature flag, but
brave_tab.cc was not. Matches the upstream guard.
```

## License

By contributing you agree that your changes are licensed under the Mozilla Public
License 2.0, the same license as the rest of this overlay.
