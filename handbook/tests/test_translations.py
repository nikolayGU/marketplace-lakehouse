# ruff: noqa: RUF001
"""Page and translation pairs: `x.md` is the page, `x.ru.md` or `x.en.md` its translation.

A translation keeps the structure of the page (heading levels, code blocks, link targets,
inline code, table rows) and gives every heading an explicit `{ #id }` equal to the anchor of the
matching heading of the page, so a link to a section works in both languages.
"""

import re
import unicodedata
from pathlib import Path

import pytest

HANDBOOK = Path(__file__).resolve().parents[1]
DOCS = HANDBOOK / "docs"
SITE = HANDBOOK / "site"

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT_ID = re.compile(r"\s*\{\s*#([^\s}]+)[^}]*\}\s*$")
TRANSLATION = re.compile(r"^(?P<stem>.+)\.(?P<lang>ru|en)\.md$")
INLINE_CODE = re.compile(r"`([^`]+)`")
MD_LINK = re.compile(r"\]\(\s*<?([^)\s>]*)")
HTML_LINK = re.compile(r"""\b(?:src|href|data)\s*=\s*["']([^"']*)["']""")
LINK_DEFINITION = re.compile(r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
KEPT_CATEGORIES = {"Ll", "Lu", "Lt", "Lm", "Lo", "Nd", "Nl", "No"}


class Page:
    """What the checks compare, read from the text outside fenced blocks."""

    def __init__(self, text: str) -> None:
        self.blocks: list[str] = []
        self.headings: list[tuple[int, str, str | None]] = []  # level, text, explicit id
        self.links: list[str] = []
        self.code: set[str] = set()
        self.table_rows = 0
        self.self_links: list[str] = []
        block: list[str] = []
        fence = ""
        for line in text.splitlines():
            match = FENCE.match(line)
            if fence:
                block.append(line)
                if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                    self.blocks.append("\n".join(block))
                    fence = ""
                continue
            if match:
                fence = match.group(1)
                block = [line]
                continue
            self._plain(line)
        if fence:
            self.blocks.append("\n".join(block))

    def _plain(self, line: str) -> None:
        self.code.update(INLINE_CODE.findall(line))
        bare = INLINE_CODE.sub("", line)
        targets = MD_LINK.findall(bare) + HTML_LINK.findall(bare)
        definition = LINK_DEFINITION.match(bare)
        if definition:
            targets.append(definition.group(1))
        self.links += targets
        self.self_links += [t for t in targets if t.startswith("#")]
        if line.lstrip().startswith("|"):
            self.table_rows += 1
        heading = HEADING.match(line)
        if heading:
            body = heading.group(2)
            explicit = EXPLICIT_ID.search(body)
            if explicit:
                body = body[: explicit.start()]
            self.headings.append((len(heading.group(1)), body, explicit and explicit.group(1)))

    def anchors(self) -> list[str]:
        """Anchor of each heading in order: the explicit id, else the GitHub rule."""
        return [explicit or slugify(body) for _, body, explicit in self.headings]

    def repeated(self) -> list[str]:
        """Headings without an explicit id whose anchor an earlier heading already has."""
        seen: set[str] = set()
        found = []
        for (_, body, explicit), anchor in zip(self.headings, self.anchors(), strict=True):
            if not explicit and anchor in seen:
                found.append(body)
            seen.add(anchor)
        return found


def slugify(heading: str) -> str:
    text = re.sub(r"<[^>]+>", "", heading).replace("`", "")
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).strip().lower()
    out = []
    for ch in text:
        if ch == " ":
            out.append("-")
        elif ch in "-_" or unicodedata.category(ch) in KEPT_CATEGORIES:
            out.append(ch)
    return "".join(out)


def read(path: Path) -> Page:
    return Page(path.read_text(encoding="utf-8"))


def pair_problems(docs: Path) -> list[str]:
    """One line per difference between a page and its translation, each starting with a path."""
    problems: list[str] = []
    translations: dict[Path, list[Path]] = {}
    for path in sorted(docs.rglob("*.md")):
        match = TRANSLATION.match(path.name)
        if match:
            page = path.with_name(match.group("stem") + ".md")
            translations.setdefault(page, []).append(path)
    for page, found in translations.items():
        if len(found) > 1:
            names = ", ".join(p.name for p in found)
            problems.append(f"{page}: more than one translation ({names})")
        if not page.is_file():
            for path in found:
                problems.append(f"{path}: translation without a page {page.name}")
            continue
        for path in found:
            problems += compare(page, path)
    return problems


