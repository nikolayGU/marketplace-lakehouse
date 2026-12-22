# ruff: noqa: RUF001
"""Lessons template: `handbook/docs/learn/*.md`, ten Russian lessons and the index.

The set of pages is fixed: `index.md`, an optional `index.en.md` and the ten lessons below. A
lesson starts with a four line header (level, kind, prerequisites, goal) between the title and the
first level-2 heading. The kind equals the Kind column of the plan table in `index.md` and the set
of deep lessons here. A short lesson is made of the short template sections at level 2, in order,
a deep lesson of the deep ones. Deep lessons carry at least three links to official documentation
(a fixed host list, any other http link in that section is a finding), at least three code
references, and at least two links to a failure scenario, a runbook or a test. Reading commands
carry a date and UTC, the questions are three to five top-level numbered items. Code references
(`` `path:N` (`name`) ``) are held to the rules of test_guides.py. The navigation of both site
configs lists the index and the lessons in order.
"""

import re
import tomllib
from pathlib import Path
from urllib.parse import urlparse

import pytest
from test_facts_refs import REF, check_facts, note_problems
from test_guides import (
    FORBIDDEN,
    Section,
    anchor_problems,
    git,
    plain_lines,
    sections,
    tracked_files,
)

REPO = Path(__file__).resolve().parents[2]
LEARN = REPO / "handbook/docs/learn"

INDEX = "index"
LESSON_NAMES = [
    "01-platform",
    "02-source",
    "03-cdc",
    "04-kafka",
    "05-spark-bronze",
    "06-iceberg",
    "07-silver",
    "08-checks",
    "09-downstream",
    "10-failure",
]
DEEP = {"03-cdc", "04-kafka", "05-spark-bronze", "06-iceberg", "07-silver", "10-failure"}
ALLOWED_FILES = {"index.md", "index.en.md", *(f"{n}.md" for n in LESSON_NAMES)}

SHORT_TEMPLATE = [
    "Что происходит и почему так",
    "Схема",
    "Команды на чтение",
    "Самопроверка",
    "Вопросы",
    "Ссылки",
]
DEEP_TEMPLATE = [
    "Что происходит и почему так",
    "Схема",
    "Как это устроено вообще",
    "Как сделано у нас",
    "Что будет, если",
    "Команды на чтение",
    "Упражнение с записью",
    "Самопроверка",
    "Вопросы",
    "Ссылки",
]
GENERAL = "Как это устроено вообще"
OURS = "Как сделано у нас"
FAILURES = "Что будет, если"
COMMANDS = "Команды на чтение"
QUESTIONS = "Вопросы"

HEADER = ["Уровень: ", "Вид: ", "Нужно знать: ", "Цель: "]
LEVELS = {"базовый", "средний", "продвинутый"}
KINDS = {"короткий", "глубокий"}

DOC_HOSTS = {
    "www.postgresql.org",
    "debezium.io",
    "kafka.apache.org",
    "spark.apache.org",
    "iceberg.apache.org",
    "docs.lakekeeper.io",
    "trino.io",
}
DOC_VERSIONS = {
    "www.postgresql.org": r"/docs/17/",
    "debezium.io": r"/documentation/reference/3\.5/",
    "kafka.apache.org": r"/4[23]/",
    "spark.apache.org": r"/docs/3\.5\.9/",
    "iceberg.apache.org": r"/docs/1\.11\.0/",
    "docs.lakekeeper.io": r"/docs/0\.13\.x/",
    "trino.io": r"/docs/483/",
    "github.com": r"/apache/iceberg/(?:blob|tree|raw)/apache-iceberg-1\.11\.0/",
}
GITHUB_HOST = "github.com"
GITHUB_PATH = "/apache/iceberg"
MIN_DOC_LINKS = 3
MIN_CODE_LINKS = 3
MIN_FAILURE_LINKS = 2
MIN_QUESTIONS, MAX_QUESTIONS = 3, 5

TITLE = re.compile(r"^#\s+\S")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
URL = re.compile(r"https?://[^\s)>\]`]+")
DATE_UTC = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")
QUESTION = re.compile(r"^\d+[.)]\s+\S")
FAILURE_TARGET = re.compile(r"^(?:\.\./)*(?:docs/failure-scenarios\.md|docs/runbooks/|tests/)")
DASHES = ("\u2014", "\u2013")


