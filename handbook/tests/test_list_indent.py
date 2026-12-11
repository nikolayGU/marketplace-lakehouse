"""A block inside a list item is indented by 4 spaces (Python-Markdown), not by 1 to 3.

Zensical builds Markdown with Python-Markdown. It keeps a paragraph, a code block or a nested list
inside a list item after a blank line only when the block is indented by 4 spaces. With 1 to 3 the
item ends: a code fence drops out of the list and the next marker joins the paragraph above it or
starts a new list (`<ol>` is split, `<pre>` sits outside). The rendering is silent, so the source
is checked. Indent is counted after `expandtabs(4)`, in all rules. A marker is `1.` (digits and a
dot) or `-`, `*`, `+` followed by a space; Python-Markdown does not take `1)` for one.

Checked: every tracked `handbook/docs/**/*.md`. A hit prints `path:line`.

Rule 1, `list_indent_problems`: an item starts at a marker in column 0 and lasts until the first
non-blank line in column 0. Inside it, the first line after a blank line is an error if it has 1
to 3 leading spaces. A fence that opens inside an item is checked on its opening line, and a
non-blank line inside it (or its closing line) with less indent than the opening line is an error:
the fence drops out of the list (a closing line in column 0 leaves the list whole and turns the
fence into inline code). A fence that opens in column 0 (``` or ~~~, closed by the same
character, not shorter) is skipped as a whole.

Rule 2, `list_gap_problems`: a marker in column 0 is an error when an earlier blank line already
occurred inside the previous item and the line right above the marker is non-blank and indented
(a paragraph, or the closing fence of a block). Python-Markdown then reads the marker line as a
continuation of that block, and the following items merge into one paragraph. A blank line before
the marker fixes it. A dense list ("1. a", "   b", "2. c") and items in a row without blocks are
fine. Blank lines inside a fence do not count.

Rule 3, `paragraph_list_problems`: a marker in column 0 right under a non-blank column 0 line of
a paragraph is an error, the marker line is glued to the paragraph. Not a paragraph: a marker, a
heading (`#`, a setext underline), an admonition (`!!!`, `???`), a reference definition
(`[x]: `), a rule, a lazy line of a list item, a line that is one block tag (`<div ...>`,
`</div>`, `<details>`) or a comment. A table row (`|`), a quote (`>`) and a line that starts with
inline HTML are paragraphs: the marker is glued to them as well. A YAML list in front matter
would be flagged; the handbook pages have no front matter.

Not caught: a block with no blank line before it (a lazy continuation such as "   text" right
under the item line is valid), indentation inside raw HTML, a marker that is itself indented (a
list nested in a block quote or in another container), a later line of a block whose first line is
already right, and, for rule 2, a lazy column 0 line between the block and the next marker.
"""

import re
import subprocess
from pathlib import Path

import pytest
from test_translations import FENCE

REPO = Path(__file__).resolve().parents[2]
HANDBOOK = REPO / "handbook"
MARKER = re.compile(r"(?:\d+\.|[-*+])[ \t]")
BLOCK_TAGS = (
    "div|details|summary|table|thead|tbody|tr|td|th|p|pre|ul|ol|li|section|aside|figure|"
    "figcaption|blockquote|h[1-6]|hr|iframe|script|style"
)
NOT_PARAGRAPH = re.compile(
    rf"(?:#|!!!|\?\?\?|\[[^\]]+\]:\s|</?(?:{BLOCK_TAGS})\b[^>]*>\s*$|<!--|"
    r"(?:=+|-+|\*{3,}|_{3,})\s*$)"
)


def fence_of(line: str) -> str | None:
    found = FENCE.match(line)
    if found is None:
        return None
    opener = found.group(1)
    if opener[0] == "`" and opener in line[found.end() :]:
        return None
    return opener


def closes(line: str, opener: str) -> bool:
    body = line.strip()
    return bool(body) and set(body) == {opener[0]} and len(body) >= len(opener)


def rows(text: str) -> list[str]:
    return [line.expandtabs(4) for line in text.splitlines()]


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def list_indent_problems(text: str) -> list[int]:
    """Lines (from 1) that start a block with 1-3 spaces after a blank line in a list item."""
    problems: list[int] = []
    top_fence: str | None = None
    item_fence: str | None = None
    fence_indent = 0
    in_item = False
    after_blank = False
    for number, line in enumerate(rows(text), start=1):
        if top_fence is not None:
            if closes(line, top_fence):
                top_fence = None
            continue
        if item_fence is not None:
            if line.strip() and indent_of(line) < fence_indent:
                problems.append(number)
            if closes(line, item_fence):
                item_fence = None
                after_blank = False
            continue
        if not line.strip():
            after_blank = True
            continue
        indent = indent_of(line)
        if indent == 0:
            in_item = bool(MARKER.match(line))
            after_blank = False
            if not in_item:
                top_fence = fence_of(line)
            continue
        if not in_item:
            continue
        if after_blank and 1 <= indent <= 3:
            problems.append(number)
        item_fence = fence_of(line)
        fence_indent = indent
        after_blank = False
    return problems


