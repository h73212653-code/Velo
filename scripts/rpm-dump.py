#!/usr/bin/env python3
"""Read a .rpm the way rpm's own reader does, and print what it finds.

scripts/mk-package.py writes the container by hand on a machine with neither rpm
nor dpkg, so the second opinion has to come from a reader written against rpm's
rules rather than against the writer's intentions. This one walks a file the way
lib/hdrblob.c does - locate a region by the two counts in its intro, read the index
and the data behind them, and only then look at any of the tags - and it repeats the
checks rpm repeats, in the same order, with the same complaint when one fails:

  lead magic                                     rpmLeadCheck
  region magic, counts, then 16 + 16*il + dl      hdrblobRead / hdrblobInit
  at most 32 tags, region tag first, trailer      hdrblobVerifyRegion
    last, counts agreeing with both
  tags, types, alignment, overlap, data fits      hdrblobVerifyInfo
  index ordered by tag, digests true              headerMergeLegacySigs, headerCheck

Because it uses nothing but the declared counts to find the next region, a package
this reader cannot walk is a package rpm cannot walk either, and the two disagree
only when one of them is wrong. That is also why it is worth running on a package
rpm wrote itself: the same checks pass over Fedora's own files, which is how the
layout in mk-package.py was validated without an rpm on the machine.

Usage:
  scripts/rpm-dump.py dist/velo-1.0.0-1.x86_64.rpm
  scripts/rpm-dump.py --all-tags some-package-rpm-wrote.rpm
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import lzma
import pathlib
import struct
import subprocess
import sys

LEAD_MAGIC = b"\xed\xab\xee\xdb"
# rpm's rpm_header_magic is an eight-byte value: four magic bytes and the four zero
# bytes after them. Those four are why the counts sit at 8 and 12 instead of 4 and 8,
# and rpm digests them along with the rest of the region.
RPM_MAGIC = b"\x8e\xad\xe8\x01"
REGION_TAG_TYPE = 7  # RPM_BIN_TYPE
REGION_TAG_COUNT = 16  # sizeof(struct entryInfo_s)
RPMTAG_HEADERIMAGE = 61
RPMTAG_HEADERSIGNATURES = 62
RPMTAG_HEADERIMMUTABLE = 63
RPMTAG_HEADERI18NTABLE = 100
SIGNATURE_TAG_MAX = 32  # hdrblobVerifyLengths for a signature region
SIGNATURE_DATA_MAX = 64 * 1024 * 1024
TAG_MAX = 0xFFFF  # HEADER_TAGS_MAX
DATA_MAX = 0x0FFFFFFF  # HEADER_DATA_MAX
ARRAY_MAX = 0x000FFFFF  # HEADER_ARRAY_MAX

TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 1, 9: 1}
TYPE_ALIGNMENT = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 1, 9: 1}
TYPE_CODE = {1: "B", 2: "b", 3: "H", 4: "i", 5: "q"}
STRING_TYPES = (6, 8, 9)  # rpm lets a string tag be any of these three

# The types rpm's own writer uses for the tags we write, taken from packages rpm
# wrote (CentOS 7, CentOS 8 and rpm 4.19's signed test package). rpm 4.19 checks the
# type of every tag in a header region against its own table and only forgives a
# disagreement between the three string types, so a FILEMODES written as int32 is a
# rejected package, not a stylistic choice.
TAG_TYPES = {
    100: 8, 1000: 6, 1001: 6, 1002: 6, 1004: 9, 1005: 9, 1006: 4, 1007: 6, 1009: 4,
    1011: 6, 1014: 6, 1015: 6, 1016: 9, 1020: 6, 1021: 6, 1022: 6, 1023: 6, 1024: 6,
    1025: 6, 1026: 6, 1028: 4, 1030: 3, 1033: 3, 1034: 4, 1035: 8, 1036: 8, 1037: 4,
    1039: 8, 1040: 8, 1044: 6, 1045: 4, 1046: 4, 1047: 8, 1048: 4, 1049: 8, 1050: 8,
    1064: 6, 1085: 8, 1086: 8, 1087: 8, 1088: 8, 1095: 4, 1096: 4, 1098: 8, 1112: 4, 1113: 8,
    1116: 4, 1117: 8, 1118: 8, 1124: 6, 1125: 6, 5011: 4, 5046: 8, 5047: 8, 5048: 4,
    5092: 8, 5093: 4,
}

# Names, split the way the two headers are: tag 1000 is SIGSIZE in the signature
# header and NAME in the main one, and rpm keeps them apart by which region they are
# in, so a single table would name half of them wrongly.
#
# PREFIXES is 1098, not the 50 rpmtag.h still prints for RPMTAG_PREFIXES: 50 is what
# rpm 3 used, and header.c's hdrchkTag() rejects "tag < HEADER_I18NTABLE", so a main
# header carrying 50 is a package rpm will not open. Every rpm-written package checked
# here - Fedora 39's hello (rpm 4.19), a relocatable package built by rpmbuild 6.0.1 -
# carries the prefix list at 1098, and rpm's %{PREFIXES} macro reads that one back.
MAIN_TAG_NAMES = {
    63: "HEADERIMMUTABLE", 100: "I18NTABLE", 1000: "NAME", 1001: "VERSION",
    1002: "RELEASE", 1004: "SUMMARY", 1005: "DESCRIPTION", 1006: "BUILDTIME",
    1007: "BUILDHOST", 1009: "SIZE", 1010: "DISTRIBUTION", 1011: "VENDOR",
    1014: "LICENSE", 1015: "PACKAGER", 1016: "GROUP", 1020: "URL", 1021: "OS",
    1022: "ARCH", 1023: "PREIN", 1024: "POSTIN", 1025: "PREUN", 1026: "POSTUN",
    1027: "OLDFILENAMES", 1028: "FILESIZES", 1030: "FILEMODES", 1033: "FILERDEVS",
    1034: "FILEMTIMES", 1035: "FILEDIGESTS", 1036: "FILELINKTOS", 1037: "FILEFLAGS",
    1039: "FILEUSERNAME", 1040: "FILEGROUPNAME", 1044: "SOURCERPM",
    1045: "FILEVERIFYFLAGS", 1046: "ARCHIVESIZE", 1047: "PROVIDENAME",
    1048: "REQUIREFLAGS", 1049: "REQUIRENAME", 1050: "REQUIREVERSION",
    1064: "RPMVERSION", 1080: "CHANGELOGTIME", 1081: "CHANGELOGNAME",
    1082: "CHANGELOGTEXT", 1085: "PREINPROG", 1086: "POSTINPROG", 1087: "PREUNPROG",
    1088: "POSTUNPROG", 1095: "FILEDEVICES", 1096: "FILEINODES", 1097: "FILELANGS",
    1098: "PREFIXES",
    1112: "PROVIDEFLAGS", 1113: "PROVIDEVERSION", 1116: "DIRINDEXES",
    1117: "BASENAMES", 1118: "DIRNAMES", 1122: "OPTFLAGS", 1124: "PAYLOADFORMAT",
    1125: "PAYLOADCOMPRESSOR", 1126: "PAYLOADFLAGS", 1132: "PLATFORM",
    1140: "FILECOLORS", 1141: "FILECLASS", 1142: "CLASSDICT", 1151: "PRETRANS",
    1152: "POSTTRANS", 1153: "PRETRANSPROG", 1154: "POSTTRANSPROG",
    5011: "FILEDIGESTALGO", 5046: "RECOMMENDNAME", 5047: "RECOMMENDVERSION",
    5048: "RECOMMENDFLAGS", 5062: "ENCODING", 5092: "PAYLOADDIGEST",
    5093: "PAYLOADDIGESTALGO", 5010: "FILECAPS", 5000: "FILENAMES",
}
SIGNATURE_TAG_NAMES = {
    # rpm numbers the tags of a signature header from two bases at once, and mixing
    # them up is easy and silent. The legacy ones are absolute: rpmtag.h spells them
    # RPMSIGTAG_SIZE 1000 ... RPMSIGTAG_RESERVEDSPACE 1008. The signature-base ones
    # are HEADER_SIGBASE + n with HEADER_SIGBASE = 256, so RPMTAG_SHA1HEADER is 269
    # and RPMTAG_SHA256HEADER is 273; rpmtag.h then renames each one back onto the
    # legacy range (RPMSIGTAG_SHA1 = RPMTAG_SHA1HEADER), which is why 1013 and 1017
    # look like plausible tags when they are nothing of the kind - rpm has no table
    # entry for them and reads straight past a digest it does not recognise.
    62: "HEADERSIGNATURES", 267: "DSAHEADER", 268: "RSAHEADER", 269: "SHA1HEADER",
    270: "LONGSIGSIZE", 271: "LONGARCHIVESIZE", 273: "SHA256HEADER",
    274: "FILESIGNATURES", 275: "FILESIGNATURELENGTH", 276: "VERITYSIGNATURES",
    277: "VERITYSIGNATUREALGO", 278: "OPENPGP", 279: "SHA3_256HEADER",
    999: "RESERVED",
    1000: "SIGSIZE", 1001: "LEMD5_1", 1002: "PGP", 1003: "LEMD5_2",
    1004: "SIGMD5", 1005: "SIGGPG", 1006: "PGP5", 1007: "SIGARCHIVESIZE",
    1008: "SIGRESERVE",
}
# The tags rpm's verification table (lib/rpmvs.cc's rpmvfytags) actually looks for in
# a signature header. Anything else in that region is stored, dumped and ignored.
RPM_KNOWN_SIGNATURE_TAGS = {
    62, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 999,
    1000, 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008,
}
# rpm maps the payload digest algorithm numbers onto its own hash registry; 8 is
# SHA256 and is what every Fedora package uses.
DIGEST_ALGOS = {2: "md5", 8: "sha256", 9: "sha1", 13: "sha224", 14: "sha256",
                15: "sha384", 16: "sha512"}


class Problem(Exception):
    """A disagreement with rpm, phrased the way rpm phrases it."""


def string_at(blob: bytes, start: int, limit: int) -> str:
    """A NUL-terminated string that has to end inside the region, as rpm insists."""
    end = blob.find(b"\0", start, limit)
    if end < 0:
        raise Problem(f"string at {start} has no terminating NUL inside the region data")
    return blob[start:end].decode("utf-8", "replace")


def data_length(blob: bytes, offset: int, tag_type: int, count: int, limit: int) -> int:
    """How many bytes a tag's data really takes, which is rpm's dataLength().

    rpm does not trust the count field for the strings: it walks them and fails when
    they do not fit, so an array claiming eight strings over four bytes is caught
    here rather than read as a licence to run past the end of the region.
    """
    if tag_type in TYPE_CODE:
        size = TYPE_SIZE[tag_type] * count
        if offset + size > limit:
            raise Problem(f"data at {offset} runs past the region data ({limit})")
        return size
    if tag_type == 7:  # BIN: the count is the length
        if offset + count > limit:
            raise Problem(f"data at {offset} runs past the region data ({limit})")
        return count
    if tag_type in STRING_TYPES:
        total = 0
        for _ in range(count):
            here = string_at(blob, offset + total, limit)
            total += len(here.encode("utf-8")) + 1
        return total
    raise Problem(f"unknown tag type {tag_type}")


class Region:
    """One header region: intro, index and data, checked in rpm's order.

    rpm finds a region by its intro - magic, four zero bytes, the number of index
    entries, the size of the data - and finds whatever comes next at 16 + 16*il + dl.
    Nothing inside a region can move those numbers, so every byte behind one is
    placed by the region's honesty: a signature region one byte too long hides the
    main header completely, which is why mk-package.py builds the main header,
    measures it, and only then fills in the region in front of it.
    """

    def __init__(self, blob: bytes, offset: int, region_tag: int, kind: str):
        self.kind = kind  # "signature" or "header"
        self.region_tag = region_tag
        self.names = SIGNATURE_TAG_NAMES if kind == "signature" else MAIN_TAG_NAMES
        self.offset = offset
        self.problems: list[str] = []
        self.il = self.dl = 0
        self.ril = self.rdl = 0
        self.index_offset = self.data_offset = self.end = offset
        self.entries: list[dict] = []
        self.data = b""
        self.tags_by_number: dict[int, dict] = {}

        if blob[offset:offset + 4] != RPM_MAGIC:
            raise Problem(
                f"hdr magic: BAD, found {blob[offset:offset + 4].hex()} where rpm expects "
                f"{RPM_MAGIC.hex()} at {offset}"
            )
        self.il, self.dl = struct.unpack(">II", blob[offset + 8:offset + 16])
        tag_cap = SIGNATURE_TAG_MAX if kind == "signature" else TAG_MAX
        data_cap = SIGNATURE_DATA_MAX if kind == "signature" else DATA_MAX
        if self.il > tag_cap:
            raise Problem(
                f"signature hdr tags: BAD, no. of tags({self.il}) out of range"
                if kind == "signature" else
                f"hdr tags: BAD, no. of tags({self.il}) out of range (rpm allows {tag_cap})"
            )
        if self.dl > data_cap:
            raise Problem(f"hdr data: BAD, no. of bytes({self.dl}) out of range")

        self.index_offset = offset + 16
        self.data_offset = self.index_offset + 16 * self.il
        self.end = self.data_offset + self.dl
        if self.end > len(blob):
            raise Problem(
                f"hdr blob: BAD, the {kind} header wants {16 + 16 * self.il + self.dl} bytes "
                f"and only {len(blob) - offset} are left in the file"
            )
        for i in range(self.il):
            tag, tag_type, data_offset, count = struct.unpack(
                ">iIiI", blob[self.index_offset + 16 * i:self.index_offset + 16 * i + 16]
            )
            self.entries.append({"tag": tag, "type": tag_type, "offset": data_offset,
                                 "count": count, "index": i})
        self.data = blob[self.data_offset:self.end]
        self._verify_region()
        self._verify_index()

    def _verify_region(self) -> None:
        """hdrblobVerifyRegion: a region names itself at both ends."""
        if not self.entries:
            self.problems.append("region: no tags")
            return
        head = self.entries[0]
        if head["tag"] != self.region_tag:
            self.problems.append(
                f"region: tag number mismatch, the first index entry is "
                f"{self.names.get(head['tag'], head['tag'])} but rpm is reading this region "
                f"as {self.names.get(self.region_tag, self.region_tag)}"
            )
            return
        if head["type"] != REGION_TAG_TYPE or head["count"] != REGION_TAG_COUNT:
            self.problems.append(
                f"region tag: BAD, tag {head['tag']} type {head['type']} offset "
                f"{head['offset']} count {head['count']} (rpm wants type {REGION_TAG_TYPE} "
                f"and count {REGION_TAG_COUNT})"
            )
            return
        if head["offset"] + REGION_TAG_COUNT > self.dl:
            self.problems.append(
                f"region offset: BAD, the trailer at data+{head['offset']} does not fit in "
                f"the {self.dl} declared data bytes"
            )
            return
        tag, tag_type, tail_offset, tail_count = struct.unpack(
            ">iIiI", self.data[head["offset"]:head["offset"] + REGION_TAG_COUNT]
        )
        if tag == RPMTAG_HEADERIMAGE and self.kind == "signature":
            tag = self.region_tag  # rpm's own fix-up for ancient signature regions
        if tag != self.region_tag or tag_type != REGION_TAG_TYPE or tail_count != REGION_TAG_COUNT:
            self.problems.append(
                f"region trailer: BAD, tag {tag} type {tag_type} offset {tail_offset} "
                f"count {tail_count} (rpm wants tag {self.region_tag} type {REGION_TAG_TYPE} "
                f"count {REGION_TAG_COUNT})"
            )
            return
        if tail_offset >= 0:
            self.problems.append(f"region trailer: BAD, offset {tail_offset} is not negative")
            return
        # rpm reads the index length back out of the trailer's offset and insists it
        # matches the count in the intro, and that the trailer ends where the declared
        # data size says the region ends. In a package file those two counts have to
        # be exact: rpm calls the region's own numbers ril and rdl and requires
        # il == ril && dl == rdl before it believes anything in the header.
        self.ril = (-tail_offset) // REGION_TAG_COUNT
        self.rdl = head["offset"] + REGION_TAG_COUNT
        if -tail_offset % REGION_TAG_COUNT:
            self.problems.append(
                f"region size: BAD, trailer offset {tail_offset} is not a whole number of entries"
            )
        if self.ril != self.il:
            self.problems.append(f"region: tag number mismatch il {self.il} ril {self.ril}")
        if self.rdl != self.dl:
            self.problems.append(f"region: data size mismatch dl {self.dl} rdl {self.rdl}")

    def _verify_index(self) -> None:
        """hdrblobVerifyInfo: every remaining entry, in index order, rpm's checks."""
        end = 0
        for entry in self.entries[1:]:
            tag, tag_type = entry["tag"], entry["type"]
            offset, count = entry["offset"], entry["count"]
            name = self.names.get(tag, "unnamed")
            label = f"tag[{entry['index']}] {tag} ({name})"
            # rpm typechecks a region's tags only when the region is a header, not
            # when it is a signature header, and it only forgives a disagreement
            # between the three string types. That is why the signature header can
            # hold a BIN MD5 where the main header's tag 1004 would be an i18n string.
            if (self.kind == "header" and tag_type in TYPE_SIZE and tag in TAG_TYPES
                    and TAG_TYPES[tag] != tag_type
                    and not (tag_type in STRING_TYPES and TAG_TYPES[tag] in STRING_TYPES)):
                self.problems.append(
                    f"{label}: type {tag_type}, but rpm writes this tag as type "
                    f"{TAG_TYPES[tag]} and rejects a type its own table does not have"
                )
            if offset < end:
                self.problems.append(
                    f"{label}: data at {offset} overlaps the previous tag, which ends at {end}"
                )
            if tag < RPMTAG_HEADERI18NTABLE:
                self.problems.append(f"{label}: tag below {RPMTAG_HEADERI18NTABLE}, the first rpm allows")
            if tag_type not in TYPE_SIZE:
                self.problems.append(f"{label}: unknown type {tag_type}")
                continue
            if count < 1 or count > self.dl:
                self.problems.append(f"{label}: count {count} outside the range 1..{self.dl}")
                continue
            if tag_type != 7 and count & ~ARRAY_MAX:
                self.problems.append(f"{label}: array count {count} is more than rpm allows")
            if offset % TYPE_ALIGNMENT[tag_type]:
                self.problems.append(
                    f"{label}: data offset {offset} is not aligned to {TYPE_ALIGNMENT[tag_type]}, "
                    f"which rpm requires for type {tag_type}"
                )
            if offset > self.dl:
                self.problems.append(f"{label}: data offset {offset} is past the region data")
                continue
            try:
                length = data_length(self.data, offset, tag_type, count, self.dl)
            except Problem as error:
                self.problems.append(f"{label}: {error}")
                continue
            if length <= 0:
                self.problems.append(f"{label}: data of length {length}, rpm rejects empty data")
            if self.rdl and offset + length > self.rdl - REGION_TAG_COUNT and offset < self.rdl:
                self.problems.append(
                    f"{label}: data at {offset} runs {offset + length - (self.rdl - REGION_TAG_COUNT)} "
                    f"byte(s) into the 16-byte region trailer"
                )
            entry["length"] = length
            end = max(end, offset + length)
        self.tags_by_number = {entry["tag"]: entry for entry in self.entries[1:]}

    def raw(self, tag: int) -> bytes | None:
        entry = self.tags_by_number.get(tag)
        if entry is None:
            return None
        return self.data[entry["offset"]:entry["offset"] + entry.get("length", entry["count"])]

    def text(self, tag: int) -> str | None:
        blob = self.raw(tag)
        return blob.split(b"\0", 1)[0].decode("utf-8", "replace") if blob is not None else None

    def numbers(self, tag: int) -> list[int] | None:
        entry = self.tags_by_number.get(tag)
        if entry is None or entry["type"] not in TYPE_CODE:
            return None
        return list(struct.unpack(">" + TYPE_CODE[entry["type"]] * entry["count"], self.raw(tag)))

    def strings(self, tag: int) -> list[str] | None:
        blob = self.raw(tag)
        if blob is None:
            return None
        return [item.decode("utf-8", "replace") for item in blob.split(b"\0")[:-1]]

    def describe(self, wanted: list[str] | None = None) -> None:
        for entry in self.entries:
            tag = entry["tag"]
            name = self.names.get(tag, "(region tag)" if tag == self.region_tag else "(unnamed)")
            if wanted and name.upper() not in wanted:
                continue
            if entry is self.entries[0]:
                print(f"    {tag:>5} {name:<20} region trailer, index length in its offset")
                continue
            if entry["type"] in STRING_TYPES:
                shown = self.text(tag) if entry["type"] == 6 else self.strings(tag)
                if isinstance(shown, list):
                    shown = f"{shown[:3]} ... {entry['count']} values" if len(shown) > 3 else shown
            elif entry["type"] == 7:
                blob = self.raw(tag) or b""
                shown = blob[:24].hex() + (f"... {len(blob)} bytes" if len(blob) > 24 else "")
            else:
                values = self.numbers(tag) or []
                shown = values if len(values) <= 4 else f"{values[:3]} ... {entry['count']} values"
            print(f"    {tag:>5} {name:<20} type {entry['type']} count {entry['count']:<7} {shown}")


