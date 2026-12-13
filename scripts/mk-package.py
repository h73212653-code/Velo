#!/usr/bin/env python3
"""Write Velo's .deb and .rpm packages using only the Python standard library.

Velo is packaged on whichever machine made the release, which is often an Arch
box with neither dpkg nor rpm installed. Both formats are simple enough to write
by hand, so this script does exactly that:

  .deb  an "ar" archive of debian-binary + control.tar.xz + data.tar.xz
  .rpm  the legacy lead, a signature header, the main header and an xz cpio payload

Nothing about the payload is guessed: the file list, modes (including the setuid
bit on velo_sandbox), sizes and SHA-256 digests come from the staged tree, and the
dependency lists come from config/runtime-libs, which CI compares with the real
DT_NEEDED of the built binary.

CI is what proves the output is correct, using the real tools:

  dpkg-deb -I/-c, dpkg -i, dpkg -V, dpkg -r        Debian and Ubuntu
  rpm -qp, rpm2cpio | cpio -t, dnf install, rpm -V Fedora

Before any of that, scripts/rpm-dump.py reads the .rpm back with the same rules
rpm's lib/hdrblob.c uses - region lengths, the region tag at both ends of every
region, tag alignment, and the digests against the bytes - so a container that
rpm would reject is caught by a reader written for this repo, on this machine, and
rpm's own error message ("not an rpm package") is never the first you hear of it.

Usage:
  scripts/mk-package.py --format deb --root dist/pkgroot --out dist/velo_1.0.0_amd64.deb
  scripts/mk-package.py --format rpm --root dist/pkgroot --out dist/velo-1.0.0-1.x86_64.rpm

Set SOURCE_DATE_EPOCH for byte-for-byte reproducible packages.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import lzma
import os
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

NAME = "velo"
HOMEPAGE = "https://github.com/h73212653-code/Velo"
VENDOR = "Velo Project"
MAINTAINER = "Velo Project <h73212653-code@users.noreply.github.com>"
LICENSE = "MPL-2.0"
SUMMARY = "Ultralight web browser with Brave Shields"
DESCRIPTION = """\
Velo is Chromium plus Brave Shields and nothing else: no crypto wallet, no
rewards programme, no Brave Ads, no AI assistant, no news feed, no telemetry.

Ad blocking is already working on the first page load: EasyList, EasyPrivacy,
the uBlock Origin filters and Brave Unbreak ship next to the binary and are
loaded into the adblock engine as the profile starts. They are ordinary
subscriptions, so they keep themselves current afterwards from the list
authors' own URLs.

The profile lives in ~/.config/Velo, userContent.css works without an
extension, and the browser never nags about updating itself. Velo releases are
built from a pinned brave-core commit and published as AppImage, .deb and .rpm
with SHA-256 checksums."""

# RPM groups are a legacy taxonomy, but dnf and the desktop still read it.
RPM_GROUP = "Applications/Internet"
DEB_SECTION = "web"
DEB_PRIORITY = "optional"

# soname -> Debian package name. Ubuntu 24.04 renamed several of these to t64
# variants (libasound2t64, libcups2t64, ...); those still Provide the classic
# name, so the classic names keep working on Debian 12 and Ubuntu 22.04 too.
DEB_BY_SONAME = {
    "libc.so.6": "libc6",
    "libm.so.6": "libc6",
    "libdl.so.2": "libc6",
    "libpthread.so.0": "libc6",
    "ld-linux-x86-64.so.2": "libc6",
    "libgcc_s.so.1": "libgcc-s1",
    "libnspr4.so": "libnspr4",
    "libnss3.so": "libnss3",
    "libnssutil3.so": "libnss3",
    "libsmime3.so": "libnss3",
    "libdbus-1.so.3": "libdbus-1-3",
    "libexpat.so.1": "libexpat1",
    "libglib-2.0.so.0": "libglib2.0-0",
    "libgio-2.0.so.0": "libglib2.0-0",
    "libgobject-2.0.so.0": "libglib2.0-0",
    "libX11.so.6": "libx11-6",
    "libXcomposite.so.1": "libxcomposite1",
    "libXdamage.so.1": "libxdamage1",
    "libXext.so.6": "libxext6",
    "libXfixes.so.3": "libxfixes3",
    "libXrandr.so.2": "libxrandr2",
    "libxcb.so.1": "libxcb1",
    "libxkbcommon.so.0": "libxkbcommon0",
    "libasound.so.2": "libasound2",
    "libatk-1.0.so.0": "libatk1.0-0",
    "libatk-bridge-2.0.so.0": "libatk-bridge2.0-0",
    "libatspi.so.0": "libatspi2.0-0",
    "libcairo.so.2": "libcairo2",
    "libpango-1.0.so.0": "libpango-1.0-0",
    "libcups.so.2": "libcups2",
    "libgbm.so.1": "libgbm1",
    "libudev.so.1": "libudev1",
}

# Not derived from a soname: trust anchors, a font that renders Latin text, and
# the helpers behind "set as default browser" and the app menu.
DEB_EXTRA_DEPENDS = ["ca-certificates", "fonts-liberation"]
DEB_RECOMMENDS = ["desktop-file-utils", "shared-mime-info", "hicolor-icon-theme", "xdg-utils"]
DEB_PROVIDES = ["www-browser", "x-www-browser"]

RPM_EXTRA_REQUIRES = ["ca-certificates", "fontconfig"]
RPM_RECOMMENDS = [
    "desktop-file-utils",
    "shared-mime-info",
    "hicolor-icon-theme",
    "xdg-utils",
    "dejavu-sans-fonts",
]

POSTINST = """\
#!/bin/sh
# Shared by the .deb postinst and the .rpm %post. The desktop entry, icon theme
# and MIME catalogue are caches: refresh whatever this distribution provides and
# never fail an installation over a missing cache tool.
set -e