def list_gap_problems(text: str) -> list[int]:
    """Lines (from 1) of a marker that follows an indented block with no blank line between."""
    problems: list[int] = []
    top_fence: str | None = None
    item_fence: str | None = None
    in_item = False
    item_blank = False
    above_indented = False
    for number, line in enumerate(rows(text), start=1):
        indented = bool(line.strip()) and line[0] == " "
        if top_fence is not None:
            if closes(line, top_fence):
                top_fence = None
            above_indented = False
            continue
        if item_fence is not None:
            if closes(line, item_fence):
                item_fence = None
            above_indented = indented
            continue
        if not line.strip():
            item_blank = item_blank or in_item
            above_indented = False
            continue
        if not indented:
            if MARKER.match(line):
                if in_item and item_blank and above_indented:
                    problems.append(number)
                in_item = True
                item_blank = False
            else:
                in_item = False
                top_fence = fence_of(line)
            above_indented = False
            continue
        if in_item:
            item_fence = fence_of(line)
        above_indented = True
    return problems


def paragraph_list_problems(text: str) -> list[int]:
    """Lines (from 1) of a marker in column 0 glued to a paragraph right above it."""
    problems: list[int] = []
    fence: str | None = None
    in_list = False
    paragraph_above = False
    for number, line in enumerate(rows(text), start=1):
        if fence is not None:
            if closes(line, fence):
                fence = None
            paragraph_above = False
            continue
        if not line.strip():
            in_list = False
            paragraph_above = False
        elif line[0] == " ":
            pass
        elif MARKER.match(line):
            if paragraph_above:
                problems.append(number)
            in_list = True
            paragraph_above = False
        else:
            fence = fence_of(line)
            paragraph_above = fence is None and not in_list and not NOT_PARAGRAPH.match(line)
    return problems


# ---------------------------------------------------------------- fixtures


def test_three_spaces_before_fence_after_blank() -> None:
    text = "1. Run:\n\n   ```bash\n   make x\n   ```\n2. Next\n"
    assert list_indent_problems(text) == [3]


def test_two_spaces_before_paragraph_in_bullet() -> None:
    assert list_indent_problems("- item\n\n  more text\n") == [3]


def test_one_space_before_paragraph_in_bullet() -> None:
    assert list_indent_problems("- a\n\n b\n") == [3]


def test_paren_is_not_a_marker() -> None:
    assert list_indent_problems("1) a\n\n   b\n") == []


def test_four_spaces_is_clean() -> None:
    text = "1. Run:\n\n    ```bash\n    make x\n    ```\n\n    more\n\n2. Next\n"
    assert list_indent_problems(text) == []
    assert list_gap_problems(text) == []


def test_lazy_continuation_with_three_spaces_is_clean() -> None:
    assert list_indent_problems("1. item\n   continued\n2. next\n") == []


def test_tab_counts_as_four_spaces() -> None:
    assert list_indent_problems("- a\n\n\tb\n") == []
    assert list_indent_problems("- a\n\n \tb\n") == []
    assert list_indent_problems("- a\n\n  \n  b\n") == [4]
    assert list_gap_problems("- a\n\n\tb\n- c\n") == [4]


def test_top_level_fence_is_skipped_in_all_rules() -> None:
    text = "- item\n\n```yaml\n- a\n\n  b\n\n    c\n- d\n```\n"
    assert list_indent_problems(text) == []
    assert list_gap_problems(text) == []
    assert paragraph_list_problems("text\n\n```yaml\n- a\n```\n") == []


def test_top_level_fence_needs_closing_of_same_length() -> None:
    text = "````\n```\n- a\n\n  b\n````\n"
    assert list_indent_problems(text) == []


def test_paragraph_in_column_zero_after_list_is_clean() -> None:
    assert list_indent_problems("- item\n\nParagraph.\n\n  not a list item\n") == []


def test_nested_list_with_two_spaces_after_blank() -> None:
    assert list_indent_problems("- item\n\n  - nested\n") == [3]


def test_item_fence_content_less_indented_than_opening_is_error() -> None:
    text = "1. Run:\n\n    ```\n\n  odd\n\n    ```\n\n    after\n"
    assert list_indent_problems(text) == [5]