def read(path: pathlib.Path) -> tuple[Region, Region, bytes]:
    """Locate the two regions and the payload using only what the file declares."""
    blob = path.read_bytes()
    if blob[:4] != LEAD_MAGIC:
        raise Problem(f"lead magic: BAD, found {blob[:4].hex()}, not {LEAD_MAGIC.hex()}")
    name = blob[10:76].split(b"\0", 1)[0].decode("utf-8", "replace")
    signature_type = struct.unpack(">h", blob[84:86])[0]
    print(f"{path.name}: {len(blob)} bytes, the lead calls it {name!r}, signature type {signature_type}")

    signature = Region(blob, 96, RPMTAG_HEADERSIGNATURES, "signature")
    # rpm pads a signature region so that what follows it is eight-byte aligned, and
    # pads nothing after the main header: the payload starts where its counts say.
    pad = (-signature.end) % 8
    header = Region(blob, signature.end + pad, RPMTAG_HEADERIMMUTABLE, "header")
    payload = blob[header.end:]
    for region, label in ((signature, "signature header"), (header, "main header")):
        if region.problems:
            print(f"[fail] {label} at {region.offset}:")
            for problem in region.problems:
                print(f"         {problem}")
        else:
            print(f"[ok]   {label} at {region.offset}: {region.il} tags, {region.dl} data bytes, "
                  f"{region.end - region.offset} bytes total")
    print(f"       payload at {header.end}, {len(payload)} bytes")
    return signature, header, payload


