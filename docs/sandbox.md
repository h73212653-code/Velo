# Sandbox by format

Velo uses Chromium's own sandbox. What that means depends on how the browser was
installed, because the AppImage and the packages are not the same environment.

## The two mechanisms

Chromium prefers the **unprivileged user-namespace sandbox**. If the kernel (or
an LSM policy) does not allow unprivileged user namespaces, it falls back to a
**setuid helper** named `chrome-sandbox`, installed root-owned with mode `4755`
next to the browser binary.

The order matters: a working namespace sandbox is used first. The helper is the
fallback for systems that restrict namespaces, such as Ubuntu 23.10+ with the
AppArmor restriction on unconfined binaries.

## Matrix

| Format | Namespace sandbox | Setuid helper | Result |
| :--- | :--- | :--- | :--- |
| `.deb` / `.rpm` | Yes, when the kernel allows it | `/opt/velo/chrome-sandbox`, `4755 root` | Both mechanisms available. The browser starts on distributions with or without unprivileged user namespaces. |
| AppImage | Yes, when the kernel allows it | **No** | A mounted AppImage cannot honour the setuid bit, so there is no fallback. On systems that block unprivileged user namespaces, the AppImage cannot start a sandboxed browser. |
| Flatpak | **Replaced by the Flatpak sandbox** | **No, by design** | Chromium's sandbox is redirected into a nested `bubblewrap` by zypak, so no setuid helper is used or needed. See [packaging/README.md](../packaging/README.md#flatpak) and [#4](https://github.com/h73212653-code/Velo/issues/4). |

### Why the helper is called `chrome-sandbox`

The build output is called `velo_sandbox`, so two browsers cannot overwrite each
other's helper in a shared build tree. Chromium, however, looks for the literal
name `chrome-sandbox` in the directory of the executable. The packages therefore
install the helper under that name. Shipping only `velo_sandbox` would leave a
setuid file that nobody opens, and the only working sandbox would be user
namespaces.

The packages' post-install script re-applies `root:root` and `4755`, so a package
manager that drops the bit during unpacking still ends up with a working helper.

### The root wrapper

`/usr/bin/velo` is a small POSIX wrapper. When the caller is real root (a
container, a chroot, a CI job), it adds `--no-sandbox`: Chromium refuses to start
as root with the sandbox enabled, and the setuid helper cannot drop privileges
when it is already root. This is a deliberate container/CI path, not a normal
desktop path. Do not run a desktop session as root.

## Verifying it

After installing the `.deb` or `.rpm`:

```bash
stat -c '%a %U:%G' /opt/velo/chrome-sandbox   # 4755 root:root
/usr/bin/velo --version
```

With the browser running, `chrome://sandbox` reports which mechanism is active.
At the kernel level, a sandboxed renderer has `Seccomp: 2` in
`/proc/<pid>/status`, and its namespace IDs differ from the browser process.

The release workflow checks the helper's mode and owner on both distributions,
then runs the ad-block probe. The probe is about filter lists, not about the
sandbox; it runs as root in the container, so the wrapper's `--no-sandbox` path
is used.

## Known limitation

The AppImage has no setuid fallback. On a system that blocks unprivileged user
namespaces, use the `.deb`/`.rpm`, or run the AppImage with
`--no-sandbox` **only if you understand that you are disabling the process
sandbox**. A future release may add a wrapper that detects the situation and
explains it instead of failing with Chromium's generic message; that is tracked
in [#12](https://github.com/h73212653-code/Velo/issues/12).

## Related

- [Maintenance policy](maintenance.md)
- [Release gates](release-gates.md)
- [Privacy](privacy.md)
