# Roadmap

Velo is one browser with a deliberately short list of features. This page says
what the next releases are for, what "done" means for each item, and what is not
planned — so a release can be checked against a promise instead of a mood.

Nothing here is marked done until it is published in a release and the check that
proves it runs in CI.

Each open item is a GitHub issue, numbered where it appears below, so the plan and
the work queue are the same list.

## Where 1.0.0 stands

| Area | State | Checked by |
| :--- | :--- | :--- |
| Engine | Brave 1.103.27 / Chromium 160.1.103.0, pinned in `config/brave-core.ref` | `scripts/check-patches.py --replay` |
| Ad blocking | Shields with bundled EasyList, EasyPrivacy, uBlock and Brave Unbreak | `scripts/smoke-test.sh` (3/3 ad URLs blocked) |
| Privacy | No telemetry, no wallet, no rewards, no ads, no AI, no news — compiled out | `scripts/apply-velo.py` patch set, audited in the release notes |
| Profile | `~/.config/Velo/`, isolated from Brave and Chrome | first run, `userContent.css` reload |
| Packages | AppImage, `.deb`, `.rpm` from one tree | dpkg/apt on Debian 12, rpm/dnf on Fedora 43, payload comparison |
| Security | Chromium sandbox, `velo_sandbox` at 4755 | `dpkg -V`, `rpm -V` in CI |
| Updates | **Manual.** No updater, no signing infrastructure | — |
| Benchmarks | `scripts/bench-ram.sh` exists | **No published numbers yet** |
| Platforms | Linux x86_64 only | — |

The two rows with a dash are the two biggest gaps, and they are the reason for
release 1.1 and 1.2 below.

## 1.1 — Make installing and verifying boring

**Goal:** a new user installs with one command, and the file they get can be
checked without trusting a screenshot.

- **Trim the locale payload** (#1). `locales/` is roughly 190 MB of the ~810 MB
  installed tree. Ship the languages that a build declares in `config/locales`
  (start with `en`, `es`, `pt_BR`, `fr`, `de`, `it`) and document that more can be
  added. *Done when* `du -sh` on the staged tree shows the smaller size and the
  smoke test still passes.
- **Sign the artifacts** (#2). A detached signature (minisign or GPG) next to each
  `.sha256`, with the public key in the repository and the verification command in
  the README. *Done when* a fresh clone can verify a downloaded release with the
  documented command.
- **AUR `velo-bin`** (#3). The build machine is Arch; this is the shortest path to
  `yay -S velo-bin`. *Done when* the PKGBUILD builds from a release asset in a
  clean chroot (`makepkg --syncdeps` in a container).
- **Flatpak** (#4). Gives a repository and updates managed by the runtime. *Done when*
  `flatpak install` from a local remote runs the browser with Shields working.
- **State the update promise** (#5). In the README: how a release happens, how often
  the pin is expected to move, and what a user must do. *Done when* the README
  says it and `SECURITY.md` links to it.

## 1.2 — Prove the "light" claim

**Goal:** every performance claim is a number someone else can reproduce.

- **Published benchmarks** (#6). Run `scripts/bench-ram.sh` on stated hardware against
  Brave and Chromium, with versions, kernel, compositor and method recorded in
  `docs/benchmarks.md`. *Done when* the table has real numbers and the README links
  to it, with the sample-count and variance shown.
- **Startup and idle CPU.** Same treatment: `--runs`, median, and the machine
  named. *Done when* a reader can rerun the exact command.
- **Regression guard** (#7). A CI job that fails if the packaged size or the number of
  runtime libraries grows without the change saying so. *Done when* the check can
  be broken on purpose and fails.

No protection is traded for a number. Site isolation, the sandbox and Shields stay
on in every measurement.

## 1.3 — Make contributing ordinary

- `CHANGELOG.md`, generated from release notes, newest first (#8).
- Pull-request template with the checklist CI already enforces (#9).
- GitHub Discussions on, and issue templates that ask for `velo --version`,
  compositor and the last `rpm -K` / `dpkg -V` output.
- `docs/installation.md` and `docs/privacy.md` (what Velo connects to, and when) (#10).

## Deliberately not planned

- **A fork of the Chromium UI.** Themes, animations and a new tab page would each
  be a patch that has to be re-earned on every Chromium bump. Velo uses the
  settings Chromium already provides.
- **Windows before updates and signing.** A Windows build is a second full
  pipeline plus a code-signing certificate. An unsigned browser that cannot update
  is worse than no Windows build. It is tracked as #11, ordered after 1.1 and 1.2
  on purpose.
- **Removing Chromium protections for benchmark wins.** The plan is fewer
  services, not a weaker sandbox.
- **Reorganising the repository for its own sake.** `scripts/`, `config/` and
  `patches/` are wired into `apply-velo.py`, `check-patches.py` and CI; moving
  them buys nothing a user can see.

## How an item gets closed

1. The change lands on `main` with the test that proves it.
2. CI runs that test on the package or binary that will be published.
3. The release notes say what changed and how it was checked.
4. Only then does this file move the row.