if [ -f /opt/velo/velo_sandbox ]; then
    # The SUID sandbox helper has to stay setuid root, or unprivileged
    # rendering is refused and the browser will not start.
    chown root:root /opt/velo/velo_sandbox 2>/dev/null || true
    chmod 4755 /opt/velo/velo_sandbox 2>/dev/null || true
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-mime-database >/dev/null 2>&1; then
    update-mime-database /usr/share/mime >/dev/null 2>&1 || true
fi

exit 0
"""

POSTUN = """\
#!/bin/sh
# Shared by the .deb postrm and the .rpm %postun. On removal every package file
# is already gone, so this only refreshes the caches again.
set -e

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
if command -v update-mime-database >/dev/null 2>&1; then
    update-mime-database /usr/share/mime >/dev/null 2>&1 || true
fi

exit 0
"""

SOURCE_DATE_EPOCH = int(os.environ.get("SOURCE_DATE_EPOCH", "0") or 0) or None
BUILD_HOST = os.environ.get("VELO_BUILD_HOST") or socket.gethostname()
XZ_PRESET = int(os.environ.get("VELO_PKG_XZ_PRESET", "6"))

# RPM header tags and value types, from include/rpm/rpmtag.h.
(
    RPM_NULL,
    RPM_CHAR,
    RPM_INT8,
    RPM_INT16,
    RPM_INT32,
    RPM_INT64,
    RPM_STRING,
    RPM_BIN,
    RPM_STRING_ARRAY,
    RPM_I18NSTRING,
) = range(10)

# rpm's region trailer is one entryInfo wide: the magic, the two counts and the
# region tag number, stored as BIN data at the end of the region's data.
REGION_COUNT = 16

TAGS = {
    # rpm's two region names, and the trap in them: RPMTAG_HEADERSIGNATURES is 62 and
    # RPMTAG_HEADERIMMUTABLE is 63, and a region's own tag is what tells a signature
    # region (rpm reads it first, allows 32 tags in it) from a header region. rpm 6
    # will read our main header as a signature header - and reject it for having too
    # many tags - unless a region named 62 sits in front of it.
    "HEADERSIGNATURES": 62,
    "HEADERIMMUTABLE": 63,
    "HEADERI18NTABLE": 100,
    # The prefixes a package may be moved under, which is what makes
    # "rpm -ivh --relocate /opt/velo=/opt/velo-1.0.0" a thing that works on Velo's
    # .rpm. rpmtag.h still calls this RPMTAG_PREFIXES and prints 50 next to it, but
    # 50 is rpm 3's number and header.c's hdrchkTag() rejects "tag < HEADER_I18NTABLE"
    # - a main header carrying 50 is a package rpm will not even open, which is what
    # "rpm: not an rpm package" meant the first time this tag was tried here. 1098 is
    # where rpm's own packager writes it - Fedora 39's hello, built with rpm 4.19, and
    # a relocatable package built with rpmbuild 6.0.1 both carry it there - and where
    # rpm's %{PREFIXES} macro reads it back.
    "PREFIXES": 1098,
    "NAME": 1000,
    "VERSION": 1001,
    "RELEASE": 1002,
    "SUMMARY": 1004,
    "DESCRIPTION": 1005,
    "BUILDTIME": 1006,
    "BUILDHOST": 1007,
    "SIZE": 1009,
    "VENDOR": 1011,
    "LICENSE": 1014,
    "PACKAGER": 1015,
    "GROUP": 1016,
    "URL": 1020,
    "OS": 1021,
    "ARCH": 1022,
    "POSTIN": 1024,
    "POSTUN": 1026,
    "FILESIZES": 1028,
    "FILEMODES": 1030,
    "FILERDEVS": 1033,
    "FILEMTIMES": 1034,
    "FILEDIGESTS": 1035,
    "FILELINKTOS": 1036,
    "FILEFLAGS": 1037,
    "FILEUSERNAME": 1039,
    "FILEGROUPNAME": 1040,
    "FILEVERIFYFLAGS": 1045,
    "ARCHIVESIZE": 1046,
    "PROVIDENAME": 1047,
    "REQUIREFLAGS": 1048,
    "REQUIRENAME": 1049,
    "REQUIREVERSION": 1050,
    "SOURCERPM": 1044,
    "RPMVERSION": 1064,
    "POSTINPROG": 1086,
    "POSTUNPROG": 1088,
    "FILEDEVICES": 1095,
    "FILEINODES": 1096,
    "PROVIDEFLAGS": 1112,
    "PROVIDEVERSION": 1113,
    "DIRINDEXES": 1116,
    "BASENAMES": 1117,
    "DIRNAMES": 1118,
    "PAYLOADFORMAT": 1124,
    "PAYLOADCOMPRESSOR": 1125,
    "PAYLOADDIGEST": 5092,
    "PAYLOADDIGESTALGO": 5093,
    "FILEDIGESTALGO": 5011,
    "RECOMMENDNAME": 5046,
    "RECOMMENDVERSION": 5047,
    "RECOMMENDFLAGS": 5048,
    # Signature header. rpm reads this region before the main header and limits it
    # to 32 tags, so it has to exist even when nobody signed anything.
    "SIGSIZE": 1000,
    "SIGMD5": 1004,
    "SIGARCHIVESIZE": 1007,
    "SIGRESERVE": 1008,
    # rpm's own names for the two header digests. rpmtag.h numbers everything under
    # the signature base from 256 - RPMTAG_SHA1HEADER is HEADER_SIGBASE + 13 and
    # RPMTAG_SHA256HEADER is HEADER_SIGBASE + 17 - so these are the tags rpm writes
    # and the only ones it looks for. 1013 and 1017 look like them and are not: they
    # are unassigned, and rpm walks straight past a digest it does not recognise.
    "SHA1HEADER": 269,
    "SHA256HEADER": 273,
}

DIGEST_SHA256 = 8
SCRIPT_INTERPRETER = "/bin/sh"
RPMWRITER_VERSION = "4.19.0-velo"
# The magic rpm uses for a header region. The deprecated 96-byte lead in front of
# it is still written by Fedora's rpm, and every rpm and cpio tool accepts both,
# so we write it too: rpmLeadRead only ever skips it.
RPM_MAGIC = b"\x8e\xad\xe8\x01"
RPM_LEAD_MAGIC = b"\xed\xab\xee\xdb"
# rpm's dependency sense bits (include/rpm/rpmds.h). Anything unlisted is
# RPMSENSE_ANY: no version comparison, so any version of the package will do.
RPMSENSE_EQUAL = 1 << 3
RPMSENSE_INTERP = 1 << 8
RPMSENSE_SCRIPT_POST = 1 << 10
# Directories rpm should consider ours, so that uninstall cleans them up. Every
# other parent it creates on demand, as it does for a Fedora package that drops
# files in /usr/bin without ever listing the directory.
RPM_OWNED_DIRS = ("opt/velo", "usr/share/doc/velo", "usr/share/licenses/velo")
# rpm's relocatable prefix. PREFIXES is what makes
# "rpm -ivh --relocate /opt/velo=/opt/velo-1.0.0" work, and declaring it is what a
# spec's "Prefix:" line does: dnf still installs at the declared place unless somebody
# asks for a different one. rpm's own packager writes no marker file for a prefix -
# a relocatable package built with rpmbuild 6.0.1 carries two files and neither is
# named INSTALL - so nothing is added to the payload and the two containers stay
# byte-for-byte the same set of files.
RPM_PREFIX = "/opt/velo"
CPIO_MAGIC = b"070701"
CPIO_HEADER_LEN = 110  # 6 magic bytes + 13 eight-hex-digit fields
CPIO_TRAILER = "TRAILER!!!"  # rpm's trailer name; ten characters, plus the NUL
# POSIX newc checksum: the sum of the 13 fields that precede it, magic included.
CPIO_MAGIC_VALUE = int(CPIO_MAGIC, 16)

ALIGNMENT = {
    RPM_CHAR: 1,
    RPM_INT8: 1,
    RPM_INT16: 2,
    RPM_INT32: 4,
    RPM_INT64: 8,
    RPM_STRING: 1,
    RPM_BIN: 1,
    RPM_STRING_ARRAY: 1,
    RPM_I18NSTRING: 1,
}


def read_text(path: Path, fallback: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return fallback


def runtime_libs() -> list[str]:
    """The sonames declared in config/runtime-libs."""
    libs = []
    for raw in read_text(ROOT_DIR / "config" / "runtime-libs").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            libs.append(line)
    if not libs:
        raise SystemExit("config/runtime-libs is empty or missing")
    return libs


def package_version() -> str:
    version = read_text(ROOT_DIR / "config" / "velo.version").strip()
    if not version:
        raise SystemExit("config/velo.version is empty or missing")
    return version


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Entry:
    """One staged path: file, directory or symlink, with everything a package needs."""

    def __init__(self, root: Path, rel: str):
        self.rel = rel  # install-relative, no leading slash
        self.path = root / rel
        st = self.path.lstat()
        if rel == "":
            self.mode, self.kind, self.link, self.size = 0o40755, "dir", None, 0
        elif st.st_mode & 0o170000 == 0o120000:
            self.kind, self.link = "link", os.readlink(self.path)
            self.mode, self.size = st.st_mode, 0
        elif st.st_mode & 0o170000 == 0o40000:
            # A directory has no size to report: rpm and dpkg both count 0, and
            # rpm compares that against the payload, where the record is empty.
            self.kind, self.link, self.mode, self.size = "dir", None, st.st_mode, 0
        else:
            self.kind, self.link, self.mode = "file", None, st.st_mode
            self.size = st.st_size
        self.mtime = SOURCE_DATE_EPOCH if SOURCE_DATE_EPOCH is not None else int(st.st_mtime)
        self.digest = file_digest(self.path) if self.kind == "file" else ""

    @property
    def basename(self) -> str:
        return self.rel.rsplit("/", 1)[-1]

    @property
    def dirname(self) -> str:
        """The directory rpm files this path under: absolute, trailing slash."""
        parent = self.rel.rsplit("/", 1)[0] if "/" in self.rel else ""
        return "/" + parent + "/"

    @property
    def arcname(self) -> str:
        return "./" + self.rel

    @property
    def install_path(self) -> str:
        return "/" + self.rel

    @property
    def rpm_size(self) -> int:
        """Payload size as rpm counts it: a symlink's body is its link target."""
        return len(self.link.encode("utf-8")) if self.kind == "link" else self.size