def is_doc_url(url: str) -> bool:
    parts = urlparse(url)
    if parts.scheme != "https":
        return False
    if parts.hostname == GITHUB_HOST:
        return parts.path == GITHUB_PATH or parts.path.startswith(GITHUB_PATH + "/")
    return parts.hostname in DOC_HOSTS


def is_pinned(url: str) -> bool:
    parts = urlparse(url)
    pattern = DOC_VERSIONS.get(parts.hostname or "")
    return bool(pattern and re.match(pattern, parts.path))


def header_lines(text: str) -> list[str] | None:
    """Non-empty lines between the title and the first level-2 heading, None without a title."""
    lines = plain_lines(text)
    start = next((i for i, row in enumerate(lines) if TITLE.match(row)), None)
    if start is None:
        return None
    rows: list[str] = []
    for row in lines[start + 1 :]:
        if row.startswith("## "):
            break
        if row.strip():
            rows.append(row.strip())
    return rows


def header_problems(path: Path, text: str, index_kinds: dict[str, str]) -> list[str]:
    rows = header_lines(text)
    if rows is None:
        return [f"{path}: no title"]
    if len(rows) != len(HEADER) or any(
        not row.startswith(prefix) for row, prefix in zip(rows, HEADER, strict=False)
    ):
        return [f"{path}: header must be four lines {HEADER}, found {rows}"]
    problems: list[str] = []
    level = rows[0].removeprefix(HEADER[0]).strip()
    kind = rows[1].removeprefix(HEADER[1]).strip()
    if level not in LEVELS:
        problems.append(f"{path}: level '{level}' is not one of {sorted(LEVELS)}")
    if kind not in KINDS:
        problems.append(f"{path}: kind '{kind}' is not one of {sorted(KINDS)}")
        return problems
    name = path.name.removesuffix(".md")
    expected = "глубокий" if name in DEEP else "короткий"
    if kind != expected:
        problems.append(f"{path}: kind '{kind}' differs from the lesson list ({expected})")
    in_index = index_kinds.get(name)
    if in_index and kind != in_index:
        problems.append(f"{path}: kind '{kind}' differs from the index ({in_index})")
    return problems


def template_problems(path: Path, found: list[Section], template: list[str]) -> list[str]:
    titles = [s.title for s in found]
    if titles == template:
        return []
    problems = [f"{path}: missing section '{t}'" for t in template if t not in titles]
    problems += [f"{path}: unexpected section '{t}'" for t in titles if t not in template]
    if not problems:
        problems.append(f"{path}: sections out of order {titles}")
    return problems


def body_of(found: list[Section], title: str) -> list[str]:
    return next((s.body for s in found if s.title == title), [])


def official_problems(path: Path, body: list[str]) -> list[str]:
    text = "\n".join(body)
    problems = [
        f"{path}: {GENERAL}: link {url} is not an official documentation page"
        for url in dict.fromkeys(URL.findall(text))
        if not is_doc_url(url)
    ]
    problems += [
        f"{path}: {GENERAL}: link {url} is not pinned to the project version"
        for url in dict.fromkeys(URL.findall(text))
        if is_doc_url(url) and not is_pinned(url)
    ]
    good = [u for u in LINK.findall(text) if is_doc_url(u)]
    if len(good) < MIN_DOC_LINKS:
        problems.append(f"{path}: {GENERAL}: {len(good)} documentation links, need {MIN_DOC_LINKS}")
    return problems


def code_links(body: list[str], files: set[str]) -> list[str]:
    return [m.group(1) for row in body for m in REF.finditer(row) if m.group(1) in files]


def failure_links(body: list[str], files: set[str]) -> list[str]:
    text = "\n".join(body)
    targets = [t for t in LINK.findall(text) if FAILURE_TARGET.match(t)]
    targets += [t for t in code_links(body, files) if FAILURE_TARGET.match(t)]
    return targets


def commands_problems(path: Path, body: list[str]) -> list[str]:
    text = "\n".join(body)
    problems: list[str] = []
    if not DATE_UTC.search(text):
        problems.append(f"{path}: {COMMANDS}: no date like 04.12.2026")
    if "UTC" not in text:
        problems.append(f"{path}: {COMMANDS}: no word UTC")
    return problems


