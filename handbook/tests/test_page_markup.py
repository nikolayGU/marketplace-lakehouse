"""Markup rules of the handbook's own pages (`docs/**/*.md`).

1. A table row carries no `<word...>` outside backticks: Markdown reads it as an HTML tag and the
   browser drops the text (`lake_ro.gold.<table>`). Only the tags in ALLOWED_TAGS stand there on
   purpose.
2. A diagram image `![...](x.svg)` leads to the full-size SVG: the image is itself a link
   (`[![...](x.svg)](x.svg)`), or a link to the same SVG sits in the same paragraph or the next
   one. Pictures squeezed into the text column are unreadable without it.
"""

import re
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[1] / "docs"
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
TAG = re.compile(r"</?([A-Za-z][\w:-]*)")
ALLOWED_TAGS = {
    "br",
    "wbr",
    "code",
    "kbd",
    "sub",
    "sup",
    "span",
    "a",
    "img",
    "b",
    "i",
    "em",
    "strong",
}
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+\.svg)(?:\s+\"[^\"]*\")?\)")
LINK_TARGET = re.compile(
    r"\]\(([^)\s]+\.svg)(?:\s+\"[^\"]*\")?\)|\b(?:href|data)=[\"']([^\"']+\.svg)"
)


def own_pages() -> list[Path]:
    return sorted(DOCS.rglob("*.md"))


def lines_outside_fences(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            out.append((number, line))
    return out


def raw_tags_in_table_rows(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for number, line in lines_outside_fences(text):
        if not line.lstrip().startswith("|"):
            continue
        for match in TAG.finditer(CODE_SPAN.sub("", line)):
            if match.group(1).lower() not in ALLOWED_TAGS:
                hits.append((number, match.group(0) + ">"))
    return hits


def paragraphs(text: str) -> list[tuple[int, str]]:
    """Blank-line separated blocks outside code fences as (first line number, text)."""
    blocks: list[tuple[int, str]] = []
    current: list[str] = []
    start = 0
    for number, line in lines_outside_fences(text):
        if line.strip():
            if not current:
                start = number
            current.append(line)
        elif current:
            blocks.append((start, "\n".join(current)))
            current = []
    if current:
        blocks.append((start, "\n".join(current)))
    return blocks


def norm(target: str) -> str:
    return target.split("#")[0].removeprefix("./")


def unlinked_diagram_images(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    blocks = paragraphs(text)
    for index, (start, block) in enumerate(blocks):
        for image in IMAGE.finditer(block):
            target = norm(image.group(1))
            wrapped = block[: image.start()].endswith("[") and block[image.end() :].startswith("](")
            scope = block + "\n" + (blocks[index + 1][1] if index + 1 < len(blocks) else "")
            linked = any(
                norm(m.group(1) or m.group(2)) == target
                for m in LINK_TARGET.finditer(scope.replace(image.group(0), ""))
            )
            if not (wrapped or linked):
                hits.append((start, image.group(1)))
    return hits


def test_raw_tag_in_a_table_row_is_caught() -> None:
    text = "| a | b |\n|---|---|\n| x | lake_ro.gold.<table> |\n"
    assert raw_tags_in_table_rows(text) == [(3, "<table>")]


def test_raw_tag_check_leaves_code_spans_fences_prose_and_allowed_tags() -> None:
    text = (
        "| x | `lake_ro.gold.<table>` and ``a <b> c`` | line<br>two |\n"
        "Prose with <table> is not a table row.\n"
        "```\n| fenced <tag> |\n```\n"
    )
    assert raw_tags_in_table_rows(text) == []


def test_unlinked_diagram_image_is_caught() -> None:
    assert unlinked_diagram_images("Text\n\n![Map](../d1/x.svg)\n\nMore.\n") == [(3, "../d1/x.svg")]


def test_diagram_image_with_a_link_to_the_same_svg_passes() -> None:
    wrapped = "[![Map](../d1/x.svg)](../d1/x.svg)\n"
    same_paragraph = "![Map](../d1/x.svg) [Open full size](../d1/x.svg)\n"
    next_paragraph = "![Map](../d1/x.svg)\n\n[Open full size](../d1/x.svg)\n"
    for text in (wrapped, same_paragraph, next_paragraph):
        assert unlinked_diagram_images(text) == [], text


def test_link_to_another_svg_or_a_later_paragraph_does_not_count() -> None:
    assert unlinked_diagram_images("![Map](a.svg) [x](b.svg)\n")
    assert unlinked_diagram_images("![Map](a.svg)\n\ntext\n\n[x](a.svg)\n")


@pytest.mark.parametrize("page", own_pages(), ids=lambda p: p.relative_to(DOCS).as_posix())
def test_no_raw_tags_in_table_rows(page: Path) -> None:
    assert raw_tags_in_table_rows(page.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("page", own_pages(), ids=lambda p: p.relative_to(DOCS).as_posix())
def test_diagram_images_lead_to_full_size(page: Path) -> None:
    assert unlinked_diagram_images(page.read_text(encoding="utf-8")) == []