def stage_entries(root: Path) -> list[Entry]:
    """Every staged path, parents before children, in a stable order.

    Both formats keep a file table and a payload in the same order, so the walk
    must be deterministic: the tree root, then directories before their contents,
    names sorted.
    """
    entries = [Entry(root, "")]
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        if rel_dir == ".":
            rel_dir = ""
        for name in sorted(dirnames):
            entries.append(Entry(root, f"{rel_dir}/{name}" if rel_dir else name))
        for name in sorted(filenames):
            entries.append(Entry(root, f"{rel_dir}/{name}" if rel_dir else name))
    return entries


def rpm_entries(entries: list[Entry]) -> list[Entry]:
    """The staged tree as rpm sees it: no root, only our directories, sorted.

    rpm installs by walking the file table and the payload in lockstep, so both
    must be built from this one list. The order is the plain sort of install
    paths, which puts every directory before its contents, and leaves out parent
    directories owned by other packages: rpm makes those itself.
    """

    def ours(entry: Entry) -> bool:
        if entry.kind != "dir":
            return True
        return any(entry.rel == owner or entry.rel.startswith(owner + "/")
                   for owner in RPM_OWNED_DIRS)

    return sorted((entry for entry in entries if entry.rel and ours(entry)),
                  key=lambda entry: entry.install_path)