def verify_digests(path: pathlib.Path, signature: Region, header: Region, payload: bytes) -> int:
    """What rpm's headerCheck does: digest what was read, then believe the claims."""
    header_bytes = path.read_bytes()[header.offset:header.end]
    claims = {
        "SHA256HEADER": (signature.text(273), hashlib.sha256(header_bytes).hexdigest()),
        "SHA1HEADER": (signature.text(269), hashlib.sha1(header_bytes).hexdigest()),
        "SIGMD5": ((signature.raw(1004) or b"").hex() or None,
                   hashlib.md5(header_bytes + payload).hexdigest()),
        "SIGSIZE": ((signature.numbers(1000) or [None])[0], len(header_bytes) + len(payload)),
    }
    failures = 0
    for name, (claimed, actual) in claims.items():
        if claimed is None:
            print(f"[info] {name}: not carried (rpm reports digests as unknown, which is honest)")
        elif claimed != actual:
            print(f"[fail] {name}: the package says {claimed}, the bytes say {actual}")
            failures += 1
        else:
            print(f"[ok]   {name}: {claimed}")
    archive = (signature.numbers(1007) or [None])[0]
    print(f"[info] reserved space {len(signature.raw(1008) or b'')} bytes, "
          f"uncompressed payload recorded as {archive}")
    return failures


