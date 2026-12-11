# ruff: noqa: RUF001
"""Guides template: `handbook/docs/guides/**/*.md` and their `*.ru.md` translations.

The set of pages is fixed. Every guide (not the index) is made of exactly the template sections
at level 2, in order. The `Level:` line (`Уровень:` in Russian) of `Level and prerequisites` equals
the Level column of the index. `Worked example` names a commit or says `Not proven`; every commit
named anywhere on a page is an ancestor of HEAD. A code reference is a full repo path,
`path:N`, followed by an anchor word, `` `path:N` (`name`) ``, and the word stands on line N (or
inside N..M) of the file as a whole word: no letter or digit next to it, a literal `\\n` of d2
text counts as a space. The limit: this proves the word is on those lines, not that the line is
still what the step describes. Reference parsing and the range check come from test_facts_refs.py.
The navigation of both site configs lists the guides in order. Structure of the translation
against the page stays with test_translations.py.
"""

import re
import subprocess
import tomllib
from pathlib import Path

import pytest
from test_facts_refs import EXTENSIONLESS, REF, check_facts, line_count, numbers
from test_translations import EXPLICIT_ID, FENCE, HEADING

REPO = Path(__file__).resolve().parents[2]
GUIDES = REPO / "handbook/docs/guides"

INDEX = "index"
GUIDE_NAMES = [
    "change-process",
    "query-gold",
    "add-source-table",
    "add-column",
    "add-dbt-model",
    "add-dag",
    "add-alert",
    "add-quality-check",
    "change-handbook",
    "upgrade-component",
    "rotate-secret",
]
EXPECTED_FILES = sorted(
    f"{name}{suffix}.md" for name in [INDEX, *GUIDE_NAMES] for suffix in ("", ".ru")
)

TEMPLATE = [
    "When to use",
    "Level and prerequisites",
    "Files in edit order",
    "Steps",
    "Checks",
    "What writes data and who approves",
    "Rollback",
    "Worked example",
    "Status",
]
LEVEL_ID = "level-and-prerequisites"
EXAMPLE_ID = "worked-example"

LEVELS = {
    "basic": "basic",
    "intermediate": "intermediate",
    "advanced": "advanced",
    "базовый": "basic",
    "средний": "intermediate",
    "продвинутый": "advanced",
}
LEVEL_WORDS = "|".join(LEVELS)
LEVEL_LINE = {
    False: re.compile(rf"^\s*Level:\s*({LEVEL_WORDS})\b", re.IGNORECASE),
    True: re.compile(rf"^\s*Уровень:\s*({LEVEL_WORDS})\b", re.IGNORECASE),
}
COMMIT = re.compile(r"`([0-9a-f]{7,40})`")
ANCHOR = re.compile(r"\s*\(`([^`]+)`\)")
FORBIDDEN = re.compile(r"(?<![^\W_])(?:agent|claude|subagent|агент|субагент)", re.IGNORECASE)


class Section:
    def __init__(self, title: str, ident: str | None) -> None:
        self.title = title
        self.ident = ident
        self.body: list[str] = []


def plain_rows(text: str) -> list[tuple[int, str]]:
    """(row of the text counted from 1, line) outside fenced blocks, fence lines left out."""
    kept: list[tuple[int, str]] = []
    fence = ""
    for row, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = ""
        elif match:
            fence = match.group(1)
        else:
            kept.append((row, line))
    return kept


def plain_lines(text: str) -> list[str]:
    """Lines outside fenced blocks, the fence lines themselves left out."""
    return [line for _, line in plain_rows(text)]


def sections(text: str) -> list[Section]:
    """Level-2 sections outside fenced blocks; the text before the first one is dropped."""
    found: list[Section] = []
    for line in plain_lines(text):
        heading = HEADING.match(line)
        if heading and len(heading.group(1)) == 2:
            body = heading.group(2)
            explicit = EXPLICIT_ID.search(body)
            if explicit:
                body = body[: explicit.start()]
            found.append(Section(body.strip(), explicit.group(1) if explicit else None))
        elif found:
            found[-1].body.append(line)
    return found


def tracked_files(repo: Path) -> set[str]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return set(out.splitlines())


def commit_problem(repo: Path, commit: str) -> str | None:
    exists = subprocess.run(
        ["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=repo, capture_output=True
    )
    if exists.returncode != 0:
        return "is not in the repo"
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=repo, capture_output=True
    )
    return None if ancestor.returncode == 0 else "is not an ancestor of HEAD"