def question_problems(path: Path, body: list[str]) -> list[str]:
    count = sum(1 for row in body if QUESTION.match(row))
    if MIN_QUESTIONS <= count <= MAX_QUESTIONS:
        return []
    return [f"{path}: {QUESTIONS}: {count} numbered items, need {MIN_QUESTIONS} to {MAX_QUESTIONS}"]


def plan_rows(index: Path) -> list[tuple[str, str]]:
    """(lesson file, kind) from the table rows of the plan, in order."""
    rows: list[tuple[str, str]] = []
    if not index.is_file():
        return rows
    for row in index.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if not row.lstrip().startswith("|") or len(cells) < 3 or not cells[0].isdigit():
            continue
        link = re.search(r"\]\(([\w.-]+\.md)\)", cells[1])
        rows.append((link.group(1) if link else cells[1], cells[2].lower()))
    return rows


def index_problems(path: Path) -> list[str]:
    rows = plan_rows(path)
    expected = [f"{n}.md" for n in LESSON_NAMES]
    if [name for name, _ in rows] != expected:
        return [f"{path}: plan table lists {[n for n, _ in rows]}, expected {expected}"]
    return [
        f"{path}: plan kind of {name} is '{kind}', expected '{want}'"
        for name, kind in rows
        if kind != (want := "глубокий" if name.removesuffix(".md") in DEEP else "короткий")
    ]


def lesson_problems(
    path: Path, repo: Path, files: set[str], index_kinds: dict[str, str]
) -> list[str]:
    text = path.read_text(encoding="utf-8")
    found = sections(text)
    deep = path.name.removesuffix(".md") in DEEP
    problems = header_problems(path, text, index_kinds)
    problems += template_problems(path, found, DEEP_TEMPLATE if deep else SHORT_TEMPLATE)
    if deep:
        problems += official_problems(path, body_of(found, GENERAL))
        if len(code_links(body_of(found, OURS), files)) < MIN_CODE_LINKS:
            problems.append(f"{path}: {OURS}: fewer than {MIN_CODE_LINKS} code references")
        if len(failure_links(body_of(found, FAILURES), files)) < MIN_FAILURE_LINKS:
            problems.append(f"{path}: {FAILURES}: fewer than {MIN_FAILURE_LINKS} failure links")
    problems += commands_problems(path, body_of(found, COMMANDS))
    problems += question_problems(path, body_of(found, QUESTIONS))
    problems += anchor_problems(path, repo, files)
    problems += [f"{path}: {p}" for p in check_facts(path, repo, files)]
    problems += [f"{path}: {p}" for p in note_problems(path, repo, files)]
    for word in FORBIDDEN.findall(text):
        problems.append(f"{path}: forbidden word '{word}'")
    for dash in DASHES:
        if dash in text:
            problems.append(f"{path}: dash U+{ord(dash):04X}")
    return problems


def lesson_set_problems(learn: Path, repo: Path) -> list[str]:
    """One line per finding, each starting with a path."""
    present = (
        {p.relative_to(learn).as_posix() for p in learn.rglob("*.md")}
        if learn.is_dir()
        else set[str]()
    )
    problems = [
        f"{learn / n}: missing" for n in sorted(ALLOWED_FILES - {"index.en.md"}) if n not in present
    ]
    problems += [
        f"{learn / n}: not in the list of lessons" for n in sorted(present - ALLOWED_FILES)
    ]
    kinds = dict(plan_rows(learn / "index.md"))
    index_kinds = {name.removesuffix(".md"): kind for name, kind in kinds.items()}
    if "index.md" in present:
        problems += index_problems(learn / "index.md")
    files = tracked_files(repo)
    for name in LESSON_NAMES:
        if f"{name}.md" in present:
            problems += lesson_problems(learn / f"{name}.md", repo, files, index_kinds)
    return problems