def verify_payload(header: Region, signature: Region, payload: bytes) -> int:
    """Decompress the payload, find its end, and check what the main header claims."""
    failures = 0
    form = header.text(1124) or "cpio"
    compressor = header.text(1125) or "gzip"
    if form != "cpio":
        print(f"[fail] PAYLOADFORMAT is {form!r}, rpm only installs cpio payloads")
        return 1
    try:
        if compressor == "xz":
            raw = lzma.decompress(payload)
        elif compressor == "gzip":
            raw = gzip.decompress(payload)
        elif compressor == "zstd":
            raw = subprocess.run(["zstd", "-dc"], input=payload, check=True,
                                 capture_output=True).stdout
        else:
            raise Problem(f"unknown payload compressor {compressor!r}")
    except (lzma.LZMAError, gzip.BadGzipFile, subprocess.CalledProcessError, Problem) as error:
        print(f"[fail] payload does not decompress ({compressor}): {error}")
        return 1

    # rpm reads the archive record by record, so the end is wherever the last record
    # says it is. A newc record is 110 bytes of header (magic plus thirteen 8-hex-digit
    # fields: inode, mode, uid, gid, nlink, mtime, size, the four device numbers, the
    # name length and the checksum), then the name padded so header plus name lands on
    # a multiple of four, then the file data padded to 512. rpm's trailer record claims
    # no data, which leaves its own four-byte padding as the last thing in the payload.
    start = raw.rfind(b"070701")
    trailer_ok = False
    if start >= 0 and raw[start:start + 11] == b"07070100000":
        fields = raw[start + 6:start + 110]
        values = [int(chunk, 16) for chunk in (fields[i:i + 8] for i in range(0, 104, 8))]
        filesize, namesize = values[6], values[11]
        end = start + 110 + namesize + filesize
        end += (-end) % 4
        trailer_ok = (raw[start + 110:start + 120] == b"TRAILER!!!"
                      and end == len(raw)
                      and raw[start + 120:end].strip(b"\0") == b"")
    members = raw.count(b"070701") - 1 if start >= 0 else -1
    print(f"[ok]   payload: {compressor}, {len(payload)} compressed, {len(raw)} uncompressed, "
          f"{members} archive members")
    if not trailer_ok:
        print("[fail] the cpio payload does not end with rpm's TRAILER!!! record and padding")
        failures += 1

    claimed = header.text(5092)
    algorithm = (header.numbers(5093) or [None])[0]
    if claimed:
        name = DIGEST_ALGOS.get(algorithm or 0)
        if name is None:
            print(f"[fail] PAYLOADDIGESTALGO {algorithm} is not an algorithm rpm knows")
            failures += 1
        else:
            # rpm digests the payload as it sits in the file, compressed.
            actual = hashlib.new(name, payload).hexdigest()
            if claimed != actual:
                print(f"[fail] PAYLOADDIGEST ({name}): the package says {claimed}, the bytes say {actual}")
                failures += 1
            else:
                print(f"[ok]   PAYLOADDIGEST ({name}): {claimed}")
    archive = (signature.numbers(1007) or [None])[0]
    if archive is not None and archive != len(raw):
        print(f"[fail] the signature header records {archive} uncompressed bytes, "
              f"the payload decompresses to {len(raw)}")
        failures += 1
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--tags", default="", help="comma-separated tag names to print from the main header")
    parser.add_argument("--all-tags", action="store_true", help="print every tag of both regions")
    parser.add_argument("--strict", action="store_true",
                        help="treat warnings - tags rpm would silently ignore - as failures")
    args = parser.parse_args()

    try:
        signature, header, payload = read(args.package)
    except Problem as error:
        print(f"[fail] {error}")
        print(f"[fail] {args.package.name}: not an rpm package (rpm stops reading here too)")
        return 1

    failures = verify_digests(args.package, signature, header, payload)
    failures += verify_payload(header, signature, payload)

    # rpm only ever looks for the tags in lib/rpmvs.cc's table, so a tag outside it is
    # not a value anybody can read: rpm dumps it and moves on. That is how a digest at
    # a made-up tag number looks like a signed package and verifies as an unsigned one.
    unknown = sorted({entry["tag"] for entry in signature.entries
                      if entry["tag"] not in RPM_KNOWN_SIGNATURE_TAGS})
    for tag in unknown:
        print(f"[warn] signature header carries tag {tag}, which rpm has no table entry "
              f"for: it will ignore it")

    if args.all_tags:
        print("signature header:")
        signature.describe()
        print("main header:")
        header.describe()
    elif args.tags:
        wanted = [item.strip().upper() for item in args.tags.split(",") if item.strip()]
        print("main header:")
        header.describe(wanted)

    for region in (signature, header):
        failures += len(region.problems)
    if args.strict:
        failures += len(unknown)
    print("[ok] the container satisfies rpm's reader checks" if failures == 0
          else f"[fail] {failures} problem(s) rpm's reader would not accept")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