def template_problems(path: Path, found: list[Section]) -> list[str]:
    titles = [s.title for s in found]
    if titles == TEMPLATE:
        return []
    problems = [f"{path}: missing section '{t}'" for t in TEMPLATE if t not in titles]
    problems += [f"{path}: unexpected section '{t}'" for t in titles if t not in TEMPLATE]
    if not problems:
        problems.append(f"{path}: sections out of order {titles}")
    return problems


def section_by(found: list[Section], title: str, ident: str, russian: bool) -> Section | None:
    for section in found:
        if (section.ident == ident) if russian else (section.title == title):
            return section
    return None


def content_problems(
    path: Path, repo: Path, russian: bool, index_levels: dict[str, str]
) -> list[str]:
    text = path.read_text(encoding="utf-8")
    found = sections(text)
    problems = [] if russian else template_problems(path, found)
    level = section_by(found, "Level and prerequisites", LEVEL_ID, russian)
    if level is None:
        problems.append(f"{path}: no section 'Level and prerequisites' (id {LEVEL_ID})")
    else:
        named = [m for row in level.body if (m := LEVEL_LINE[russian].match(row))]
        if not named:
            problems.append(f"{path}: Level and prerequisites has no level line")
        else:
            page = LEVELS[named[0].group(1).lower()]
            expected = index_levels.get(path.name.removesuffix(".md").removesuffix(".ru"))
            if expected and page != expected:
                problems.append(f"{path}: level {page} differs from the index ({expected})")
    for commit in dict.fromkeys(COMMIT.findall("\n".join(plain_lines(text)))):
        reason = commit_problem(repo, commit)
        if reason:
            problems.append(f"{path}: commit {commit} {reason}")
    example = section_by(found, "Worked example", EXAMPLE_ID, russian)
    if example is None:
        problems.append(f"{path}: no section 'Worked example' (id {EXAMPLE_ID})")
    else:
        body = "\n".join(example.body)
        if not COMMIT.search(body) and "Not proven" not in body:
            problems.append(f"{path}: Worked example has no commit hash and no 'Not proven'")
    return problems


def word_pattern(word: str) -> re.Pattern[str]:
    """The word with no letter or digit next to it on the side where it starts or ends with one."""
    left = r"(?<![^\W_])" if word[0].isalnum() else ""
    right = r"(?![^\W_])" if word[-1].isalnum() else ""
    return re.compile(left + re.escape(word) + right)


def anchor_problems(path: Path, repo: Path, files: set[str]) -> list[str]:
    """Each reference carries an anchor word that stands on the referenced lines."""
    problems: list[str] = []
    for line in plain_lines(path.read_text(encoding="utf-8")):
        previous = -1
        for match in REF.finditer(line):
            name, spec = match.group(1), match.group(2)
            attached = previous >= 0 and re.fullmatch(r"[\s,;]*", line[previous : match.start()])
            previous = match.end()
            where = f"{path}: `{name}:{spec}`"
            if not name:
                if not (spec.isdigit() and len(spec) >= 4 and not attached):
                    problems.append(f"{where} is a short reference, write the full path")
                continue
            if name not in files:
                if "/" in name or Path(name).suffix or Path(name).name in EXTENSIONLESS:
                    problems.append(f"{where} is not a full path, write it from the repo root")
                continue  # anything else is host:port
            anchor = ANCHOR.match(line, match.end())
            if not anchor:
                problems.append(f"{where} has no anchor word, write `{name}:{spec}` (`name`)")
                continue
            length = line_count(repo, name)
            rows = (repo / name).read_text(encoding="utf-8", errors="replace").splitlines()
            word = anchor.group(1)
            pattern = word_pattern(word)
            for part in spec.split(","):
                low, high = numbers(part)[0], numbers(part)[-1]
                if not 1 <= low <= high <= length:
                    continue  # out of range: check_facts reports it
                if not any(pattern.search(row.replace("\\n", " ")) for row in rows[low - 1 : high]):
                    problems.append(f"{where} anchor `{word}` is not on lines {low}-{high}")
    return problems