def nav_problems(config: Path, title: str) -> list[str]:
    """The navigation section `title` lists the index and the ten lessons, in order."""
    nav = tomllib.loads(config.read_text(encoding="utf-8"))["project"]["nav"]
    found = [next(iter(entry.values())) for entry in nav if title in entry]
    expected = [f"learn/{n}.md" for n in [INDEX, *LESSON_NAMES]]
    if len(found) != 1:
        return [f"{config}: navigation section '{title}' found {len(found)} times"]
    paths = [item if isinstance(item, str) else next(iter(item.values())) for item in found[0]]
    if paths != expected:
        return [f"{config}: navigation '{title}' is {paths}, expected {expected}"]
    return []


# ---------------------------------------------------------------- fixture trees

ICEBERG_TAG = "https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/"
DOC_LINKS = (
    "[a](https://www.postgresql.org/docs/17/x), "
    "[b](https://debezium.io/documentation/reference/3.5/y), "
    "[c](https://kafka.apache.org/43/z), "
    f"[d]({ICEBERG_TAG}x)"
)
CODE = "`src/a.py:2` (`load`)"
FAILURE_LINKS = "[s](../../../docs/failure-scenarios.md), `tests/t.py:1` (`check`)"
QUESTION_ITEMS = "1. One?\n2. Two?\n3. Three?"
COMMAND_BODY = "Вывод на 04.12.2026, UTC."

SECTION_TEXT = {
    GENERAL: DOC_LINKS,
    OURS: f"{CODE}, {CODE}, {CODE}.",
    FAILURES: FAILURE_LINKS,
    COMMANDS: COMMAND_BODY,
    QUESTIONS: QUESTION_ITEMS,
}


def lesson_text(name: str, kind: str | None = None) -> str:
    kind = kind or ("глубокий" if name in DEEP else "короткий")
    template = DEEP_TEMPLATE if name in DEEP else SHORT_TEMPLATE
    header = f"Уровень: средний\n\nВид: {kind}\n\nНужно знать: SQL\n\nЦель: объяснить\n\n"
    body = "".join(f"## {t}\n\n{SECTION_TEXT.get(t, 'text')}\n\n" for t in template)
    return f"# Урок\n\n{header}{body}"


def index_text() -> str:
    rows = "".join(
        f"| {i} | [Урок {i}]({n}.md) | {'глубокий' if n in DEEP else 'короткий'} |\n"
        for i, n in enumerate(LESSON_NAMES, 1)
    )
    return f"# Маршрут\n\n## План\n\n| # | Урок | Вид |\n|---|---|---|\n{rows}"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for sub in ("src", "tests", "docs"):
        (root / sub).mkdir(parents=True)
    (root / "src/a.py").write_text("import os\ndef load():\n    pass\n", encoding="utf-8")
    (root / "tests/t.py").write_text("def check():\n    pass\n", encoding="utf-8")
    (root / "docs/failure-scenarios.md").write_text("# Failures\n", encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "first")
    return root


@pytest.fixture
def learn(tmp_path: Path) -> Path:
    folder = tmp_path / "learn"
    folder.mkdir()
    (folder / "index.md").write_text(index_text(), encoding="utf-8")
    for name in LESSON_NAMES:
        (folder / f"{name}.md").write_text(lesson_text(name), encoding="utf-8")
    return folder


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def only(problems: list[str], *fragments: str) -> None:
    assert len(problems) == 1, problems
    assert all(f in problems[0] for f in fragments), problems


def test_consistent_tree_has_no_problems(learn: Path, repo: Path) -> None:
    assert lesson_set_problems(learn, repo) == []


def test_optional_english_index_is_allowed(learn: Path, repo: Path) -> None:
    (learn / "index.en.md").write_text("# Path\n", encoding="utf-8")
    assert lesson_set_problems(learn, repo) == []


def test_empty_folder_reports_every_file(tmp_path: Path, repo: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    problems = lesson_set_problems(empty, repo)
    assert len(problems) == len(LESSON_NAMES) + 1
    assert all(str(empty) in p and "missing" in p for p in problems)
    assert len(lesson_set_problems(tmp_path / "absent", repo)) == len(LESSON_NAMES) + 1


def test_lesson_outside_the_list_is_reported(learn: Path, repo: Path) -> None:
    (learn / "11-extra.md").write_text("# x\n", encoding="utf-8")
    only(lesson_set_problems(learn, repo), "11-extra.md", "not in the list")
    (learn / "11-extra.md").unlink()
    (learn / "03-cdc.en.md").write_text("# x\n", encoding="utf-8")
    only(lesson_set_problems(learn, repo), "03-cdc.en.md")


def test_lesson_without_a_section_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "## Схема\n\ntext\n\n", "")
    only(lesson_set_problems(learn, repo), "08-checks.md", "Схема")