def test_item_fence_content_at_opening_indent_is_clean() -> None:
    assert list_indent_problems("1. Run:\n   ```\n   x\n\n   y\n   ```\n") == []


def test_marker_right_after_indented_paragraph_is_error() -> None:
    text = "1. Run:\n\n    ```\n    x\n    ```\n\n    Check: ok\n2. next\n"
    assert list_gap_problems(text) == [8]


def test_marker_after_blank_line_is_clean() -> None:
    text = "1. Run:\n\n    ```\n    x\n    ```\n\n    Check: ok\n\n2. next\n"
    assert list_gap_problems(text) == []


def test_dense_list_with_lazy_continuation_is_clean() -> None:
    assert list_gap_problems("1. a\n   b\n2. c\n- d\n- e\n") == []


def test_bullet_right_after_closing_fence_is_error() -> None:
    text = "- item\n\n    ```\n    x\n    ```\n- next\n"
    assert list_gap_problems(text) == [6]


def test_blank_inside_fence_does_not_count() -> None:
    text = "- item\n    ```\n\n    x\n    ```\n- next\n"
    assert list_gap_problems(text) == []


def test_paragraph_then_list_without_blank_is_error() -> None:
    assert paragraph_list_problems("Many side:\n- a\n- b\n") == [2]


def test_paragraph_then_blank_then_list_is_clean() -> None:
    assert paragraph_list_problems("Many side:\n\n- a\n- b\n") == []


@pytest.mark.parametrize(
    "above",
    [
        "# Title",
        "<div class='x'>",
        "</div>",
        "<details>",
        "!!! note",
        "[x]: http://a",
        "---",
        "1. a",
    ],
)
def test_list_under_non_paragraph_is_clean(above: str) -> None:
    assert paragraph_list_problems(f"{above}\n- a\n") == []


@pytest.mark.parametrize("above", ["| a | b |", "> quote", "<b>x</b> y", "<http://a> b"])
def test_list_under_table_quote_or_inline_html_is_error(above: str) -> None:
    assert paragraph_list_problems(f"{above}\n- a\n") == [2]


def test_list_inside_fence_in_paragraph_context_is_clean() -> None:
    assert paragraph_list_problems("```\ntext\n- a\n```\n") == []


def test_list_after_blank_and_paragraph_is_error() -> None:
    assert paragraph_list_problems("- a\n\nPara\n- b\n") == [4]


def test_indented_continuation_keeps_paragraph() -> None:
    assert paragraph_list_problems("Text\n  more\n- a\n") == [3]


def test_inline_triple_backticks_do_not_open_fence() -> None:
    assert list_indent_problems("1. a\n\n    ```text``` b\n\n2. c\n\n    d\n") == []


def test_lazy_line_of_item_then_marker_is_clean() -> None:
    assert paragraph_list_problems("- a\ncontinued\n- b\n") == []


# ---------------------------------------------------------------- real tree


def tracked_docs() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", "docs"],
        cwd=HANDBOOK,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [HANDBOOK / p for p in out.split("\0") if p.endswith(".md")]


def test_tracked_docs_exist() -> None:
    assert tracked_docs()


@pytest.mark.parametrize("path", tracked_docs(), ids=lambda p: str(p.relative_to(HANDBOOK)))
def test_docs_indent_blocks_in_lists_by_four(path: Path) -> None:
    rel = path.relative_to(REPO)
    found = [
        f"{rel}:{n}: indent a block inside a list item by 4 spaces (Python-Markdown)"
        for n in list_indent_problems(path.read_text(encoding="utf-8"))
    ]
    assert not found, "\n".join(found)


@pytest.mark.parametrize("path", tracked_docs(), ids=lambda p: str(p.relative_to(HANDBOOK)))
def test_docs_separate_list_items_after_indented_blocks(path: Path) -> None:
    rel = path.relative_to(REPO)
    found = [
        f"{rel}:{n}: put a blank line before a list item that follows an indented block "
        "(Python-Markdown)"
        for n in list_gap_problems(path.read_text(encoding="utf-8"))
    ]
    assert not found, "\n".join(found)


@pytest.mark.parametrize("path", tracked_docs(), ids=lambda p: str(p.relative_to(HANDBOOK)))
def test_docs_separate_paragraph_and_list(path: Path) -> None:
    rel = path.relative_to(REPO)
    found = [
        f"{rel}:{n}: put a blank line between a paragraph and a list (Python-Markdown)"
        for n in paragraph_list_problems(path.read_text(encoding="utf-8"))
    ]
    assert not found, "\n".join(found)