def compare(page: Path, translation: Path) -> list[str]:
    main, other = read(page), read(translation)
    problems: list[str] = []

    def add(what: str) -> None:
        problems.append(f"{translation}: {what} differ from {page.name}")

    levels = [level for level, _, _ in main.headings]
    other_levels = [level for level, _, _ in other.headings]
    if levels != other_levels:
        add(f"heading levels {other_levels} vs {levels}")
    if main.blocks != other.blocks:
        add("fenced code blocks")
    if main.links != other.links:
        add(f"link targets {other.links} vs {main.links}")
    if main.code != other.code:
        only = sorted(main.code ^ other.code)
        add(f"inline code fragments {only}")
    if main.table_rows != other.table_rows:
        add(f"table row count {other.table_rows} vs {main.table_rows}")
    for body in main.repeated():
        problems.append(
            f"{page}: repeated heading needs an explicit {{ #id }} (it has a translation): {body}"
        )
    plain = [body for _, body, explicit in other.headings if not explicit]
    for body in plain:
        problems.append(f"{translation}: heading without an explicit {{ #id }}: {body}")
    if not plain:
        ids = [explicit for _, _, explicit in other.headings if explicit]
        if ids != main.anchors():
            add(f"heading ids {ids} vs {main.anchors()}")
    return problems


def self_anchor_links(docs: Path) -> list[str]:
    """Links like `](#id)` outside code: they break when the page is shown in another language."""
    found = []
    for path in sorted(docs.rglob("*.md")):
        for target in read(path).self_links:
            found.append(f"{path}: link {target} has no file name, write {path.name}{target}")
    return found


GOOD_PAGE = """# Title

Intro with `code` and [link](other.md#sec) and <img src="a.png">.

## Section

| a | b |
|---|---|
| 1 | 2 |

```sql
select 1;
```

## Section { #section-again }
"""

GOOD_TRANSLATION = """# Заголовок { #title }

Вступление с `code` и [ссылка](other.md#sec) и <img src="a.png">.

## Раздел { #section }

| а | б |
|---|---|
| 1 | 2 |

```sql
select 1;
```

## Раздел { #section-again }
"""


def tree(tmp_path: Path, page: str = GOOD_PAGE, translation: str = GOOD_TRANSLATION) -> Path:
    docs = tmp_path / "docs"
    (docs / "a").mkdir(parents=True, exist_ok=True)
    (docs / "a" / "x.md").write_text(page, encoding="utf-8")
    (docs / "a" / "x.ru.md").write_text(translation, encoding="utf-8")
    return docs


def changed(translation: str, old: str, new: str) -> str:
    assert old in translation
    return translation.replace(old, new, 1)


def test_consistent_pair_has_no_problems(tmp_path: Path) -> None:
    assert pair_problems(tree(tmp_path)) == []


def test_tree_without_translations_has_no_problems(tmp_path: Path) -> None:
    docs = tree(tmp_path)
    (docs / "a" / "x.ru.md").unlink()
    assert pair_problems(docs) == []


@pytest.mark.parametrize(
    ("old", "new", "word"),
    [
        ("## Раздел { #section }", "### Раздел { #section }", "heading levels"),
        ("```sql\nselect 1;\n```", "```sql\nselect 2;\n```", "fenced code blocks"),
        ("other.md#sec", "other.md#zzz", "link targets"),
        ('src="a.png"', 'src="b.png"', "link targets"),
        ("`code`", "`kod`", "inline code"),
        ("| 1 | 2 |\n", "| 1 | 2 |\n| 3 | 4 |\n", "table row count"),
        ("{ #title }", "", "without an explicit"),
        ("{ #title }", "{ #zagolovok }", "heading ids"),
        ("{ #section-again }", "{ #section }", "heading ids"),
    ],
)
def test_each_difference_is_one_problem(tmp_path: Path, old: str, new: str, word: str) -> None:
    docs = tree(tmp_path, translation=changed(GOOD_TRANSLATION, old, new))
    problems = pair_problems(docs)
    assert len(problems) == 1, problems
    assert word in problems[0]
    assert str(docs / "a" / "x.ru.md") in problems[0]


