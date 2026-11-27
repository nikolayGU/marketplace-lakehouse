"""Add target="_top" to every anchor of a rendered diagram SVG.

Usage: python handbook/tools/svg_links.py <file.svg> [...]

d2 writes `<a href=...>` without a target. The page embeds the SVG with an `object` tag, so
a link without a target would open inside the object. The rewrite is idempotent: an anchor that
already has a target is left alone.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ANCHOR = re.compile(r"<a(?=[\s>])([^>]*)>")


def add_target_top(svg: str) -> str:
    def sub(match: re.Match[str]) -> str:
        attrs = match.group(1)
        if re.search(r"\starget\s*=", attrs):
            return match.group(0)
        return f'<a target="_top"{attrs}>'

    return ANCHOR.sub(sub, svg)


def main(argv: list[str] | None = None) -> int:
    for name in argv if argv is not None else sys.argv[1:]:
        path = Path(name)
        text = path.read_text(encoding="utf-8")
        fixed = add_target_top(text)
        if fixed != text:
            path.write_text(fixed, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
