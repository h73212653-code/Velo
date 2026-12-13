#!/usr/bin/env python3
"""Check that every Velo patch still applies to a pristine checkout.

Velo has no branch of brave-core: each change is an exact upstream snippet plus
its replacement, applied by scripts/apply-velo.py. A snippet that no longer
matches the pinned sources fails quietly in a fresh checkout, so the release
anyone downloads would have been built from code nobody patched.

Two checks, run against the commits pinned in config/brave-core.ref:

  classify  every patch's upstream snippet must exist in the pristine sources
            and its replacement must be in the working tree
  --replay  rebuild the patched files in a sandbox from pristine sources and
            diff them byte for byte against the working tree

statuses reported by classify:
  clean    snippet in pristine, replacement in the tree
  pending  snippet in pristine, but the change is not in the tree (apply it)
  drift    the change is in the tree, but its snippet no longer matches upstream
  absent   the target file does not exist in the pinned sources
  external the target file lives outside the pinned checkouts

Usage:
  scripts/check-patches.py [--verbose]
  scripts/check-patches.py --replay      # also reproduce the tree in a sandbox
Exits non-zero if any patch is pending or has drifted, or with --replay if the
sandbox build does not match the working tree.
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import importlib.util
import io
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
BRAVE_DIR = SRC_DIR / "brave"
APPLY_VELO = ROOT_DIR / "scripts" / "apply-velo.py"


def load_apply_velo():
    spec = importlib.util.spec_from_file_location("apply_velo", APPLY_VELO)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@dataclass
class Record:
    path: Path
    status: str
    note: str


def repo_for(path: Path) -> Path | None:
    """Return the git root that owns path, or None if it is outside the checkouts."""
    try:
        path.relative_to(SRC_DIR)
    except ValueError:
        return None
    if path == BRAVE_DIR or BRAVE_DIR in path.parents:
        return BRAVE_DIR
    return SRC_DIR


def brave_patch(rel: str) -> Path | None:
    """The brave-core patch for an upstream file, named with dashes for slashes."""
    candidate = BRAVE_DIR / "patches" / (rel.replace("/", "-") + ".patch")
    return candidate if candidate.exists() else None


def pristine_text(repo: Path, path: Path) -> str | None:
    """Contents path would have in a fresh checkout, or None if it is new.

    A fresh checkout is `gclient sync` plus brave's own rewrites of Chromium:
    everything in brave-core/patches/ is applied to the upstream tree, so a
    Chromium file on disk already carries Brave's edits (usually macro hooks
    named BRAVE_<FILE>_<SYMBOL>). Velo's patches are compared against that
    state, not against bare upstream, otherwise Brave's own edits look like
    drift. chromium_src/ copies are compiled in place of upstream files but
    never change them on disk, so they are not part of this.
    """
    rel = str(path.relative_to(repo))
    out = subprocess.run(
        ["git", "-C", str(repo), "show", f"HEAD:{rel}"],
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        return None
    base = out.stdout

    if repo == SRC_DIR:
        patch_file = brave_patch(rel)
        if patch_file is not None:
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(base, encoding="utf-8")
                patched = subprocess.run(
                    ["patch", "-p1", "--quiet", "-i", str(patch_file)],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                )
                if patched.returncode != 0:
                    return None
                return target.read_text(encoding="utf-8")
    return base


def classify(path: Path, old: str, new: str) -> Record:
    repo = repo_for(path)
    if repo is None:
        return Record(path, "external", "outside the pinned checkouts")

    base = pristine_text(repo, path)
    if base is None:
        return Record(path, "absent", "not in the pinned source")

    try:
        current = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        current = ""

    applied = new in current
    applies = old in base

    if applies and applied:
        return Record(path, "clean", "applies to pristine and is in the tree")
    if applies:
        return Record(path, "pending", "snippet present upstream but not applied here")
    if applied:
        return Record(path, "drift", "applied here, but its snippet no longer matches upstream")
    return Record(path, "drift", "neither applied nor applicable")


def collect_patches(module) -> list[tuple[Path, str, str]]:
    """The ordered patch table from scripts/apply-velo.py, without touching files."""
    patches: list[tuple[Path, str, str]] = []

    def recorder(file_path, old, new, *, dry_run=False, required=True):
        patches.append((Path(file_path), old, new))
        return False

    real = module.replace_once
    module.replace_once = recorder
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            module.apply_velo(BRAVE_DIR, dry_run=True)
    finally:
        module.replace_once = real
    return patches


def show(path: Path) -> str:
    return str(path.relative_to(SRC_DIR)) if SRC_DIR in path.parents else str(path)


def replay(module, patches: list[tuple[Path, str, str]], sandbox: Path) -> int:
    """Rebuild the patched files in a sandbox and diff them against the tree.

    A snippet can exist upstream and in the tree and still be wrong: applied in
    another order, applied twice, or an older version of the code that was later
    edited by hand without updating the patch. This replays the whole table onto
    pristine sources, so what a fresh checkout would build is what the release
    was built from.
    """
    real_replace = module.replace_once

    def text_only(file_path, old, new, *, dry_run=False, required=True):
        try:
            return real_replace(file_path, old, new, dry_run=dry_run, required=required)
        except UnicodeDecodeError:  # binary asset rather than patchable text
            print(f"[skip] {file_path}: binary file")
            return False

    module.replace_once = text_only
    mismatches = 0
    try:
        staged: list[tuple[Path, Path]] = []
        for path in dict.fromkeys(p for p, _, _ in patches):
            repo = repo_for(path)
            if repo is None:
                continue
            base = pristine_text(repo, path)
            if base is None:
                continue
            if repo == BRAVE_DIR:
                dest = sandbox / "src" / "brave" / path.relative_to(BRAVE_DIR)
            else:
                dest = sandbox / "src" / path.relative_to(SRC_DIR)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(base, encoding="utf-8")
            staged.append((path, dest))

        # apply-velo also copies branding assets, and it insists the theme
        # directories it writes into exist.
        theme = sandbox / "src" / "brave" / "app" / "theme"
        for rel in (
            "brave",
            "brave/linux",
            "default_100_percent/brave",
            "default_200_percent/brave",
        ):
            (theme / rel).mkdir(parents=True, exist_ok=True)

        logs = io.StringIO()
        with contextlib.redirect_stdout(logs):
            module.apply_velo(sandbox / "src" / "brave", dry_run=False)

        for path, built in staged:
            if not built.exists():
                continue
            try:
                tree = path.read_text(encoding="utf-8")
            except (FileNotFoundError, UnicodeDecodeError):
                continue
            result = built.read_text(encoding="utf-8")
            if result == tree:
                continue
            mismatches += 1
            print(f"[mismatch] {show(path)}")
            diff = difflib.unified_diff(
                result.splitlines(keepends=True),
                tree.splitlines(keepends=True),
                fromfile="fresh checkout + patches",
                tofile="working tree",
                n=2,
            )
            for line in list(diff)[:40]:
                print("   ", line.rstrip("\n"))
    finally:
        module.replace_once = real_replace

    if mismatches:
        print(
            f"\n[fail] {mismatches} file(s) in the working tree differ from a fresh "
            "checkout plus patches.\n       Re-run scripts/apply-velo.py, or update "
            "the patch table to match the tree.",
            file=sys.stderr,
        )
        return 1

    print("[ok] a fresh checkout plus apply-velo.py reproduces the working tree")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.splitlines()[10:]),
    )
    parser.add_argument("--verbose", action="store_true", help="list clean patches too")
    parser.add_argument(
        "--replay",
        action="store_true",
        help="also rebuild the patched files in a sandbox and diff them against "
        "the working tree",
    )
    args = parser.parse_args()

    if not BRAVE_DIR.exists():
        print(f"[error] {BRAVE_DIR} missing. Run ./scripts/init.sh first.", file=sys.stderr)
        return 1

    module = load_apply_velo()
    patches = collect_patches(module)
    records = [classify(path, old, new) for path, old, new in patches]

    order = {"clean": 0, "pending": 1, "drift": 2, "absent": 3, "external": 4}
    records.sort(key=lambda r: (order.get(r.status, 9), str(r.path)))

    counts: dict[str, int] = {}
    for record in records:
        counts[record.status] = counts.get(record.status, 0) + 1

    print(f"[info] checked {len(records)} patches against the pinned checkouts")
    for status in ("clean", "pending", "drift", "absent", "external"):
        if counts.get(status):
            print(f"  {status:8} {counts[status]}")

    for record in records:
        if record.status == "clean" and not args.verbose:
            continue
        print(f"[{record.status}] {show(record.path)}: {record.note}")

    broken = counts.get("pending", 0) + counts.get("drift", 0)
    if broken:
        print(
            f"\n[fail] {broken} patch(es) would not reproduce the released binary.\n"
            "       Update the snippet in scripts/apply-velo.py to match the pinned "
            "sources.",
            file=sys.stderr,
        )
        return 1

    print("[ok] every patch applies to the pinned sources")

    if args.replay:
        with tempfile.TemporaryDirectory(prefix="velo-replay-") as tmp:
            return replay(module, patches, Path(tmp))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
