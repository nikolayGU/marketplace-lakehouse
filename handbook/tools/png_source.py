"""Make the d2 source for the post PNG of a diagram folder: the enterprise style, no logos.

Usage: python handbook/tools/png_source.py <folder/enterprise.d2> <out dir>
       python handbook/tools/png_source.py --plain <folder/dark.d2 or sketch.d2>

Everything that exists only for the site SVG lives in two files of a diagram folder: `icons.d2`
(logos, project links, the click legend, the line about trademarks) and `links.d2` (links to
pages and tooltips of nodes). The PNG for posts is built without both: for enterprise.d2 the
copy written under <out dir> (outside docs/) lacks the `...@icons` and `...@links` imports and
has the other imports rewritten relative to the copy; its path is printed. A folder with
neither file prints the original path. Every other imported file (model.d2, styles) is scanned
for `icon:`, `link:`, `tooltip:` and "Click" and the run fails when one is found. `--plain` does
the same check for dark.d2 and sketch.d2, which must import neither overlay.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

IMPORT = re.compile(r"^(\s*)\.\.\.@(\S+)\s*$")
SITE_ONLY = ("icons", "links")
SITE_CONTENT = re.compile(r"\bicon:|\blink:|\btooltip:|Click")


def imported_files(d2: Path, seen: set[Path] | None = None) -> list[Path]:
    """Files imported by `d2` with `...@x`, recursively (x.d2, or x when it names a .d2)."""
    seen = seen if seen is not None else set()
    found: list[Path] = []
    for line in d2.read_text(encoding="utf-8").splitlines():
        match = IMPORT.match(line)
        if not match:
            continue
        target = (d2.parent / match.group(2)).resolve()
        target = target if target.suffix == ".d2" else target.with_suffix(".d2")
        if target.is_file() and target not in seen:
            seen.add(target)
            found.append(target)
            found += imported_files(target, seen)
    return found


def site_content(d2: Path, skip_overlays: bool) -> list[str]:
    """Lines with site-only content in `d2` itself and its imports (overlays skipped if asked)."""
    problems: list[str] = []
    for path in [d2, *imported_files(d2)]:
        if skip_overlays and path.stem in SITE_ONLY:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if SITE_CONTENT.search(line):
                problems.append(f"{path.name}: {line.strip()!r}")
    return problems


def plain(d2: Path) -> Path:
    """dark.d2 and sketch.d2: no overlay import and no site-only content anywhere."""
    d2 = d2.resolve()
    for line in d2.read_text(encoding="utf-8").splitlines():
        match = IMPORT.match(line)
        if match and Path(match.group(2)).stem in SITE_ONLY:
            raise ValueError(f"{d2.name} imports {match.group(2)}: the PNG carries no overlays")
    problems = site_content(d2, skip_overlays=False)
    if problems:
        raise ValueError(f"{d2}: site-only content: {problems}")
    return d2


def png_source(enterprise: Path, out_dir: Path) -> Path:
    enterprise = enterprise.resolve()
    folder = enterprise.parent
    problems = site_content(enterprise, skip_overlays=True)
    if problems:
        raise ValueError(f"{enterprise}: site-only content outside the overlays: {problems}")
    if not any((folder / f"{name}.d2").is_file() for name in SITE_ONLY):
        return enterprise
    target_dir = out_dir.resolve() / folder.name
    target_dir.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for line in enterprise.read_text(encoding="utf-8").splitlines():
        match = IMPORT.match(line)
        if match and Path(match.group(2)).name in SITE_ONLY:
            continue
        if match:
            rel = os.path.relpath(folder / match.group(2), target_dir)
            line = f"{match.group(1)}...@{rel}"
        elif SITE_CONTENT.search(line):
            raise ValueError(
                f"{enterprise}: site-only content outside icons.d2 and links.d2: {line.strip()!r}"
            )
        lines.append(line)
    out = target_dir / "enterprise.d2"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) == 2 and args[0] == "--plain":
        print(plain(Path(args[1])))
        return 0
    if len(args) != 2:
        print("usage: png_source.py <folder/enterprise.d2> <out dir>", file=sys.stderr)
        return 2
    print(png_source(Path(args[0]), Path(args[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