# ---------------------------------------------------------------- deb ("ar")


def ar_member(name: str, payload: bytes, mode: int, mtime: int) -> bytes:
    """One member of the "ar" archive dpkg uses as the .deb container."""
    fields = [
        name.ljust(16),
        str(mtime).ljust(12),
        "0".ljust(6),
        "0".ljust(6),
        format(mode, "o").ljust(8),
        str(len(payload)).ljust(10),
        "`\n",
    ]
    header = "".join(fields)
    assert len(header) == 60, header
    return header.encode("ascii") + payload + (b"\n" if len(payload) % 2 else b"")


def tar_from_bytes(items: list[tuple[str, bytes, int]]) -> bytes:
    """A tar archive out of literal (arcname, contents, mode) members."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
        for arcname, payload, mode in items:
            info = tarfile.TarInfo(arcname)
            info.mode = mode
            info.size = len(payload)
            info.mtime = SOURCE_DATE_EPOCH or 0
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            tar.addfile(info, io.BytesIO(payload))
    return buf.getvalue()


def tar_from_tree(entries: list[Entry]) -> bytes:
    """A tar archive of the staged tree, with ./ names as dpkg expects."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.GNU_FORMAT) as tar:
        for entry in entries:
            if entry.rel == "":
                continue  # "./" is the archive root and is implied
            info = tarfile.TarInfo(entry.arcname)
            info.mode = entry.mode & 0o7777
            info.mtime = entry.mtime
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            if entry.kind == "dir":
                info.type = tarfile.DIRTYPE
                info.size = 0
                info.name = entry.arcname + "/"
                tar.addfile(info)
            elif entry.kind == "link":
                info.type = tarfile.SYMTYPE
                info.linkname = entry.link
                info.size = 0
                # dpkg's own data.tar records a symlink as lrwxrwxrwx with size 0 -
                # 0777, what lstat gives the target of a symlink on Linux, and the
                # mode no kernel ever consults. 0o7777 put setuid, setgid and sticky
                # on every symlink instead, which is not what dpkg writes and made the
                # two containers disagree about metadata for a file they otherwise
                # held byte for byte.
                info.mode = 0o777
                tar.addfile(info)
            else:
                info.size = entry.size
                with entry.path.open("rb") as handle:
                    tar.addfile(info, handle)
    return buf.getvalue()


def compress(payload: bytes, compression: str) -> bytes:
    """xz by default, gzip on request, with the xz CLI when speed is what matters.

    The xz format carries no timestamps, so a fixed preset and thread count is
    enough to make its output reproducible. With SOURCE_DATE_EPOCH set we pin the
    thread count to one and stay in-process, which is what lets two machines build
    the same package byte for byte; otherwise xz -T0 splits the stream across the
    cores, which is the difference between minutes and tens of minutes on a
    Chromium-sized payload.
    """
    if compression == "gzip":
        mtime = 0 if SOURCE_DATE_EPOCH is None else SOURCE_DATE_EPOCH
        return gzip.compress(payload, 6, mtime=mtime)
    if SOURCE_DATE_EPOCH is not None or not (xz := shutil.which("xz")):
        filters = [{"id": lzma.FILTER_LZMA2, "preset": XZ_PRESET}]
        return lzma.compress(payload, format=lzma.FORMAT_XZ, filters=filters)
    done = subprocess.run([xz, f"-{XZ_PRESET}", "--threads=0", "-z"],
                          input=payload, stdout=subprocess.PIPE, check=True)
    return done.stdout


def deb_control(entries: list[Entry], meta: dict) -> str:
    depends = {DEB_BY_SONAME.get(soname) for soname in runtime_libs()}
    depends |= set(DEB_EXTRA_DEPENDS)
    if None in depends:
        missing = sorted(s for s in runtime_libs() if s not in DEB_BY_SONAME)
        raise SystemExit(f"no Debian package name for: {', '.join(missing)}")

    installed_kib = (sum(entry.size for entry in entries) + 1023) // 1024
    long_description = "\n".join((" " + line) if line else " ." for line in DESCRIPTION.splitlines())
    fields = [
        ("Package", NAME),
        ("Version", meta["deb_version"]),
        ("Architecture", meta["deb_arch"]),
        ("Maintainer", MAINTAINER),
        ("Installed-Size", str(installed_kib)),
        ("Depends", ", ".join(sorted(depends))),
        ("Recommends", ", ".join(DEB_RECOMMENDS)),
        ("Provides", ", ".join(DEB_PROVIDES)),
        ("Section", DEB_SECTION),
        ("Priority", DEB_PRIORITY),
        ("Homepage", HOMEPAGE),
        ("Source", NAME),
        ("Description", f"{SUMMARY}\n{long_description}"),
    ]
    return "".join(f"{key}: {value}\n" for key, value in fields if value) + "\n"


def deb_copyright() -> bytes:
    license_text = read_text(ROOT_DIR / "LICENSE", "MPL-2.0 (see https://mozilla.org/MPL/2.0/)\n")
    notice = read_text(ROOT_DIR / "NOTICE")
    head = (
        "Velo is distributed under the Mozilla Public License 2.0.\n"
        f"Its sources are Chromium and brave-core; see {HOMEPAGE}.\n\n"
    )
    return (head + license_text + ("\n\n" + notice if notice else "")).encode("utf-8")


def deb_md5sums(entries: list[Entry]) -> bytes:
    """Debian's ./md5sums: the file list dpkg -V checks installed files against."""
    lines = []
    for entry in entries:
        if entry.kind != "file":
            continue
        digest = hashlib.md5()
        with entry.path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        lines.append(f"{digest.hexdigest()}  {entry.rel}\n")
    return "".join(sorted(lines)).encode("utf-8")