def test_deep_section_missing_in_a_deep_lesson_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", "## Упражнение с записью\n\ntext\n\n", "")
    only(lesson_set_problems(learn, repo), "03-cdc.md", "Упражнение с записью")


def test_deep_section_in_a_short_lesson_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "01-platform.md", "## Схема", f"## {OURS}\n\ntext\n\n## Схема")
    only(lesson_set_problems(learn, repo), "01-platform.md", "unexpected", OURS)


def test_sections_out_of_order_are_reported(learn: Path, repo: Path) -> None:
    text = (learn / "08-checks.md").read_text(encoding="utf-8")
    swapped = (
        text.replace("## Схема", "## @")
        .replace("## Самопроверка", "## Схема")
        .replace("## @", "## Самопроверка")
    )
    (learn / "08-checks.md").write_text(swapped, encoding="utf-8")
    only(lesson_set_problems(learn, repo), "08-checks.md", "out of order")


def test_level_three_heading_is_free(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "## Схема\n\ntext", "## Схема\n\n### Часть\n\ntext")
    assert lesson_set_problems(learn, repo) == []


def test_header_must_be_four_lines_in_order(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "Нужно знать: SQL\n\n", "")
    only(lesson_set_problems(learn, repo), "08-checks.md", "header")
    edit(learn / "08-checks.md", "Цель: объяснить", "Цель: объяснить\n\nЕщё строка")
    only(lesson_set_problems(learn, repo), "08-checks.md", "header")


def test_unknown_level_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "Уровень: средний", "Уровень: любой")
    only(lesson_set_problems(learn, repo), "08-checks.md", "level")


def test_kind_must_equal_the_index_and_the_list(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "Вид: короткий", "Вид: глубокий")
    problems = lesson_set_problems(learn, repo)
    assert any("differs from the index" in p for p in problems)
    assert any("differs from the lesson list" in p for p in problems)


def test_index_plan_must_list_the_lessons_in_order(learn: Path, repo: Path) -> None:
    edit(learn / "index.md", "(02-source.md)", "(01-platform.md)")
    only(lesson_set_problems(learn, repo), "index.md", "plan table")
    edit(
        learn / "index.md", "(01-platform.md) | короткий |\n| 3", "(02-source.md) | короткий |\n| 3"
    )
    edit(learn / "index.md", "(03-cdc.md) | глубокий", "(03-cdc.md) | короткий")
    problems = lesson_set_problems(learn, repo)
    assert any("index.md" in p and "plan kind" in p for p in problems), problems


