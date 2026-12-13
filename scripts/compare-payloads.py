#!/usr/bin/env python3
"""Prove that the .deb and the .rpm carry the same payload, member by member.

One staged tree feeds both containers, and the claim is that a Debian user and a
Fedora user get the same browser. This reads the claim out of two finished files
instead of trusting the script that wrote them: the .deb's data.tar.xz through
tarfile, and the .rpm's payload through scripts/rpm-dump.py - this repo's own rpm
reader - and the matching decompressor. Paths, types, modes, owners, sizes and the
SHA-256 of every file's bytes, and of every symlink's target, have to agree.

The manifest is compared straight out of the archives rather than out of extracted
trees, because bsdtar running as an ordinary user drops the setuid bit when it
extracts: the bit has to be checked where it is recorded.

Usage: compare-payloads.py [deb rpm]   (default: dist/velo_amd64.deb and
                                          dist/velo_x86_64.rpm of this checkout)
"""

import gzip
import hashlib
import importlib.util
import lzma
import pathlib
import subprocess
import sys
import tarfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
_reader = importlib.util.spec_from_file_location("rpm_dump", ROOT / "scripts" / "rpm-dump.py")
rpm_dump = importlib.util.module_from_spec(_reader)
_reader.loader.exec_module(rpm_dump)

WORK = pathlib.Path("/tmp/opencode/payload-compare") if pathlib.Path("/tmp/opencode").is_dir() \
    else ROOT / "dist" / "payload-compare"
DECOMPRESSORS = {"gzip": gzip.decompress, "xz": lzma.decompress}
MUST_BE_PRESENT = (
    "opt/velo/velo", "opt/velo/chrome-sandbox", "usr/bin/velo",
    "usr/share/applications/velo.desktop", "usr/share/metainfo/velo.appdata.xml",
    "usr/share/doc/velo/copyright", "usr/share/licenses/velo/LICENSE",
    "opt/velo/velo-filter-lists/easylist.txt",
)


def record(name: str, kind: str, mode: int, uid: int, gid: int, size: int, body: bytes) -> tuple:
    # A symlink's size is its own field in neither format: dpkg's tar writes 0 and
    # puts the target in the linkname field, while rpm's cpio writes the target as
    # the record body and counts it. Both are correct, so the size compared here is
    # the target's length, which is what both of them mean.
    if kind == "l":
        size = len(body)
    return (name, kind, f"{mode & 0o7777:04o}", uid, gid, size,
            hashlib.sha256(body).hexdigest())


def deb_members(path: pathlib.Path) -> list[tuple]:
    """The data archive of a .deb, one record per member."""
    WORK.mkdir(parents=True, exist_ok=True)
    # bsdtar wants -C before -x, and the member is re-extracted every run: a cached
    # copy of a superseded .deb would quietly compare the wrong bytes.
    subprocess.run(["bsdtar", "-C", str(WORK), "-xf", str(path), "data.tar.xz"], check=True)
    out = []
    with tarfile.open(WORK / "data.tar.xz", "r:xz") as tar:
        for member in tar:
            if member.issym():
                kind, body = "l", member.linkname.encode("utf-8")
            elif member.isdir():
                kind, body = "d", b""
            elif member.isreg():
                handle = tar.extractfile(member)
                kind, body = "f", handle.read() if handle else b""
            else:
                kind, body = member.type, b""
            out.append(record(member.name, kind, member.mode, member.uid, member.gid,
                              member.size, body))
    return out


def cpio_members(raw: bytes) -> list[tuple]:
    """A cpio "newc" archive, one record per member, stopped at its trailer.

    110 bytes of ASCII hex header (inode, mode, uid, gid, links, mtime, size, the
    two device pairs, the name length and the header checksum), then the name with
    its terminating NUL, padding to a multiple of four, the bytes, padding again.
    The archive ends with a member named TRAILER!!!.
    """
    out, offset = [], 0
    while True:
        if raw[offset:offset + 6] != b"070701":
            raise SystemExit(f"[fail] no cpio header at {offset} of the payload")
        fields = [int(raw[offset + 6 + 8 * i:offset + 14 + 8 * i], 16) for i in range(13)]
        mode, uid, gid, size, namesize = fields[1], fields[2], fields[3], fields[6], fields[11]
        offset += 110
        name = raw[offset:offset + namesize].rstrip(b"\0").decode("utf-8", "surrogateescape")
        offset += namesize
        offset = (offset + 3) & ~3
        if name == "TRAILER!!!":
            return out
        body = raw[offset:offset + size]
        offset += size
        offset = (offset + 3) & ~3
        kind = {0o100000: "f", 0o40000: "d", 0o120000: "l"}.get(mode & 0o170000, "?")
        out.append(record(name, kind, mode, uid, gid, size, body))