def test_code_blocks_in_other_order_is_a_problem(tmp_path: Path) -> None:
    blocks = "\n```py\nprint(1)\n```\n\n```sql\nselect 1;\n```\n"
    swapped = "\n```sql\nselect 1;\n```\n\n```py\nprint(1)\n```\n"
    page = "# T\n" + blocks
    assert pair_problems(tree(tmp_path, page, "# Т { #t }\n" + blocks)) == []
    problems = pair_problems(tree(tmp_path, page, "# Т { #t }\n" + swapped))
    assert len(problems) == 1 and "fenced code blocks" in problems[0]


def test_headings_inside_code_are_ignored(tmp_path: Path) -> None:
    page = "# T\n\n```md\n## not a heading\n```\n"
    translation = "# Т { #t }\n\n```md\n## not a heading\n```\n"
    assert pair_problems(tree(tmp_path, page, translation)) == []


def test_explicit_id_of_the_page_is_its_anchor(tmp_path: Path) -> None:
    page = "# Title { #custom }\n"
    assert pair_problems(tree(tmp_path, page, "# Заголовок { #custom }\n")) == []
    problems = pair_problems(tree(tmp_path, page, "# Заголовок { #title }\n"))
    assert len(problems) == 1 and "heading ids" in problems[0]


def test_anchor_rule_matches_github(tmp_path: Path) -> None:
    assert slugify("Как `это` работает, [тут](a.md)?") == "как-это-работает-тут"
    page = "# Как `это` работает?\n\n## Повтор { #again }\n"
    assert Page(page).anchors() == ["как-это-работает", "again"]
    translation = "# How `это` { #как-это-работает }\n\n## A { #again }\n"
    assert pair_problems(tree(tmp_path, page, translation)) == []


def test_swapped_ids_are_a_problem(tmp_path: Path) -> None:
    page = "# T\n\n## Status labels\n\n## Sources\n"
    good = "# Т { #t }\n\n## А { #status-labels }\n\n## Б { #sources }\n"
    swapped = "# Т { #t }\n\n## А { #sources }\n\n## Б { #status-labels }\n"
    assert pair_problems(tree(tmp_path, page, good)) == []
    problems = pair_problems(tree(tmp_path, page, swapped))
    assert len(problems) == 1 and "heading ids" in problems[0]


def test_repeated_heading_without_id_is_a_problem(tmp_path: Path) -> None:
    page = "# T\n\n## Section\n\n## Section\n"
    translation = "# Т { #t }\n\n## Раздел { #section }\n\n## Раздел { #section_1 }\n"
    docs = tree(tmp_path, page, translation)
    problems = [p for p in pair_problems(docs) if "repeated heading" in p]
    assert len(problems) == 1, problems
    assert "repeated heading needs an explicit { #id }" in problems[0]
    assert str(docs / "a" / "x.md") in problems[0]
    explicit = "# T\n\n## Section\n\n## Section { #section-2 }\n"
    translation = "# Т { #t }\n\n## Раздел { #section }\n\n## Раздел { #section-2 }\n"
    assert pair_problems(tree(tmp_path, explicit, translation)) == []


def test_repeated_heading_on_a_page_without_translation_is_fine(tmp_path: Path) -> None:
    docs = tree(tmp_path)
    (docs / "a" / "x.ru.md").unlink()
    (docs / "a" / "y.md").write_text("# Y\n\n## S\n\n## S\n", encoding="utf-8")
    assert pair_problems(docs) == []


def test_other_link_forms_are_compared(tmp_path: Path) -> None:
    page = GOOD_PAGE.replace('<img src="a.png">', '<object data="a.svg"></object>\n\n[ref]: a.md')
    translation = GOOD_TRANSLATION.replace(
        '<img src="a.png">', '<object data="a.svg"></object>\n\n[ref]: a.md'
    )
    assert pair_problems(tree(tmp_path, page, translation)) == []
    broken = changed(translation, 'data="a.svg"', 'data="b.svg"')
    problems = pair_problems(tree(tmp_path, page, broken))
    assert len(problems) == 1 and "link targets" in problems[0]
    broken = changed(translation, "[ref]: a.md", "[ref]: b.md")
    problems = pair_problems(tree(tmp_path, page, broken))
    assert len(problems) == 1 and "link targets" in problems[0]