def test_deep_lesson_with_two_documentation_links_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", ", [c](https://kafka.apache.org/43/z)", "")
    edit(
        learn / "03-cdc.md",
        ", [d](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/x)",
        "",
    )
    only(lesson_set_problems(learn, repo), "03-cdc.md", "2 documentation links")


def test_unofficial_host_is_reported(learn: Path, repo: Path) -> None:
    edit(
        learn / "03-cdc.md",
        f"[d]({ICEBERG_TAG}x)",
        "[d](https://example.org/x)",
    )
    problems = lesson_set_problems(learn, repo)
    assert any("example.org" in p and "not an official" in p for p in problems)


@pytest.mark.parametrize(
    "url",
    [
        "http://kafka.apache.org/z",
        "https://github.com/apache/kafka",
        "https://github.com/apache/iceberg-python",
        "https://blog.example.org/x",
    ],
)
def test_other_hosts_schemes_and_github_paths_are_reported(
    learn: Path, repo: Path, url: str
) -> None:
    edit(learn / "03-cdc.md", "https://kafka.apache.org/43/z", url)
    problems = lesson_set_problems(learn, repo)
    assert any("03-cdc.md" in p and url in p for p in problems), problems


def test_unpinned_documentation_link_is_reported(learn: Path, repo: Path) -> None:
    pinned = "https://www.postgresql.org/docs/17/wal-intro.html"
    edit(learn / "03-cdc.md", "https://www.postgresql.org/docs/17/x", pinned)
    assert not any("not pinned" in p for p in lesson_set_problems(learn, repo))
    edit(learn / "03-cdc.md", pinned, "https://www.postgresql.org/docs/current/wal-intro.html")
    problems = lesson_set_problems(learn, repo)
    assert any("03-cdc.md" in p and "docs/current/wal-intro.html" in p for p in problems), problems
    assert len([p for p in problems if "not pinned" in p]) == 1


@pytest.mark.parametrize(
    "url",
    [
        "https://www.postgresql.org/docs/17/wal-intro.html",
        "https://debezium.io/documentation/reference/3.5/x.html",
        "https://kafka.apache.org/42/x/",
        "https://kafka.apache.org/43/x/",
        "https://spark.apache.org/docs/3.5.9/x.html",
        "https://iceberg.apache.org/docs/1.11.0/x/",
        "https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md",
        "https://trino.io/docs/483/x.html",
        "https://docs.lakekeeper.io/docs/0.13.x/concepts/",
    ],
)
def test_pinned_documentation_links_pass(learn: Path, repo: Path, url: str) -> None:
    edit(learn / "03-cdc.md", "https://kafka.apache.org/43/z", url)
    assert not any("not pinned" in p for p in lesson_set_problems(learn, repo))


@pytest.mark.parametrize(
    "url",
    [
        "https://debezium.io/documentation/reference/stable/x.html",
        "https://kafka.apache.org/documentation/",
        "https://kafka.apache.org/41/x/",
        "https://spark.apache.org/docs/latest/x.html",
        "https://iceberg.apache.org/docs/latest/x/",
        "https://github.com/apache/iceberg/blob/main/format/spec.md",
        "https://trino.io/docs/current/x.html",
        "https://docs.lakekeeper.io/docs/nightly/concepts/",
    ],
)
def test_unpinned_or_wrong_version_links_are_reported(learn: Path, repo: Path, url: str) -> None:
    edit(learn / "03-cdc.md", "https://kafka.apache.org/43/z", url)
    problems = lesson_set_problems(learn, repo)
    assert any("03-cdc.md" in p and url in p and "not pinned" in p for p in problems), problems


def test_note_name_that_does_not_exist_in_a_lesson_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "01-platform.md", "text", "см. `stand.md`")
    problems = lesson_set_problems(learn, repo)
    assert any("01-platform.md" in p and "stand.md" in p for p in problems), problems


def test_note_name_inside_a_code_block_is_free(learn: Path, repo: Path) -> None:
    edit(learn / "01-platform.md", "text", "```\n`stand.md`\n```")
    assert lesson_set_problems(learn, repo) == []


