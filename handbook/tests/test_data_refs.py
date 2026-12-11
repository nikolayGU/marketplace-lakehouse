# ruff: noqa: RUF001, RUF002
"""Data pages: `handbook/docs/data/*.md` and their `*.ru.md` translations.

Every page gets the checks the guides get: each `path:N` reference carries an anchor word that
stands on those lines (`anchor_problems` from test_guides.py) and lies inside the file
(`check_facts` from test_facts_refs.py). On top of that a line number in prose is an error: outside
fenced blocks and inline code, "line 26", "lines 26 to 33", "lines 26 and 33", "near line 133" and
the Russian "строка 470", "строкой 5", "строками 5", "стр. 470", "строки с 97 по 101" and
"строки 3 и 5" go stale with the first edit of the source, and nothing checks them. Write
`` `path:N` (`word`) `` instead. The message carries the page path and the line of the page. The
limit: only these phrasings are found. A number written another way ("on the 26th line", "на
26-й строке", `#L26`) passes. `line` or `строк` inside a longer word, with letters before it
("pipeline 3", "подстрока 5"), is not a hit. "длина строки 100" is a hit, the rule cannot tell
it from a line number; write "100 знаков" instead. The anchor proves the word is on the lines,
not that the line still says what the page claims. The prose rule is for `data/` only.
"""

import re
from pathlib import Path

from test_facts_refs import check_facts
from test_guides import anchor_problems, plain_rows, tracked_files

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "handbook/docs/data"

INLINE_CODE = re.compile(r"(`+).+?\1")
PROSE_LINE = re.compile(
    r"(?<![^\W_])(?:lines?\s+\d+|строк(?:а|и|е|ах|у|ой|ами)\s+(?:с\s+)?\d+|стр\.\s*\d+)",
    re.IGNORECASE,
)


def prose_line_problems(path: Path) -> list[str]:
    """Each line number written in prose, as 'path:row: ...' with the row of the page."""
    problems: list[str] = []
    for row, line in plain_rows(path.read_text(encoding="utf-8")):
        for found in PROSE_LINE.finditer(INLINE_CODE.sub(" ", line)):
            problems.append(
                f"{path}:{row}: line number in prose '{found.group(0)}', "
                "write `path:N` (`word`) instead"
            )
    return problems


def data_problems(data_dir: Path, repo: Path, files: set[str]) -> list[str]:
    """One entry per finding, each starting with a path."""
    problems: list[str] = []
    for path in sorted(data_dir.glob("*.md")):
        problems += anchor_problems(path, repo, files)
        problems += [f"{path}: {p}" for p in check_facts(path, repo, files)]
        problems += prose_line_problems(path)
    return problems


# ---------------------------------------------------------------- fixture trees


def tree(tmp_path: Path, en: str, ru: str = "Текст.\n") -> tuple[Path, Path, set[str]]:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src/a.py").write_text("import os\ndef load():\n    pass\n", encoding="utf-8")
    data = repo / "data"
    data.mkdir()
    (data / "p.md").write_text(en, encoding="utf-8")
    (data / "p.ru.md").write_text(ru, encoding="utf-8")
    return data, repo, {"src/a.py"}


def test_clean_pages_have_no_problems(tmp_path: Path) -> None:
    data, repo, files = tree(
        tmp_path, "See `src/a.py:2` (`load`).\n", "См. `src/a.py:2` (`load`).\n"
    )
    assert data_problems(data, repo, files) == []


def test_prose_line_number_is_reported_with_page_and_row(tmp_path: Path) -> None:
    data, repo, files = tree(tmp_path, "Intro.\n\nThe code is on line 26 of it.\n")
    problems = data_problems(data, repo, files)
    assert len(problems) == 1
    assert str(data / "p.md") + ":3:" in problems[0]
    assert "line 26" in problems[0]


def test_english_forms_are_reported(tmp_path: Path) -> None:
    forms = ["line 26", "lines 26 to 33", "lines 26 and 33", "near line 133", "Line 4"]
    for form in forms:
        data, _, _ = tree(tmp_path / str(forms.index(form)), f"Look at {form} now.\n")
        assert len(prose_line_problems(data / "p.md")) == 1, form


def test_russian_forms_are_reported(tmp_path: Path) -> None:
    forms = ["строка 470", "строки с 97 по 101", "строки 3 и 5", "в строке 12", "в строках 7"]
    for form in forms:
        data, _, _ = tree(tmp_path / str(forms.index(form)), "Text.\n", f"Смотри {form}.\n")
        assert len(prose_line_problems(data / "p.ru.md")) == 1, form