def index_problems(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    problems = [
        f"{path}: no link to {name}.md" for name in GUIDE_NAMES if f"]({name}.md)" not in text
    ]
    header = [
        row
        for row in text.splitlines()
        if row.lstrip().startswith("|") and "Role" in row and "Level" in row
    ]
    if not header:
        problems.append(f"{path}: no table header row with Role and Level")
    return problems


def index_levels(path: Path) -> dict[str, str]:
    """Guide name -> level from the table rows of an index page."""
    levels: dict[str, str] = {}
    if not path.is_file():
        return levels
    for row in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip().lower() for c in row.strip().strip("|").split("|")]
        link = re.search(r"\]\(([\w-]+)\.md\)", row)
        if row.lstrip().startswith("|") and link and len(cells) >= 3 and cells[2] in LEVELS:
            levels[link.group(1)] = LEVELS[cells[2]]
    return levels


def nav_problems(config: Path, title: str) -> list[str]:
    """The navigation section `title` lists the index and the eleven guides, in order."""
    nav = tomllib.loads(config.read_text(encoding="utf-8"))["project"]["nav"]
    sections_ = [next(iter(entry.values())) for entry in nav if title in entry]
    expected = [f"guides/{n}.md" for n in [INDEX, *GUIDE_NAMES]]
    if len(sections_) != 1:
        return [f"{config}: navigation section '{title}' found {len(sections_)} times"]
    if sections_[0] != expected:
        return [f"{config}: navigation '{title}' is {sections_[0]}, expected {expected}"]
    return []


def guide_problems(guides_dir: Path, repo: Path) -> list[str]:
    """One line per finding, each starting with a path."""
    present = (
        {p.relative_to(guides_dir).as_posix() for p in guides_dir.rglob("*.md")}
        if guides_dir.is_dir()
        else set[str]()
    )
    problems = [f"{guides_dir / n}: missing" for n in EXPECTED_FILES if n not in present]
    problems += [
        f"{guides_dir / n}: not in the list of guides"
        for n in sorted(present - set(EXPECTED_FILES))
    ]
    files = tracked_files(repo)
    for name in sorted(present & set(EXPECTED_FILES)):
        path = guides_dir / name
        russian = name.endswith(".ru.md")
        if name == f"{INDEX}.md":
            problems += index_problems(path)
        elif name != f"{INDEX}.ru.md":
            levels = index_levels(guides_dir / (f"{INDEX}.ru.md" if russian else f"{INDEX}.md"))
            problems += content_problems(path, repo, russian, levels)
        problems += anchor_problems(path, repo, files)
        problems += [f"{path}: {p}" for p in check_facts(path, repo, files)]
        for found in FORBIDDEN.findall(path.read_text(encoding="utf-8")):
            problems.append(f"{path}: forbidden word '{found}'")
    return problems


# ---------------------------------------------------------------- fixture trees

EN_PAGE = """# Guide

## When to use

Use it.

## Level and prerequisites

Level: intermediate.

## Files in edit order

1. `src/a.py:2` (`load`) opens the file.

## Steps

1. Do it.

## Checks

Run it.

## What writes data and who approves

Nothing.

## Rollback

Revert.

## Worked example

Commit `{commit}`.

## Status

Checked.
"""

RU_IDS = [
    ("Когда применять", "when-to-use"),
    ("Уровень и что нужно знать", LEVEL_ID),
    ("Файлы в порядке правки", "files-in-edit-order"),
    ("Шаги", "steps"),
    ("Проверки", "checks"),
    ("Что пишет в данные и кто согласует", "what-writes-data-and-who-approves"),
    ("Откат", "rollback"),
    ("Образец", EXAMPLE_ID),
    ("Состояние", "status"),
]
RU_FILES = "## Файлы в порядке правки { #files-in-edit-order }\n\ntext"
RU_PAGE = "# Руководство { #guide }\n\n" + "".join(
    f"## {title} {{ #{ident} }}\n\ntext\n\n" for title, ident in RU_IDS
)
RU_LEVEL = "## Уровень и что нужно знать { #level-and-prerequisites }\n\ntext"
RU_EXAMPLE = "## Образец { #worked-example }\n\ntext"

INDEX_PAGE = "# Guides\n\n| Task | Role | Level | Guide |\n|---|---|---|---|\n" + "".join(
    f"| t | r | intermediate | [g]({n}.md) |\n" for n in GUIDE_NAMES
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.email=t@example.org", "-c", "user.name=t", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/a.py").write_text("import os\ndef load():\n    pass\n", encoding="utf-8")
    (root / "src/b.py").write_text('run unpause now\nlabel = "a\\nname"\n', encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "first")
    return root


@pytest.fixture
def commit(repo: Path) -> str:
    return git(repo, "rev-parse", "HEAD")[:10]