def write_deb(entries: list[Entry], out: Path, meta: dict, compression: str) -> None:
    control = tar_from_bytes(
        [
            ("./control", deb_control(entries, meta).encode("utf-8"), 0o100644),
            ("./copyright", deb_copyright(), 0o100644),
            ("./md5sums", deb_md5sums(entries), 0o100644),
            ("./postinst", POSTINST.encode("utf-8"), 0o100755),
            ("./postrm", POSTUN.encode("utf-8"), 0o100755),
        ]
    )
    members = [
        ("debian-binary", b"2.0\n", 0o100644),
        (f"control.tar.{compression}", compress(control, compression), 0o100644),
        (f"data.tar.{compression}", compress(tar_from_tree(entries), compression), 0o100644),
    ]
    blob = b"!<arch>\n" + b"".join(
        ar_member(name, payload, mode, meta["buildtime"]) for name, payload, mode in members
    )
    out.write_bytes(blob)


# ------------------------------------------------------------------- RPM


def cpio_record(entry: Entry, inode: int) -> bytes:
    """One POSIX newc record: header, NUL-terminated name, then the contents.

    The name is padded so the contents start on a 4-byte boundary, and the
    contents are padded the same way, which is how rpm writes its payload.
    """
    name_bytes = (entry.arcname + "\0").encode("utf-8")
    if entry.kind == "link":
        # A newc symlink stores its target as the record body, no NUL, exactly
        # as rpm does: the reference RPM's symlinks are eight bytes for "hostname".
        contents, size = entry.link.encode("utf-8"), entry.rpm_size
    elif entry.kind == "file":
        contents, size = None, entry.size  # streamed from disk below
    else:
        contents, size = b"", 0

    fields = [
        inode,
        entry.mode,
        0,  # uid
        0,  # gid
        1,  # nlink
        entry.mtime,
        size,
        0,  # devmajor
        0,  # devminor
        0,  # rdevmajor
        0,  # rdevminor
        len(name_bytes),
    ]
    checksum = (CPIO_MAGIC_VALUE + sum(fields)) & 0xFFFFFFFF
    header = CPIO_MAGIC + b"".join(b"%08X" % value for value in fields) + b"%08X" % checksum
    assert len(header) == CPIO_HEADER_LEN

    record = bytearray(header + name_bytes)
    record += b"\0" * (-(CPIO_HEADER_LEN + len(name_bytes)) % 4)
    if contents is not None:
        record += contents
        record += b"\0" * (-len(contents) % 4)
    else:
        with entry.path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                record += block
        record += b"\0" * (-size % 4)
    return bytes(record)


def cpio_newc(entries: list[Entry]) -> bytes:
    """The payload rpm unpacks: one record per staged path, then the trailer."""
    out = bytearray()
    for index, entry in enumerate(entries, start=1):
        out += cpio_record(entry, index)
    name_bytes = (CPIO_TRAILER + "\0").encode("utf-8")
    fields = [0] * 11 + [len(name_bytes)]
    checksum = (CPIO_MAGIC_VALUE + sum(fields)) & 0xFFFFFFFF
    record = CPIO_MAGIC + b"".join(b"%08X" % value for value in fields) + b"%08X" % checksum
    record += name_bytes
    out += record + b"\0" * (-len(record) % 4)
    return bytes(out)


def rpm_file_tables(entries: list[Entry]) -> dict[str, list]:
    """The parallel per-file columns, in the order rpm reads them.

    rpm stores a path as a (directory index, base name) pair: the directory table
    holds each parent once, with a trailing slash, in first-seen order, and the
    full path is rebuilt from the two at read time. Tag 5000 (FILENAMES) is what
    rpm itself derives from them, so we do not write it.
    """
    dirs: dict[str, int] = {}
    tables: dict[str, list] = {
        "basenames": [], "dirnames": [], "dirindexes": [], "filesizes": [],
        "filemodes": [], "filemtimes": [], "filedigests": [], "filelinktos": [],
        "filerdevs": [], "filedevices": [], "fileinodes": [], "fileverifyflags": [],
        "fileflags": [], "fileusernames": [], "filegroupnames": [],
    }
    for index, entry in enumerate(entries, start=1):
        if entry.dirname not in dirs:
            dirs[entry.dirname] = len(dirs)
        tables["basenames"].append(entry.basename)
        tables["dirindexes"].append(dirs[entry.dirname])
        tables["filesizes"].append(entry.rpm_size)
        # The type bits belong here: 0o40755 is a directory and 0o120777 a
        # symlink to rpm, and 0o104755 is the setuid sandbox helper.
        tables["filemodes"].append(entry.mode & 0o177777)
        tables["filemtimes"].append(entry.mtime)
        tables["filedigests"].append(entry.digest)
        tables["filelinktos"].append(entry.link or "")
        tables["filerdevs"].append(0)
        tables["filedevices"].append(1)
        tables["fileinodes"].append(index)
        # -1 is what rpm 4.18 and newer write: inherit the default verify set.
        tables["fileverifyflags"].append(-1)
        tables["fileflags"].append(0)
        tables["fileusernames"].append("root")
        tables["filegroupnames"].append("root")
    tables["dirnames"] = list(dirs)
    return tables


