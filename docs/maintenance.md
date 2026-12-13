# Maintenance policy

Velo ships Chromium. A browser that does not follow upstream security fixes is
not a browser you should use, so this page states what the project actually does,
what it aims for, and what it does not promise.

## Current status

- Velo is built **locally by the maintainer**. GitHub Actions validates the
  packaging and the supporting checks; it does not currently produce the
  production Chromium build. See [Build](build.md#ci-and-runners).
- Releases are **manual**. Velo has no auto-updater and is not in a distribution
  repository yet. Until it is, installing a new release means downloading the
  new file.
- The only supported version is the **latest release**. Older releases are not
  patched separately.

## Upstream tracking

Velo is an overlay, not a fork of the engine. The exact base is
[`config/brave-core.ref`](../config/brave-core.ref), one `brave-core` commit
(Brave `1.103.27` / Chromium `160.1.103.0` for 1.0.0). Security fixes arrive by
moving that pin to a newer stable Brave/Chromium and rebuilding.

The project follows Brave's stable channel and Chromium's stable security
releases. Beta, dev and canary channels are not tracked for releases.

## Response targets

These are targets, measured in calendar days from the publication of the
upstream fix. They are not contractual guarantees.

| Situation | Target |
| :--- | ---: |
| Upstream stable release contains a security fix | **14 days** |
| A vulnerability is known to be exploited in the wild | **7 days** |

If a target is missed, the delay is stated in the release notes, together with
what is still missing. Silent delays are not acceptable.

## What is recorded for every bump

The useful maintenance metric is the cost of publishing one release, not the
cost of an individual patch: a branding patch and a UI patch are not comparable.

For each `brave-core` bump, record:

| Metric | Meaning |
| :--- | :--- |
| Hours | Total time spent on the bump, from starting to a published release |
| Failed patches | Patches whose upstream snippet no longer matched |
| Affected files | Velo files that upstream also changed in that bump |
| Manual patch edits | Patches that needed more than a mechanical update |
| Publication time | Days from the upstream stable release to Velo's release |

The log is kept in [`docs/maintenance-log.md`](maintenance-log.md). Version 1.0.0
is the initial release, not a bump, so the first row will be the next base
update. Numbers are filled in after the release, never before.

## Release procedure

1. Read the upstream release notes and pick the new stable `brave-core` commit.
2. Update `config/brave-core.ref` and `config/velo.version`.
3. Run `python3 scripts/check-patches.py --replay --verbose`. Fix every patch
   that no longer applies; remove patches that no longer earn their cost.
4. Build with `./scripts/build-local.sh`.
5. Run `./scripts/smoke-test.sh` against the built binary.
6. Package with `./scripts/package-linux.sh`; compare the two payloads with
   `python3 scripts/compare-payloads.py`.
7. Run the release gates in [release-gates.md](release-gates.md).
8. Publish the assets, then run the **Verify released assets** workflow so the
   files users download are installed and tested by Debian and Fedora.
9. Fill in the maintenance log row and write the release notes.

## Runners and untrusted code

Two environments, deliberately separate:

- **GitHub-hosted runners**: pull requests, script tests, patch checks, `--fake`
  packages, light validation. No long-lived secrets.
- **A machine with enough disk and RAM**: `workflow_dispatch` and protected tags
  only. A full Chromium checkout is roughly 100 GB before it is built; the
  stock hosted runner has about 14 GB free. Self-hosted runners must never run
  pull-request code from forks: that is arbitrary code with access to the
  machine and its network. See [Build](build.md#ci-and-runners).

## Deliberately not planned

- A Velo updater for Linux. Package managers and Flatpak already solve this.
- APT/DNF repositories before signed metadata (`InRelease`, `repomd.xml`) can be
  maintained on a stable URL. AUR and Flatpak come first.
- Windows before Linux releases are routine. A second full pipeline, installer
  and code-signing certificate are not worth it while the Linux process is still
  manual.
- Promising a patch SLA. The targets above are goals; the honest statement is
  "latest release only, updates are manual".

## Related

- [Release gates](release-gates.md)
- [Sandbox by format](sandbox.md)
- [Roadmap](roadmap.md)
- [`SECURITY.md`](../SECURITY.md)