@pytest.fixture
def guides(tmp_path: Path, commit: str) -> Path:
    folder = tmp_path / "guides"
    folder.mkdir()
    (folder / "index.md").write_text(INDEX_PAGE, encoding="utf-8")
    (folder / "index.ru.md").write_text(INDEX_PAGE, encoding="utf-8")
    ru = RU_PAGE.replace(RU_EXAMPLE, RU_EXAMPLE.replace("text", f"Коммит `{commit}`."))
    ru = ru.replace(RU_FILES, RU_FILES.replace("text", "1. `src/a.py:2` (`load`) открыть."))
    ru = ru.replace(RU_LEVEL, RU_LEVEL.replace("text", "Уровень: средний."))
    for name in GUIDE_NAMES:
        (folder / f"{name}.md").write_text(EN_PAGE.format(commit=commit), encoding="utf-8")
        (folder / f"{name}.ru.md").write_text(ru, encoding="utf-8")
    return folder


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_consistent_tree_has_no_problems(guides: Path, repo: Path) -> None:
    assert guide_problems(guides, repo) == []


def test_empty_folder_reports_every_file(tmp_path: Path, repo: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    problems = guide_problems(empty, repo)
    assert len(problems) == len(EXPECTED_FILES)
    assert all(str(empty) in p and "missing" in p for p in problems)
    assert len(guide_problems(tmp_path / "absent", repo)) == len(EXPECTED_FILES)


def test_missing_translation_is_reported(guides: Path, repo: Path) -> None:
    (guides / "add-dag.ru.md").unlink()
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.ru.md" in problems[0]


def test_extra_file_is_reported(guides: Path, repo: Path) -> None:
    (guides / "extra.md").write_text("# x\n", encoding="utf-8")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "extra.md" in problems[0]


def test_page_without_a_template_section_is_reported(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "## Rollback\n\nRevert.\n\n", "")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.md" in problems[0] and "Rollback" in problems[0]


def test_extra_level_two_section_is_reported(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "## Status", "## Notes\n\nx\n\n## Status")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "Notes" in problems[0]


def test_level_three_heading_inside_a_section_is_free(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "1. Do it.", "### Part\n\n1. Do it.")
    assert guide_problems(guides, repo) == []


def test_sections_out_of_order_are_reported(guides: Path, repo: Path) -> None:
    text = (guides / "add-dag.md").read_text(encoding="utf-8")
    swapped = (
        text.replace("## Steps", "## @")
        .replace("## Checks", "## Steps")
        .replace("## @", "## Checks")
    )
    (guides / "add-dag.md").write_text(swapped, encoding="utf-8")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "out of order" in problems[0]


def test_missing_level_is_reported_in_both_languages(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "Level: intermediate.", "Level: unknown.")
    edit(guides / "add-alert.ru.md", "Уровень: средний.", "Уровень: неясен.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 2
    assert any("add-dag.md" in p and "level" in p for p in problems)
    assert any("add-alert.ru.md" in p and "level" in p for p in problems)


def test_worked_example_needs_a_commit_or_not_proven(guides: Path, repo: Path, commit: str) -> None:
    edit(guides / "add-dag.md", f"Commit `{commit}`.", "Done once.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.md" in problems[0] and "Not proven" in problems[0]
    edit(guides / "add-dag.md", "Done once.", "Not proven.")
    assert guide_problems(guides, repo) == []
    edit(guides / "add-alert.ru.md", f"Коммит `{commit}`.", "Нет образца.")
    assert any("add-alert.ru.md" in p for p in guide_problems(guides, repo))


def test_commit_that_is_not_in_the_repo_is_reported(guides: Path, repo: Path, commit: str) -> None:
    edit(guides / "add-dag.md", f"`{commit}`", "`deadbee1234`")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "deadbee1234" in problems[0] and "add-dag.md" in problems[0]


def test_reference_without_an_anchor_word_is_reported(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "`src/a.py:2` (`load`)", "`src/a.py:2`")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "anchor" in problems[0] and "add-dag.md" in problems[0]


def test_anchor_word_on_another_line_is_reported(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "`src/a.py:2` (`load`)", "`src/a.py:1` (`load`)")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "load" in problems[0] and "lines 1-1" in problems[0]
    edit(guides / "add-dag.md", "`src/a.py:1` (`load`)", "`src/a.py:1-3` (`load`)")
    assert guide_problems(guides, repo) == []


def test_line_beyond_the_file_is_reported_once(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "`src/a.py:2` (`load`)", "`src/a.py:9` (`load`)")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "line out of range" in problems[0]


def test_ports_and_code_blocks_are_not_references(guides: Path, repo: Path) -> None:
    edit(
        guides / "add-dag.md",
        "1. Do it.",
        "Open `localhost:8080`.\n\n```\n`src/a.py:1`\n```",
    )
    assert guide_problems(guides, repo) == []


@pytest.mark.parametrize("word", ["agent", "Claude", "subagent", "агент"])
def test_forbidden_word_is_reported(guides: Path, repo: Path, word: str) -> None:
    edit(guides / "add-dag.md", "1. Do it.", f"1. Ask the {word}.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.md" in problems[0] and "forbidden" in problems[0]
    edit(guides / "add-dag.md", f"Ask the {word}.", "Do it.")
    (guides / "add-dag.ru.md").write_text(
        (guides / "add-dag.ru.md").read_text(encoding="utf-8") + f"\n{word}\n", encoding="utf-8"
    )
    assert any("add-dag.ru.md" in p and "forbidden" in p for p in guide_problems(guides, repo))


@pytest.mark.parametrize(
    "text",
    [
        "tests/unit/test_agent_hooks.py",
        "AGENTS.md",
        "the agent",
        "Claude Code",
        "subagent",
        "субагент",
        "Агент",
        "my_claude_dir",
    ],
)
def test_forbidden_pattern_finds_the_word(text: str) -> None:
    assert FORBIDDEN.search(text)


@pytest.mark.parametrize("text", ["reagent", "reagents", "coagent", "Reagent test"])
def test_forbidden_pattern_ignores_words_that_only_contain_it(text: str) -> None:
    assert not FORBIDDEN.search(text)


def test_index_must_link_every_guide_and_have_the_table(guides: Path, repo: Path) -> None:
    edit(guides / "index.md", "[g](add-dag.md)", "g")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "index.md" in problems[0] and "add-dag.md" in problems[0]
    (guides / "index.md").write_text(
        INDEX_PAGE.replace("| Task | Role | Level |", "| Task |"), "utf-8"
    )
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "Role and Level" in problems[0]


def test_bare_file_name_and_short_reference_are_reported(guides: Path, repo: Path) -> None:
    page = guides / "add-dag.md"
    edit(page, "`src/a.py:2` (`load`)", "`a.py:2` (`load`)")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "full path" in problems[0]
    edit(page, "`a.py:2` (`load`)", "`src/a.py:2` (`load`), `:3`")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "short" in problems[0]
    edit(page, "`:3`", "`:8080`")
    assert guide_problems(guides, repo) == []
    edit(page, "`src/a.py:2` (`load`), `:8080`", "`src/a.py:2`, `:3110`")
    assert any("short" in p for p in guide_problems(guides, repo))


def test_hash_only_in_steps_does_not_satisfy_worked_example(
    guides: Path, repo: Path, commit: str
) -> None:
    page = guides / "add-dag.md"
    edit(page, f"Commit `{commit}`.", "Done once.")
    edit(page, "1. Do it.", f"1. Do it, see `{commit}`.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "Worked example" in problems[0]


def test_level_word_only_in_steps_is_not_the_level(guides: Path, repo: Path) -> None:
    page = guides / "add-dag.md"
    edit(page, "Level: intermediate.", "Level: unknown.")
    edit(page, "1. Do it.", "Level: intermediate.\n\n1. Do it.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "level" in problems[0]


def test_level_of_a_page_must_equal_the_index(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "Level: intermediate.", "Level: basic.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.md" in problems[0] and "index" in problems[0]
    edit(guides / "add-alert.ru.md", "Уровень: средний.", "Уровень: базовый.")
    problems = guide_problems(guides, repo)
    assert any("add-alert.ru.md" in p and "index" in p for p in problems)
    (guides / "index.ru.md").write_text(
        INDEX_PAGE.replace("intermediate", "базовый"), encoding="utf-8"
    )
    assert not any("add-alert.ru.md" in p for p in guide_problems(guides, repo))


def test_anchor_is_a_whole_word_and_escaped_newline_is_a_space(guides: Path, repo: Path) -> None:
    page = guides / "add-dag.md"
    edit(page, "`src/a.py:2` (`load`)", "`src/b.py:1` (`pause`)")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "pause" in problems[0]
    edit(page, "(`pause`)", "(`e`)")
    assert len(guide_problems(guides, repo)) == 1
    edit(page, "(`e`)", "(`unpause`)")
    assert guide_problems(guides, repo) == []
    edit(page, "`src/b.py:1` (`unpause`)", "`src/b.py:2` (`name`)")
    assert guide_problems(guides, repo) == []


def test_file_in_a_subfolder_is_reported(guides: Path, repo: Path) -> None:
    (guides / "sub").mkdir()
    (guides / "sub" / "x.md").write_text("# x\n", encoding="utf-8")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "sub" in problems[0]


def test_hash_outside_worked_example_is_checked_and_must_be_an_ancestor(
    guides: Path, repo: Path
) -> None:
    page = guides / "add-dag.md"
    edit(page, "1. Do it.", "1. Do it, see `deadbee1234`.")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "deadbee1234" in problems[0]
    git(repo, "checkout", "-q", "-b", "side")
    git(repo, "commit", "-q", "--allow-empty", "-m", "side")
    side = git(repo, "rev-parse", "HEAD")[:10]
    git(repo, "checkout", "-q", "-")
    edit(page, "deadbee1234", side)
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and side in problems[0] and "ancestor" in problems[0]


def test_tilde_fence_is_skipped_like_sections_do(guides: Path, repo: Path) -> None:
    edit(guides / "add-dag.md", "1. Do it.", "~~~\n`src/a.py:1`\n~~~")
    assert guide_problems(guides, repo) == []


def test_russian_page_reference_and_index_are_held_to_the_same_rules(
    guides: Path, repo: Path
) -> None:
    edit(guides / "add-dag.ru.md", "(`load`)", "(`nope`)")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "add-dag.ru.md" in problems[0] and "nope" in problems[0]
    edit(guides / "add-dag.ru.md", "(`nope`)", "(`load`)")
    (guides / "index.ru.md").write_text(INDEX_PAGE + "\nагент\n", encoding="utf-8")
    problems = guide_problems(guides, repo)
    assert len(problems) == 1 and "index.ru.md" in problems[0] and "forbidden" in problems[0]


def nav_config(path: Path, entries: list[str], title: str = "Guides") -> Path:
    items = ", ".join(f'"guides/{e}"' for e in entries)
    path.write_text(
        f'[project]\nnav = [\n  {{ "Home" = "index.md" }},\n  {{ "{title}" = [{items}] }},\n]\n',
        encoding="utf-8",
    )
    return path


def test_navigation_section_must_list_the_guides_in_order(tmp_path: Path) -> None:
    good = [f"{INDEX}.md", *(f"{n}.md" for n in GUIDE_NAMES)]
    assert nav_problems(nav_config(tmp_path / "a.toml", good), "Guides") == []
    problems = nav_problems(nav_config(tmp_path / "b.toml", good[:-1]), "Guides")
    assert len(problems) == 1 and "b.toml" in problems[0]
    swapped = [good[0], good[2], good[1], *good[3:]]
    assert nav_problems(nav_config(tmp_path / "c.toml", swapped), "Guides")
    assert nav_problems(nav_config(tmp_path / "d.toml", good, "Other"), "Guides")


def test_real_navigation_lists_the_guides() -> None:
    for config, title in (("zensical.toml", "Руководства"), ("zensical.en.toml", "Guides")):
        problems = nav_problems(REPO / "handbook" / config, title)
        assert problems == [], "\n".join(problems)


# ---------------------------------------------------------------- real files


def test_real_guides_follow_the_template() -> None:
    problems = guide_problems(GUIDES, REPO)
    assert problems == [], "\n".join(problems)


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("a\n```\nb\n```\nc\n", ["a", "c"]),
        ("a\n````\n```\nb\n```\n````\nc\n", ["a", "c"]),  # shorter fence inside does not close
        ("a\n```\nb\n~~~\nc\n```\nd\n", ["a", "d"]),  # other character does not close
        ("a\n~~~~\nb\n~~~\nc\n~~~~~\nd\n", ["a", "d"]),  # a longer closing fence closes
        ("a\n```\nb\nc\n", ["a"]),  # unclosed fence runs to the end
    ],
)
def test_plain_rows_fence_closing_rules(text: str, kept: list[str]) -> None:
    assert [line for _, line in plain_rows(text)] == kept


def test_plain_rows_counts_rows_from_one_across_fences() -> None:
    assert plain_rows("a\n```\nb\n```\nc\n") == [(1, "a"), (5, "c")]