def test_translation_without_page_is_a_problem(tmp_path: Path) -> None:
    docs = tree(tmp_path)
    (docs / "a" / "x.md").unlink()
    problems = pair_problems(docs)
    assert len(problems) == 1 and "without a page" in problems[0]


def test_two_translations_of_one_page_is_a_problem(tmp_path: Path) -> None:
    docs = tree(tmp_path)
    (docs / "a" / "x.en.md").write_text(GOOD_TRANSLATION, encoding="utf-8")
    problems = pair_problems(docs)
    assert len(problems) == 1 and "more than one translation" in problems[0]


def test_link_without_file_name_is_found(tmp_path: Path) -> None:
    docs = tree(tmp_path)
    assert self_anchor_links(docs) == []
    (docs / "a" / "y.md").write_text(
        "# Y\n\nSee [up](#y) and `[no](#code)`.\n\n```md\n[no](#fence)\n```\n", encoding="utf-8"
    )
    found = self_anchor_links(docs)
    assert len(found) == 1 and "y.md" in found[0] and "#y" in found[0]


def test_real_pairs_are_consistent() -> None:
    assert pair_problems(DOCS) == []


def test_real_pages_have_no_links_without_file_name() -> None:
    assert self_anchor_links(DOCS) == []


def site_problems(site: Path) -> list[str]:
    ru, en = site / "ru", site / "en"
    ru_pages = {p.relative_to(ru).as_posix() for p in ru.rglob("*.html")}
    en_pages = {p.relative_to(en).as_posix() for p in en.rglob("*.html")}
    return [f"only in ru: {p}" for p in sorted(ru_pages - en_pages)] + [
        f"only in en: {p}" for p in sorted(en_pages - ru_pages)
    ]


def test_site_check_finds_a_page_missing_in_one_language(tmp_path: Path) -> None:
    for lang, pages in (("ru", ["index.html", "a/b.html"]), ("en", ["index.html"])):
        for page in pages:
            (tmp_path / lang / page).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / lang / page).write_text("", encoding="utf-8")
    assert site_problems(tmp_path) == ["only in ru: a/b.html"]


def index_problems(site: Path) -> list[str]:
    index = site / "index.html"
    if not index.is_file():
        return []
    refresh = re.search(r"http-equiv=.refresh.[^>]*url=([^\"'>\s]+)", index.read_text("utf-8"))
    if not refresh:
        return [f"{index}: no meta refresh"]
    target = refresh.group(1)
    if not (site / target).is_file():
        return [f"{index}: refresh target {target} does not exist"]
    if target != "ru/index.html":
        return [f"{index}: refresh target {target} is not ru/index.html"]
    return []


def test_site_index_check_finds_a_bad_target(tmp_path: Path) -> None:
    (tmp_path / "ru").mkdir()
    (tmp_path / "ru" / "index.html").write_text("", encoding="utf-8")
    page = '<meta http-equiv="refresh" content="0; url={}">'
    (tmp_path / "index.html").write_text(page.format("ru/index.html"), encoding="utf-8")
    assert index_problems(tmp_path) == []
    (tmp_path / "index.html").write_text(page.format("en/index.html"), encoding="utf-8")
    assert len(index_problems(tmp_path)) == 1
    (tmp_path / "en").mkdir()
    (tmp_path / "en" / "index.html").write_text("", encoding="utf-8")
    problems = index_problems(tmp_path)
    assert len(problems) == 1 and "not ru/index.html" in problems[0]


def test_site_index_leads_to_the_russian_site() -> None:
    if not (SITE / "index.html").is_file():
        pytest.skip("handbook/site/index.html is not built")
    assert index_problems(SITE) == []


def test_both_sites_have_the_same_pages() -> None:
    if not ((SITE / "ru").is_dir() and (SITE / "en").is_dir()):
        pytest.skip("handbook/site/ru and handbook/site/en are not built")
    assert site_problems(SITE) == []