def rpm_tags(entries: list[Entry], meta: dict, payload_digest: str) -> list[tuple[int, int, object]]:
    tables = rpm_file_tables(entries)
    nvr = f"{meta['version']}-{meta['release']}"

    # Libraries are declared as file requirements - "libnss3.so()(64bit)" - so
    # every distribution resolves them from its own package set instead of
    # trusting one hard-coded list of package names. The remaining Requires are
    # package names that exist under that name on Fedora, RHEL and openSUSE.
    #
    # The flags stay 0: no version comparison, so any version satisfies them. rpm
    # can mark a Requires as weak ("Recommends"), but that flag numbering is not
    # public API, and a plain require on a handful of tiny desktop packages is
    # exactly what the other browser RPMs do.
    requires = sorted(
        [f"{soname}()(64bit)" for soname in runtime_libs()] + list(RPM_EXTRA_REQUIRES)
    )
    recommends = sorted(RPM_RECOMMENDS)
    # rpm gives Recommends their own tags (5046-5048), which is what dnf reads as
    # "install these too, but do not refuse to carry on without them".
    provides = [NAME, f"{NAME}({meta['rpm_arch']})"] + list(DEB_PROVIDES)
    provide_flags = [RPMSENSE_EQUAL] * 2 + [0] * (len(provides) - 2)
    provide_versions = [nvr] * 2 + [""] * (len(provides) - 2)
    # The %post and %postun scripts run under /bin/sh, and rpm records that as a
    # dependency with the interpreter and script flags, so that a system without
    # /bin/sh knows this package cannot run its scripts.
    script_flags = RPMSENSE_INTERP | RPMSENSE_SCRIPT_POST

    def column(name: str) -> list:
        return tables[name]

    return [
        (TAGS["NAME"], RPM_STRING, NAME),
        # Where the package may be moved to. rpm reads this tag when somebody asks
        # for --relocate or --prefix, and refuses the request outright without it.
        (TAGS["PREFIXES"], RPM_STRING_ARRAY, [RPM_PREFIX]),
        (TAGS["VERSION"], RPM_STRING, meta["version"]),
        (TAGS["RELEASE"], RPM_STRING, meta["release"]),
        (TAGS["SUMMARY"], RPM_I18NSTRING, SUMMARY),
        (TAGS["DESCRIPTION"], RPM_I18NSTRING, DESCRIPTION),
        (TAGS["BUILDTIME"], RPM_INT32, meta["buildtime"]),
        (TAGS["BUILDHOST"], RPM_STRING, BUILD_HOST),
        (TAGS["SIZE"], RPM_INT32, sum(entry.rpm_size for entry in entries)),
        (TAGS["VENDOR"], RPM_STRING, VENDOR),
        (TAGS["LICENSE"], RPM_STRING, LICENSE),
        (TAGS["PACKAGER"], RPM_STRING, MAINTAINER),
        (TAGS["GROUP"], RPM_I18NSTRING, RPM_GROUP),
        (TAGS["URL"], RPM_STRING, HOMEPAGE),
        (TAGS["OS"], RPM_STRING, "linux"),
        (TAGS["ARCH"], RPM_STRING, meta["rpm_arch"]),
        (TAGS["RPMVERSION"], RPM_STRING, RPMWRITER_VERSION),
        (TAGS["SOURCERPM"], RPM_STRING, f"{NAME}-{nvr}.src.rpm"),
        (TAGS["PROVIDENAME"], RPM_STRING_ARRAY, provides),
        (TAGS["PROVIDEVERSION"], RPM_STRING_ARRAY, provide_versions),
        (TAGS["PROVIDEFLAGS"], RPM_INT32, provide_flags),
        (TAGS["REQUIRENAME"], RPM_STRING_ARRAY, requires + [SCRIPT_INTERPRETER]),
        (TAGS["REQUIREVERSION"], RPM_STRING_ARRAY, [""] * (len(requires) + 1)),
        (TAGS["REQUIREFLAGS"], RPM_INT32, [0] * len(requires) + [script_flags]),
        (TAGS["RECOMMENDNAME"], RPM_STRING_ARRAY, recommends),
        (TAGS["RECOMMENDVERSION"], RPM_STRING_ARRAY, [""] * len(recommends)),
        (TAGS["RECOMMENDFLAGS"], RPM_INT32, [0] * len(recommends)),
        (TAGS["BASENAMES"], RPM_STRING_ARRAY, column("basenames")),
        (TAGS["DIRNAMES"], RPM_STRING_ARRAY, column("dirnames")),
        (TAGS["DIRINDEXES"], RPM_INT32, column("dirindexes")),
        (TAGS["FILESIZES"], RPM_INT32, column("filesizes")),
        (TAGS["FILEMODES"], RPM_INT16, column("filemodes")),
        (TAGS["FILERDEVS"], RPM_INT16, column("filerdevs")),
        (TAGS["FILEMTIMES"], RPM_INT32, column("filemtimes")),
        (TAGS["FILEDIGESTS"], RPM_STRING_ARRAY, column("filedigests")),
        (TAGS["FILELINKTOS"], RPM_STRING_ARRAY, column("filelinktos")),
        (TAGS["FILEFLAGS"], RPM_INT32, column("fileflags")),
        (TAGS["FILEUSERNAME"], RPM_STRING_ARRAY, column("fileusernames")),
        (TAGS["FILEGROUPNAME"], RPM_STRING_ARRAY, column("filegroupnames")),
        (TAGS["FILEVERIFYFLAGS"], RPM_INT32, column("fileverifyflags")),
        (TAGS["FILEDEVICES"], RPM_INT32, column("filedevices")),
        (TAGS["FILEINODES"], RPM_INT32, column("fileinodes")),
        (TAGS["FILEDIGESTALGO"], RPM_INT32, DIGEST_SHA256),
        # What the payload is, not how big the uncompressed archive is: rpm records
        # the uncompressed size only in the signature header (tag 1007 there,
        # ARCHIVESIZE after rpm migrates the legacy signature tags into the header),
        # and it refuses a package that carries the same size in both, because the
        # migration would then have two answers for one question. The digest here
        # covers the compressed bytes as they sit in the file, which is what a reader
        # has before it decompresses anything: rpm 4.15 - 4.19 packages from Fedora
        # and the ones in rpm's own testsuite all store it that way.
        (TAGS["PAYLOADDIGEST"], RPM_STRING_ARRAY, [payload_digest]),
        (TAGS["PAYLOADDIGESTALGO"], RPM_INT32, DIGEST_SHA256),
        (TAGS["PAYLOADFORMAT"], RPM_STRING, "cpio"),
        (TAGS["PAYLOADCOMPRESSOR"], RPM_STRING, meta["rpm_compressor"]),
        (TAGS["POSTIN"], RPM_STRING, POSTINST),
        (TAGS["POSTINPROG"], RPM_STRING_ARRAY, [SCRIPT_INTERPRETER]),
        (TAGS["POSTUN"], RPM_STRING, POSTUN),
        (TAGS["POSTUNPROG"], RPM_STRING_ARRAY, [SCRIPT_INTERPRETER]),
        (TAGS["HEADERI18NTABLE"], RPM_STRING_ARRAY, ["C"]),
    ]


