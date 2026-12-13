# Security

## Supported versions

Only the **latest release** is supported. Velo follows Chromium's stable channel;
older releases do not receive separate patches. See the
[maintenance policy](maintenance.md) for the response targets.

## Reporting a vulnerability

Do not open a public issue. Use GitHub Security Advisories:
**Security → Advisories → Report a vulnerability** in this repository. The
Spanish-language policy is in [`SECURITY.md`](../SECURITY.md); the process is the
same.

For vulnerabilities in Chromium or Brave Shields, the fix comes from upstream
when the base is updated. Report them to the upstream project as well when the
issue is not specific to Velo's overlay.

## Sandbox

Velo uses Chromium's sandbox. The `.deb` and `.rpm` install a setuid
`chrome-sandbox` helper as a fallback for systems that block unprivileged user
namespaces; the AppImage relies on user namespaces only. The details, including
the AppImage limitation, are in [sandbox.md](sandbox.md).

## Downloads

Every asset has a `.sha256` next to it. Verify before running:

```bash
sha256sum -c velo_amd64.deb.sha256
```

The checksums prove integrity, not authorship. The packages are **not signed**
yet, so a compromised release page could replace both the file and its checksum.
Cryptographic signatures are tracked in
[#2](https://github.com/h73212653-code/Velo/issues/2). Until they exist, build
from source or use a distribution that carries its own signature if that matters
to you.

## Updates

Velo does not auto-update. Running an old browser is a security decision, so the
project says it plainly: install new releases by hand until a repository or
Flatpak remote exists. See [maintenance.md](maintenance.md).

## Related

- [Release gates](release-gates.md)
- [Privacy](privacy.md)
- [Roadmap](roadmap.md)
