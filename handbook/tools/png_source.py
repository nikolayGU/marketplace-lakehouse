"""Make the d2 source for the post PNG of a diagram folder: the enterprise style, no logos.

Usage: python handbook/tools/png_source.py <folder/enterprise.d2> <out dir>
       python handbook/tools/png_source.py --plain <folder/dark.d2 or sketch.d2>

Everything that exists only for the site SVG lives in two files of a diagram folder: `icons.d2`
(logos, project links, the click legend, the line about trademarks) and `links.d2` (links to
pages and tooltips of nodes). The PNG for posts is built without both. The checks read raw lines
and are strict on purpose: a false alarm is a loud build error, a miss silently puts logos and
clicks into the post images.

- An overlay is found by the file an import points to (`icons/`, `./icons`, `icons.legend` all
  mean icons.d2), plus a raw match of `@icons` or `@links` anywhere in a line. Any such line in
  any scanned file is refused with "overlay import not allowed here", comments and labels
  included. The one exception is a line of enterprise.d2 that is a whole-line spread of an
  overlay (`...@icons`, `...@ icons`, `...@./icons/`, a trailing comment is fine): the copy
  written under <out dir> (outside docs/) lacks it.
- In enterprise.d2 every other import must be a whole-line spread of a file (`...@model`): the
  copy rewrites it relative to the copy and keeps the indent. Other import forms are refused.
- Every file imported (spread or map import, recursively) is scanned for the keys `icon`, `link`,
  `tooltip` and the text "click" in any case, even inside a word. In enterprise mode the overlay
  files themselves are not scanned: their only legal import is the spread line that is dropped.
- A folder with neither overlay file prints the original path. `--plain` runs the same scan for
  dark.d2 and sketch.d2 with no exception: they must import neither overlay.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

SITE_ONLY = ("icons", "links")
SITE_CONTENT = re.compile(r"\b(?:icon|link|tooltip)\s*:|(?i:click)")
OVERLAY = re.compile(r"""@\s*["']?(?:[^\s;"'#{}]*/)?(?:icons|links)(?=$|[\s.;"'#}/])""")
ANY_IMPORT = re.compile(r"""(?:\.\.\.|:)\s*@\s*["']?([^\s;"'#{}]+)""")
WHOLE_LINE_SPREAD = re.compile(r"""^(\s*)\.\.\.@\s*([^\s;"'#{}]+)\s*(?:#.*)?$""")


def resolve_import(folder: Path, raw: str) -> Path:
    """The file an import points to: x.d2, or x when it names a .d2 (`icons/` is icons.d2)."""
    target = (folder / raw).resolve()
    return target if target.suffix == ".d2" else target.with_suffix(".d2")


def is_overlay(folder: Path, raw: str) -> bool:
    return resolve_import(folder, raw).stem in SITE_ONLY


def imports_overlay(folder: Path, line: str) -> bool:
    """True when the line imports an overlay by its target file or mentions one as `@icons`."""
    if OVERLAY.search(line):
        return True
    return any(is_overlay(folder, m.group(1)) for m in ANY_IMPORT.finditer(line))


def droppable(folder: Path, line: str) -> bool:
    """True for the one overlay form the PNG copy can cut out: a whole-line spread."""
    match = WHOLE_LINE_SPREAD.match(line)
    return match is not None and is_overlay(folder, match.group(2))


def imported_files(d2: Path, seen: set[Path] | None = None) -> list[Path]:
    """Files imported by `d2` (`...@x` or `m: @x`), recursively."""
    seen = seen if seen is not None else set()
    found: list[Path] = []
    for line in d2.read_text(encoding="utf-8").splitlines():
        for match in ANY_IMPORT.finditer(line):
            target = resolve_import(d2.parent, match.group(1))
            if target.is_file() and target not in seen:
                seen.add(target)
                found.append(target)
                found += imported_files(target, seen)
    return found


def site_content(d2: Path, skip_overlays: bool) -> list[str]:
    """Site-only lines in `d2` and its imports.

    With skip_overlays (enterprise.d2) the overlay files are not scanned and a whole-line spread
    of an overlay written in `d2` itself is allowed; any other overlay import is a problem.
    """
    problems: list[str] = []
    for path in [d2, *imported_files(d2)]:
        if skip_overlays and path.stem in SITE_ONLY:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if imports_overlay(path.parent, line):
                if not (skip_overlays and path == d2 and droppable(path.parent, line)):
                    problems.append(
                        f"{path.name}: overlay import not allowed here {line.strip()!r}"
                    )
            elif SITE_CONTENT.search(line):
                problems.append(f"{path.name}: {line.strip()!r}")
    return problems


def plain(d2: Path) -> Path:
    """dark.d2 and sketch.d2: no overlay import and no site-only content anywhere."""
    d2 = d2.resolve()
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
        match = WHOLE_LINE_SPREAD.match(line)
        if match and is_overlay(folder, match.group(2)):
            continue
        if match:
            rel = os.path.relpath(folder / match.group(2), target_dir)
            line = f"{match.group(1)}...@{rel}"
        elif ANY_IMPORT.search(line):
            raise ValueError(
                f"{enterprise}: only whole-line spread imports are rewritten for the PNG copy: "
                f"{line.strip()!r}"
            )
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