def pack_region(tags: list[tuple[int, int, object]], region_tag: int) -> bytes:
    """Serialise tags into one header region, byte for byte as rpm exports it.

    A region is sixteen bytes of intro - the magic, four zero bytes rpm no longer
    uses, then the entry count and the data size - then the index, then the data.
    The first index entry is the region tag itself (63 for a header, 62 for a
    signature), type BIN, count 16, pointing at a 16-byte trailer that is the last
    thing in the data: the same tag, type and count again, with the index length in
    its offset field as a negative number. That pair of entries is what makes a
    region recognisable, and rpm checks both of them, in this order, before it will
    believe anything else: the counts have to agree with the trailer, the trailer
    has to end exactly where the declared data size says the region ends, and the
    data of the tags in between has to stop 16 bytes short of it. A region one byte
    the wrong length moves every byte behind it, which is how a malformed signature
    region turns a valid package into "not an rpm package".
    """
    blobs = []
    for tag, tag_type, value in sorted(tags, key=lambda item: item[0]):
        if tag_type in (RPM_STRING_ARRAY, RPM_I18NSTRING):
            values = value if isinstance(value, list) else [value]
            blob = b"".join(item.encode("utf-8") + b"\0" for item in values)
            count = len(values)
        elif tag_type == RPM_STRING:
            blob, count = value.encode("utf-8") + b"\0", 1
        elif tag_type == RPM_BIN:
            blob, count = bytes(value), len(value)
        else:
            items = value if isinstance(value, list) else [value]
            code = {RPM_CHAR: "B", RPM_INT8: "b", RPM_INT16: "H",
                    RPM_INT32: "i", RPM_INT64: "q"}[tag_type]
            blob = b"".join(struct.pack(">" + code, item) for item in items)
            count = len(items)
        blobs.append((tag, tag_type, count, blob))

    # rpm reads the two counts in the intro, then the index, then the data, and it
    # only agrees with itself when the last 16 bytes of the data repeat the first
    # index entry with the index length negated into the offset field.
    entries = len(blobs) + 1
    data = bytearray()
    index = bytearray()
    for tag, tag_type, count, blob in blobs:
        if ALIGNMENT[tag_type] > 1 and len(data) % ALIGNMENT[tag_type]:
            data += b"\0" * (-len(data) % ALIGNMENT[tag_type])
        index += struct.pack(">iIiI", tag, tag_type, len(data), count)
        data += blob
    trailer_offset = len(data)
    data += struct.pack(">iIiI", region_tag, RPM_BIN, -16 * entries, REGION_COUNT)
    return (
        RPM_MAGIC
        + b"\0" * 4
        + struct.pack(">II", entries, len(data))
        + struct.pack(">iIiI", region_tag, RPM_BIN, trailer_offset, REGION_COUNT)
        + bytes(index)
        + bytes(data)
    )


def pack_header(tags: list[tuple[int, int, object]]) -> bytes:
    """The main header region, named after RPMTAG_HEADERIMMUTABLE."""
    return pack_region(tags, TAGS["HEADERIMMUTABLE"])


# The six tags rpm's own rpmGenerateSignature stores, in tag order (rpmtag.h maps
# each RPMSIGTAG_* back to a signature tag of its own, which is how a reader recovers
# them, and rpm's writer emits them in ascending tag order because its reader binary
# searches the index). The region they make is exactly 308 bytes: 16 of intro, 7 index
# entries (these six plus the region tag), and 180 bytes of data - 41 for the SHA-1
# string, 65 for the SHA-256 string, 4 for the size, 16 for the MD5, 4 for the
# uncompressed payload size, 32 of reserved space and the 16-byte region trailer. The
# two strings come first because rpm's writer puts them first, and an int32 that
# follows a 41-byte string starts four bytes later than the string ends: rpm aligns
# each tag's data to that tag's type, and so do we, which is why the data is 180 bytes
# rather than the 178 the tag contents add up to. That leaves the region four bytes
# short of rpm's eight-byte boundary, so four zero bytes of pad follow it; rpm pads
# whatever the signature region happens to be rather than arranging for it to land
# evenly, and the Fedora and CentOS packages this layout was measured against carry
# four bytes of pad for the same reason. A package over 4 GB would need rpm's 64-bit
# size tags, which keep the region the same width by shrinking the reserved space;
# Velo is a quarter of that limit, so the assert below is the guard.
RPM_SIGNATURE_TAGS = (
    TAGS["SHA1HEADER"], TAGS["SHA256HEADER"], TAGS["SIGSIZE"],
    TAGS["SIGMD5"], TAGS["SIGARCHIVESIZE"], TAGS["SIGRESERVE"],
)
SIGNATURE_REGION_SIZE = 16 + (16 * 7) + 180