def test_russian_only_problems_are_reported_for_the_ru_page(tmp_path: Path) -> None:
    data, repo, files = tree(
        tmp_path,
        "See `src/a.py:2` (`load`).\n",
        "Вот код в строке 7.\n\nСм. `src/a.py:2` (`missing`).\n",
    )
    problems = data_problems(data, repo, files)
    assert len(problems) == 2
    assert all(p.startswith(str(data / "p.ru.md")) for p in problems), problems
    assert any(":1:" in p and "строке 7" in p for p in problems)
    assert any("anchor `missing` is not on lines 2-2" in p for p in problems)


def test_ending_forms_are_reported(tmp_path: Path) -> None:
    forms = ["строку 5", "строкой 5", "строками 5", "между строками 5 и 7", "стр. 470", "стр.470"]
    for form in forms:
        data, _, _ = tree(tmp_path / str(forms.index(form)), "Text.\n", f"Смотри {form}.\n")
        assert len(prose_line_problems(data / "p.ru.md")) == 1, form


def test_words_ending_in_line_or_stroke_are_not_line_numbers(tmp_path: Path) -> None:
    en = "The pipeline 3 and the baseline 4 run. Use airline 5.\n"
    ru = "Подстрока 5 и быстр. 3 и подстрокой 7.\n"
    data, _, _ = tree(tmp_path, en, ru)
    assert prose_line_problems(data / "p.md") == []
    assert prose_line_problems(data / "p.ru.md") == []


def test_length_of_a_line_is_reported_as_a_known_limit(tmp_path: Path) -> None:
    data, _, _ = tree(tmp_path, "Text.\n", "Длина строки 100 знаков.\n")
    assert len(prose_line_problems(data / "p.ru.md")) == 1


def test_forms_outside_the_rule_pass(tmp_path: Path) -> None:
    data, _, _ = tree(tmp_path, "See #L26 and the 26th line.\n", "На 26-й строке и #L26.\n")
    assert prose_line_problems(data / "p.md") == []
    assert prose_line_problems(data / "p.ru.md") == []


def test_valid_reference_with_the_right_word_passes(tmp_path: Path) -> None:
    data, repo, files = tree(tmp_path, "The step (`src/a.py:1-3` (`load`)) is there.\n")
    assert data_problems(data, repo, files) == []


def test_reference_with_the_wrong_word_is_reported(tmp_path: Path) -> None:
    data, repo, files = tree(tmp_path, "The step `src/a.py:2` (`missing`) is there.\n")
    problems = data_problems(data, repo, files)
    assert len(problems) == 1
    assert "anchor `missing` is not on lines 2-2" in problems[0]


def test_reference_beyond_the_file_is_reported(tmp_path: Path) -> None:
    data, repo, files = tree(tmp_path, "The step `src/a.py:9` (`load`) is there.\n")
    assert any("line out of range" in p for p in data_problems(data, repo, files))


def test_counts_and_lengths_are_not_line_numbers(tmp_path: Path) -> None:
    data, repo, files = tree(
        tmp_path, "The file has 966 lines. Max line length is limited.\n", "В файле 966 строк.\n"
    )
    assert data_problems(data, repo, files) == []


def test_number_in_code_is_not_a_line_number(tmp_path: Path) -> None:
    page = "Use `see line 26` here.\n\n```text\nline 26\nlines 3 to 4\n```\n"
    ru = "Так `строка 470` тут.\n\n```text\nстрока 470\n```\n"
    data, repo, files = tree(tmp_path, page, ru)
    assert data_problems(data, repo, files) == []


def test_row_after_a_fence_is_counted(tmp_path: Path) -> None:
    data, _, _ = tree(tmp_path, "```\nx\n```\nOn line 5.\n")
    problems = prose_line_problems(data / "p.md")
    assert len(problems) == 1
    assert str(data / "p.md") + ":4:" in problems[0]


# ---------------------------------------------------------------- real tree


def test_real_data_pages_have_no_stale_references() -> None:
    assert sorted(p.name for p in DATA.glob("*.md")), "no data pages found"
    problems = data_problems(DATA, REPO, tracked_files(REPO))
    assert problems == [], f"{len(problems)} problems:\n" + "\n".join(problems)
