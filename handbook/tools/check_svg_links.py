"""Check the relative links inside the SVG files of the built site.

Usage: python handbook/tools/check_svg_links.py <site dir>

lychee reads HTML and Markdown, not SVG, so the `href` and `xlink:href` of the anchors in the
diagram SVGs are checked here: a relative target must exist in the site (a file, or a folder with
an index.html). External links (any scheme), fragments and data URIs are not checked.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

HREF = re.compile(r'\b(?:xlink:)?href="([^"]*)"')


def check(site: Path) -> list[str]:
    problems: list[str] = []
    for svg in sorted(site.rglob("*.svg")):
        seen: set[str] = set()
        for href in HREF.findall(svg.read_text(encoding="utf-8", errors="replace")):
            if (
                href in seen
                or not href
                or href.startswith("#")
                or re.match(r"[a-z][\w+.-]*:", href)
            ):
                continue
            seen.add(href)
            path = unquote(re.split(r"[#?]", href)[0])
            target = (svg.parent / path).resolve()
            if not (target.is_file() or (target / "index.html").is_file()):
                problems.append(f"{svg.relative_to(site)}: broken link {href}")
    return problems


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("usage: check_svg_links.py <site dir>", file=sys.stderr)
        return 2
    problems = check(Path(args[0]).resolve())
    for problem in problems:
        print(f"check_svg_links: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