def rpm_signature(header: bytes, payload: bytes, archivesize: int) -> bytes:
    """The region rpm reads between the lead and the main header.

    rpm reads this region first, allows at most 32 tags in it, and starts looking
    for the main header where its declared length says it ends, so it has to exist
    and have the shape rpm expects whether or not anybody signed anything: rpm's own
    writer always emits it, and an unsigned package is one with no GPG key in it,
    not one that leaves the slot empty.

    The values are the real digests, measured against packages Fedora ships: the
    MD5 and the size cover the main header region plus the payload, the SHA-1 and
    SHA-256 hex strings cover the main header region alone, and the archive size is
    the payload before compression. rpm 4.19's hdrblobDigestUpdate digests the magic,
    the two counts, the index and the data, which is byte for byte the region as it
    sits on disk, so digesting the bytes we wrote is the same job. The two hex strings
    are plain hex, the same 40 and 64 characters the digest algorithms print, because
    that is what rpm's own packages hold: its verification table asks for exactly 41
    and 65 bytes, which is the string plus the byte that terminates it, and a value of
    any other length is a value rpm never read. A package that disagrees with its own
    digests is worse than one with no signature at all.
    """
    tags = [
        (TAGS["SHA256HEADER"], RPM_STRING, hashlib.sha256(header).hexdigest()),
        (TAGS["SHA1HEADER"], RPM_STRING, hashlib.sha1(header).hexdigest()),
        (TAGS["SIGMD5"], RPM_BIN, hashlib.md5(header + payload).digest()),
        (TAGS["SIGARCHIVESIZE"], RPM_INT32, archivesize),
        (TAGS["SIGSIZE"], RPM_INT32, len(header) + len(payload)),
        (TAGS["SIGRESERVE"], RPM_BIN, bytes(32)),
    ]
    assert {tag for tag, _, _ in tags} == set(RPM_SIGNATURE_TAGS), "unexpected signature tags"
    signature = pack_region(tags, TAGS["HEADERSIGNATURES"])
    assert len(signature) == SIGNATURE_REGION_SIZE, len(signature)
    return signature


def rpm_lead(meta: dict) -> bytes:
    """The 96-byte lead rpm 6 still writes, filled the way rpm fills it.

    Only the magic and the length matter to a reader - rpmLeadCheck checks the
    magic and nothing else - but the fields are set as rpm sets them: the name is
    "name-version-release", a binary package has type 0, and signature_type 5
    means "the signature is a header".
    """
    nvr = f"{NAME}-{meta['version']}-{meta['release']}".encode("utf-8")[:66].ljust(66, b"\0")
    lead = (
        RPM_LEAD_MAGIC
        + struct.pack(">BBhh", 3, 0, 0, 0)  # format 3.0, binary, no archnum
        + nvr
        + struct.pack(">hh", 0, 5)  # osnum unused, RPMSIGTYPE_HEADERSIG
        + b"\0" * 16
    )
    assert len(lead) == 96, len(lead)
    return lead


def write_rpm(entries: list[Entry], out: Path, meta: dict, compression: str) -> None:
    """Lead, signature header, main header, payload: the order rpm writes them in.

    rpm reads a signature header between the lead and the main header and finds the
    main header by the two counts in that header's intro, so the main header is built
    first, measured, and only then is the region in front of it filled in with the
    digests of what follows. rpm pads a signature region out to a multiple of eight
    bytes - the lead and every region rpm has ever written are multiples of eight -
    and pads nothing else: the payload starts at the byte the main header's declared
    length points at. Padding the local region does the same thing here because the
    lead is 96 bytes, and the assert keeps that true if the signature tags change.
    """
    uncompressed = cpio_newc(entries)
    meta["rpm_compressor"] = "gzip" if compression == "gzip" else "xz"
    payload = compress(uncompressed, compression)
    header = pack_header(rpm_tags(entries, meta, hashlib.sha256(payload).hexdigest()))
    signature = rpm_signature(header, payload, len(uncompressed))
    padded = signature + b"\0" * (-(96 + len(signature)) % 8)
    assert len(padded) % 8 == 0, len(padded)
    out.write_bytes(rpm_lead(meta) + padded + header + payload)


# -------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        epilog="\n".join(__doc__.splitlines()[2:20]),
    )
    parser.add_argument("--format", choices=("deb", "rpm"), required=True)
    parser.add_argument("--root", required=True, type=Path, help="staged install tree to package")
    parser.add_argument("--out", required=True, type=Path, help="package file to write")
    parser.add_argument("--version", default=None, help="default: config/velo.version")
    parser.add_argument("--release", default=os.environ.get("VELO_PKG_RELEASE", "1"))
    parser.add_argument("--compression", choices=("xz", "gzip"),
                        default=os.environ.get("VELO_PKG_COMPRESSION", "xz"))
    parser.add_argument("--arch", default="x86_64")
    args = parser.parse_args()

    if not args.root.is_dir():
        raise SystemExit(f"{args.root} is not a staged tree; run scripts/package-linux.sh first")

    entries = stage_entries(args.root)
    version = args.version or package_version()
    meta = {
        "version": version,
        "release": args.release,
        "buildtime": SOURCE_DATE_EPOCH or int(time.time()),
        "deb_arch": "amd64" if args.arch in ("x86_64", "amd64") else args.arch,
        "deb_version": f"{version}-{args.release}",
        "rpm_arch": args.arch,
        "rpm_compressor": "gzip" if args.compression == "gzip" else "xz",
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "deb":
        write_deb(entries, args.out, meta, args.compression)
    else:
        write_rpm(rpm_entries(entries), args.out, meta, args.compression)

    files = sum(1 for entry in entries if entry.kind == "file")
    installed = sum(entry.size for entry in entries)
    print(
        f"[ok] {args.out.name}: {files} files, "
        f"{args.out.stat().st_size / 2**20:.1f} MB packaged / "
        f"{installed / 2**20:.1f} MB installed ({args.compression})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