def test_unofficial_link_outside_the_general_section_is_free(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", "## Ссылки\n\ntext", "## Ссылки\n\n[x](https://example.org/x)")
    assert lesson_set_problems(learn, repo) == []


def test_documentation_links_are_not_required_in_short_lessons(learn: Path, repo: Path) -> None:
    assert not any("documentation links" in p for p in lesson_set_problems(learn, repo))


def test_code_reference_without_the_word_on_the_line_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", "`src/a.py:2` (`load`)", "`src/a.py:1` (`load`)")
    only(lesson_set_problems(learn, repo), "03-cdc.md", "load", "lines 1-1")


def test_code_reference_without_an_anchor_word_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", "`src/a.py:2` (`load`)", "`src/a.py:2`")
    only(lesson_set_problems(learn, repo), "03-cdc.md", "anchor")


def test_code_reference_in_a_short_lesson_is_checked_too(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", "## Схема\n\ntext", "## Схема\n\n`src/a.py:1` (`load`)")
    only(lesson_set_problems(learn, repo), "08-checks.md", "load")


def test_deep_lesson_with_two_code_references_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", f"{CODE}, {CODE}, {CODE}.", f"{CODE}, {CODE}.")
    only(lesson_set_problems(learn, repo), "03-cdc.md", OURS)


def test_deep_lesson_with_one_failure_link_is_reported(learn: Path, repo: Path) -> None:
    edit(learn / "03-cdc.md", ", `tests/t.py:1` (`check`)", "")
    only(lesson_set_problems(learn, repo), "03-cdc.md", FAILURES)
    edit(
        learn / "03-cdc.md", "(../../../docs/failure-scenarios.md)", "(../../../docs/runbooks/x.md)"
    )
    edit(
        learn / "03-cdc.md",
        "[s](../../../docs/runbooks/x.md)",
        "[s](../../../docs/runbooks/x.md), [t](../../../tests/x.py)",
    )
    assert lesson_set_problems(learn, repo) == []


def test_commands_need_a_date_and_utc(learn: Path, repo: Path) -> None:
    edit(learn / "08-checks.md", COMMAND_BODY, "Вывод, UTC.")
    only(lesson_set_problems(learn, repo), "08-checks.md", "date")
    edit(learn / "08-checks.md", "Вывод, UTC.", "Вывод на 04.12.2026.")
    only(lesson_set_problems(learn, repo), "08-checks.md", "UTC")


@pytest.mark.parametrize("count", [0, 2, 6])
def test_question_count_outside_three_to_five_is_reported(
    learn: Path, repo: Path, count: int
) -> None:
    items = "\n".join(f"{i}. Q{i}?" for i in range(1, count + 1))
    edit(learn / "08-checks.md", QUESTION_ITEMS, items)
    only(lesson_set_problems(learn, repo), "08-checks.md", f"{count} numbered")


@pytest.mark.parametrize("count", [3, 5])
def test_question_count_boundaries_pass(learn: Path, repo: Path, count: int) -> None:
    items = "\n".join(f"{i}. Q{i}?" for i in range(1, count + 1))
    edit(learn / "08-checks.md", QUESTION_ITEMS, items)
    assert lesson_set_problems(learn, repo) == []


@pytest.mark.parametrize("word", ["agent", "Claude", "subagent", "агент"])
def test_forbidden_word_is_reported(learn: Path, repo: Path, word: str) -> None:
    edit(learn / "08-checks.md", "## Схема\n\ntext", f"## Схема\n\nAsk the {word}.")
    only(lesson_set_problems(learn, repo), "08-checks.md", "forbidden")


@pytest.mark.parametrize("dash", DASHES)
def test_long_and_short_dash_are_reported(learn: Path, repo: Path, dash: str) -> None:
    edit(learn / "08-checks.md", "## Схема\n\ntext", f"## Схема\n\nA {dash} B.")
    only(lesson_set_problems(learn, repo), "08-checks.md", "dash")


def nav_config(path: Path, entries: list[str], title: str, titled: bool = False) -> Path:
    items = ", ".join(
        f'{{ "Урок" = "learn/{e}" }}' if titled and e != "index.md" else f'"learn/{e}"'
        for e in entries
    )
    path.write_text(
        f'[project]\nnav = [\n  {{ "Home" = "index.md" }},\n  {{ "{title}" = [{items}] }},\n]\n',
        encoding="utf-8",
    )
    return path


def test_navigation_section_must_list_the_lessons_in_order(tmp_path: Path) -> None:
    good = [f"{INDEX}.md", *(f"{n}.md" for n in LESSON_NAMES)]
    assert nav_problems(nav_config(tmp_path / "a.toml", good, "Path"), "Path") == []
    assert nav_problems(nav_config(tmp_path / "t.toml", good, "Path", titled=True), "Path") == []
    only(nav_problems(nav_config(tmp_path / "b.toml", good[:-1], "Path"), "Path"), "b.toml")
    only(nav_problems(nav_config(tmp_path / "e.toml", good[:1], "Path"), "Path"), "e.toml")
    swapped = [good[0], good[2], good[1], *good[3:]]
    assert nav_problems(nav_config(tmp_path / "c.toml", swapped, "Path"), "Path")
    assert nav_problems(nav_config(tmp_path / "d.toml", good, "Other"), "Path")


# ---------------------------------------------------------------- real files


def test_real_navigation_lists_the_lessons() -> None:
    for config, title in (
        ("zensical.toml", "Учебный маршрут"),
        ("zensical.en.toml", "Learning path (in Russian)"),
    ):
        problems = nav_problems(REPO / "handbook" / config, title)
        assert problems == [], "\n".join(problems)


def test_real_lessons_follow_the_template() -> None:
    problems = lesson_set_problems(LEARN, REPO)
    assert problems == [], "\n".join(problems)