def rpm_payload(path: pathlib.Path) -> bytes:
    """The payload of an .rpm, uncompressed, read by this repo's own rpm reader."""
    _signature, header, payload = rpm_dump.read(path)
    form, compressor = header.text(1124) or "xz", header.text(1125) or "xz"
    if form != "cpio":
        raise SystemExit(f"[fail] this script only knows cpio payloads, not {form}")
    if compressor not in DECOMPRESSORS:
        raise SystemExit(f"[fail] no decompressor here for a {compressor} payload")
    return DECOMPRESSORS[compressor](payload)


def main() -> int:
    args = sys.argv[1:]
    if not args:
        defaults = [ROOT / "dist" / "velo_amd64.deb", ROOT / "dist" / "velo_x86_64.rpm"]
        args = [str(path) for path in defaults if path.exists()]
    if len(args) < 2:
        raise SystemExit("usage: compare-payloads.py [deb rpm]")
    deb, rpm = (pathlib.Path(a) for a in args[:2])
    left = sorted(deb_members(deb))
    right = sorted(cpio_members(rpm_payload(rpm)))
    # Files and symlinks are the product, so they have to be identical. Directories
    # are the two formats' own business: dpkg's tar carries every parent directory
    # and dpkg merges that ownership with everyone else's, while rpm omits the
    # directories another package owns and makes them itself at install time. The
    # rule this enforces is that rpm's set is a subset of dpkg's and that any
    # directory both carry has the same mode.
    payload_left = [m for m in left if m[1] in "fl"]
    payload_right = [m for m in right if m[1] in "fl"]
    dirs_left = {m[0]: m[2] for m in left if m[1] == "d"}
    dirs_right = {m[0]: m[2] for m in right if m[1] == "d"}
    extra_deb = sorted(set(dirs_left) - set(dirs_right))
    missing_deb = sorted(set(dirs_right) - set(dirs_left))
    mode_clash = sorted(path for path, mode in dirs_right.items()
                        if path in dirs_left and dirs_left[path] != mode)
    print(f"[info] .deb {len(left)} members, .rpm {len(right)}: "
          f"{len(payload_left)} files and symlinks in the .deb, {len(payload_right)} in the .rpm; "
          f"{len(dirs_left)} directories in the .deb, {len(dirs_right)} in the .rpm "
          f"(the .deb also lists the {len(extra_deb)} parent directories rpm makes itself)")

    for want in MUST_BE_PRESENT:
        for listing, container in ((payload_left, "deb"), (payload_right, "rpm")):
            if not any(m[0].lstrip("./") == want for m in listing):
                print(f"[fail] the .{container} carries no {want}")
                return 1
    sandbox = [m[2] for m in payload_left + payload_right
               if m[0].endswith("/chrome-sandbox") and m[1] == "f"]
    if sandbox != ["4755", "4755"]:
        print(f"[fail] /opt/velo/chrome-sandbox modes {sandbox}, want 4755 in both containers")
        return 1
    if missing_deb or mode_clash:
        for path in missing_deb[:20]:
            print(f"  a directory the .rpm carries and the .deb does not: {path}")
        for path in mode_clash[:20]:
            print(f"  {path}: mode {dirs_left[path]} in the .deb, {dirs_right[path]} in the .rpm")
        print("[fail] the two containers disagree about directories")
        return 1
    only_left = sorted({m[0] for m in payload_left} - {m[0] for m in payload_right})
    only_right = sorted({m[0] for m in payload_right} - {m[0] for m in payload_left})
    for path in only_left[:20]:
        print(f"  only in the .deb: {path}")
    for path in only_right[:20]:
        print(f"  only in the .rpm: {path}")
    if only_left or only_right or len(payload_left) != len(payload_right):
        print(f"[fail] {len(payload_left)} payload members in the .deb, "
              f"{len(payload_right)} in the .rpm")
        return 1

    differences = [f"  {a}" for a, b in zip(payload_left, payload_right) if a != b]
    if differences:
        print("[fail] the two payloads disagree:")
        print("\n".join(differences[:40]))
        return 1
    print(f"[ok] the same {len(payload_left)} files and symlinks in both containers: "
          "paths, types, modes, owners, sizes and SHA-256 all match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
