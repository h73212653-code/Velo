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

Every asset has a `.sha256` next to it, and `checksums.txt` is signed **keyless
with Sigstore**. The signature is made by the `sign-release` workflow with its
GitHub OIDC identity; there is no private key in the repository. The
`checksums.txt.bundle` asset contains the signature, certificate and
transparency-log proof.

Install [cosign](https://github.com/sigstore/cosign/releases) and verify before
running:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt.bundle
cosign verify-blob \
  --bundle checksums.txt.bundle \
  --certificate-identity-regexp '^https://github\.com/h73212653-code/Velo/\.github/workflows/sign-release\.yml@refs/(heads/main|tags/v[0-9]+\.[0-9]+\.[0-9]+)$' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  checksums.txt
```

Then check the asset you downloaded against the signed checksums:

```bash
sha256sum -c checksums.txt --ignore-missing
```

1.0.0 was signed from `main` before the workflow existed on the tag. Later
releases are signed from their tag, so the certificate names
`refs/tags/vX.Y.Z`. The regexp accepts both forms.

The signature proves that the checksums were signed by the release workflow in
this repository and that the assets match those checksums. It does **not** prove
that the binary was built from the public source: build provenance is a separate
claim and is not made yet. If a release page were compromised, an attacker could
not silently replace an asset without also invalidating this signature.

## Updates

Velo does not auto-update. Running an old browser is a security decision, so the
project says it plainly: install new releases by hand until a repository or
Flatpak remote exists. See [maintenance.md](maintenance.md).

## Related

- [Release gates](release-gates.md)
- [Privacy](privacy.md)
- [Roadmap](roadmap.md)
