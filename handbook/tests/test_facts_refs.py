"""Line references in handbook/docs/diagrams/*/facts.md point at real lines of real files.

Reference formats found in the facts files (all inside backticks):
  `path:N`   `path:N-M`   `path:N,M,K-L`   a repo-relative path, or a bare file name
  `:N` `:N-M` `:N,M`      a short reference, resolved against the last path earlier in the same
                          table row; a row with no path before it falls back to the file default,
                          the first repo file named in backticks anywhere in the facts file (d04:
                          `docker/compose.yaml` in the scope paragraph); no default is an error
  `FS:N-M`                an alias, declared as: `path` is abbreviated `FS`, `path2` `EV`
A bare file name (`replay.py`) is resolved against the paths already seen in the file, then
against the repo when exactly one file has that name; several candidates is an error. Other names
without an extension (host:port pairs such as `localhost:8080`) are not file references and are
skipped. Fenced code blocks are skipped.
A short reference that is a single number of four or more digits is a port (`:8090`), not a line,
unless it comes directly after another reference (only spaces, commas or semicolons between them,
as in `compose.yaml:302`, `:3110`): then it is a line number and is checked. A port written
after a path in the same cell but separated by prose is still a port.
A name written like an alias (two to four capitals) that the file does not declare is an error,
and so is any name with a `/`, an extension or an extensionless basename that does not resolve.
"""

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
DIAGRAMS = REPO / "handbook/docs/diagrams"

NUMS = r"\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*"
REF = re.compile(rf"`([\w./-]*):({NUMS})`")
ALIAS = re.compile(r"`([\w./-]+\.\w+)`(?:\s+is\s+abbreviated)?\s+`([A-Z]{2,4})`")
ALIAS_SHAPE = re.compile(r"[A-Z]{2,4}")
EXTENSIONLESS = {"Makefile", "Dockerfile"}


def repo_files() -> set[str]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return set(out.splitlines())


def line_count(repo: Path, rel: str) -> int:
    return len((repo / rel).read_text(encoding="utf-8", errors="replace").splitlines())


def numbers(spec: str) -> list[int]:
    return [int(n) for part in spec.split(",") for n in part.split("-")]


def check_facts(facts: Path, repo: Path, files: set[str]) -> list[str]:
    """Problems of one facts.md, each as 'facts.md: `ref` problem (file has N lines)'."""
    text = facts.read_text(encoding="utf-8")
    aliases = {alias: path for path, alias in ALIAS.findall(text)}
    seen: dict[str, str] = {}  # bare name -> full path, from repo files named in the file
    default: str | None = None
    for token in re.findall(r"`([\w./-]+)`", text):
        if token in files:
            default = default or token
            seen.setdefault(Path(token).name, token)
    problems: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        current: str | None = None  # last path in this row, for short `:N` references
        prev_end = -1  # end of the previous reference in the row, for the port rule below
        for match in REF.finditer(line):
            attached = prev_end >= 0 and re.fullmatch(r"[\s,;]*", line[prev_end : match.start()])
            prev_end = match.end()
            name, spec = match.group(1), match.group(2)
            ref = match.group(0).strip("`")
            where = f"{facts.name}: `{ref}`"
            if name == "":
                if spec.isdigit() and len(spec) >= 4 and not attached:
                    continue  # a port: not directly after another reference
                target: str | None = current or default
                if target is None:
                    problems.append(f"{where} short reference and no default file in the facts")
                    continue
            else:
                target = resolve(name, aliases, seen, files)
                if target is None:
                    if ALIAS_SHAPE.fullmatch(name) and name not in aliases:
                        problems.append(f"{where} alias {name} is not declared in the file")
                    elif "/" in name or Path(name).suffix or Path(name).name in EXTENSIONLESS:
                        problems.append(f"{where} file not found or ambiguous")
                    continue  # anything else (host:port) is not a file reference
                current = target
                seen[Path(target).name] = target
            assert target is not None
            if target not in files or not (repo / target).is_file():
                problems.append(f"{where} {target} is not a tracked or existing repo file")
                continue
            length = line_count(repo, target)
            nums = numbers(spec)
            bad = [n for n in nums if not 1 <= n <= length]
            backwards = any(int(a) > int(b) for a, b in re.findall(r"(\d+)-(\d+)", spec))
            if bad or backwards:
                problems.append(f"{where} line out of range in {target} (file has {length} lines)")
    return problems


def resolve(
    name: str, aliases: dict[str, str], seen: dict[str, str], files: set[str]
) -> str | None:
    if name in aliases:
        return aliases[name]
    if name in files:
        return name
    if "/" not in name:
        if name in seen:
            return seen[name]
        candidates = sorted(f for f in files if Path(f).name == name)
        if len(candidates) == 1:
            return candidates[0]
    return None


# ---------------------------------------------------------------- fixture tests


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src/a.py").write_text("1\n2\n3\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/guide.md").write_text("\n".join("x" * 1 for _ in range(30)), encoding="utf-8")
    return tmp_path


def run(repo: Path, body: str) -> list[str]:
    facts = repo / "facts.md"
    facts.write_text(body, encoding="utf-8")
    return check_facts(facts, repo, {"src/a.py", "docs/guide.md"})


def test_valid_references_pass(repo: Path) -> None:
    body = "| n | `src/a.py:1-3`, `:2` | `src/a.py:1,3` `guide.md:30` |\n"
    assert run(repo, body) == []


def test_line_beyond_end_of_file_is_reported_with_file_length(repo: Path) -> None:
    problems = run(repo, "| n | `src/a.py:4` |\n")
    assert len(problems) == 1
    assert "facts.md" in problems[0] and "src/a.py:4" in problems[0]
    assert "file has 3 lines" in problems[0]


def test_range_and_list_beyond_end_and_zero_are_reported(repo: Path) -> None:
    assert run(repo, "| `src/a.py:2-9` |\n")
    assert run(repo, "| `src/a.py:1,7` |\n")
    assert run(repo, "| `src/a.py:0` |\n")
    assert run(repo, "| `src/a.py:3-2` |\n")


def test_short_reference_uses_the_row_path_and_is_checked(repo: Path) -> None:
    problems = run(repo, "| `src/a.py:1` and `:9` |\n")
    assert len(problems) == 1 and "`:9`" in problems[0]


def test_short_reference_without_a_path_is_reported(repo: Path) -> None:
    assert any("short reference" in p for p in run(repo, "| `:2` |\n"))
    assert run(repo, "`src/a.py` is the default file.\n| `:2` |\n") == []
    assert run(repo, "`src/a.py` is the default file.\n| `:9` |\n")
    assert run(repo, "| `src/a.py:1` Airflow on `:8090` |\n") == []


def test_missing_file_is_reported(repo: Path) -> None:
    assert run(repo, "| `src/gone.py:1` |\n")
    assert run(repo, "| `gone.py:1` |\n")


def test_alias_is_resolved_and_checked(repo: Path) -> None:
    head = "`docs/guide.md` is abbreviated `GU`.\n"
    assert run(repo, head + "| `GU:30` |\n") == []
    assert run(repo, head + "| `GU:31` |\n")


def test_host_port_and_fenced_code_are_not_references(repo: Path) -> None:
    body = "| `localhost:8080` |\n```\n`src/a.py:99`\n```\n"
    assert run(repo, body) == []


# ---------------------------------------------------------------- real files


def facts_files() -> list[Path]:
    return sorted(p for p in DIAGRAMS.glob("*/facts.md") if p.parent.name != "prototypes")


@pytest.mark.parametrize("facts", facts_files(), ids=lambda p: p.parent.name)
def test_facts_references_are_in_range(facts: Path) -> None:
    problems = check_facts(facts, REPO, repo_files()) + note_problems(facts, REPO, repo_files())
    assert not problems, f"{facts.parent.name}/facts.md:\n" + "\n".join(problems)


def test_alias_declared_across_a_line_break_is_resolved(repo: Path) -> None:
    head = "`docs/guide.md` is\nabbreviated `GU`.\n"
    assert run(repo, head + "| `GU:30` |\n") == []
    assert run(repo, head + "| `GU:31` |\n")


def test_undeclared_alias_is_an_error(repo: Path) -> None:
    assert any("alias" in p for p in run(repo, "| `XY:3` |\n"))


def test_four_digit_short_reference_is_a_line_only_next_to_another_reference(repo: Path) -> None:
    assert run(repo, "| `src/a.py:1`, `:3110` |\n")
    assert run(repo, "| `src/a.py:1` | Airflow on `:8090` |\n") == []
    assert run(repo, "| Airflow on `:8090` |\n") == []


def test_extensionless_name_in_a_missing_directory_is_an_error(repo: Path) -> None:
    assert run(repo, "| `docker/gone/Makefile:127-130` |\n")
    assert run(repo, "| `gone/thing:3` |\n")


def test_the_expected_facts_files_exist() -> None:
    folders = sorted(p.name for p in DIAGRAMS.iterdir() if re.match(r"d\d\d-", p.name))
    assert len(folders) >= 14, folders
    missing = [f for f in folders if not (DIAGRAMS / f / "facts.md").is_file()]
    assert not missing, f"diagram folders without facts.md: {missing}"
    assert len(facts_files()) >= len(folders)


# ------------------------------------------------ names of notes in backticks

NOTE = re.compile(r"`([\w./-]+\.md)`")


def note_problems(page: Path, repo: Path, files: set[str]) -> list[str]:
    """Markdown file names in backticks that exist neither as a repo path, nor next to the page,
    nor as the name of a tracked file. `path:N` references are check_facts's; fences are skipped."""
    names = {Path(f).name for f in files}
    problems: list[str] = []
    in_fence = False
    for line in page.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for name in NOTE.findall(line):
            rel = name.removeprefix("./")
            found = (
                rel in files
                or (repo / rel).is_file()
                or (page.parent / rel).is_file()
                or Path(rel).name in names
            )
            if not found:
                problems.append(f"{page.name}: `{name}` is not a file in the repo")
    return problems


FILES = {"src/a.py", "docs/guide.md"}


def write(repo: Path, body: str) -> Path:
    facts = repo / "facts.md"
    facts.write_text(body, encoding="utf-8")
    return facts


def test_note_name_that_does_not_exist_is_reported(repo: Path) -> None:
    problems = note_problems(write(repo, "| `stand.md` | `sources-cdc.md` |\n"), repo, FILES)
    assert len(problems) == 2 and "stand.md" in problems[0] and "sources-cdc.md" in problems[1]


def test_note_name_resolves_from_root_folder_or_basename(repo: Path) -> None:
    assert note_problems(write(repo, "`docs/guide.md`\n"), repo, FILES) == []
    assert note_problems(write(repo, "`./docs/guide.md`\n"), repo, FILES) == []
    assert note_problems(write(repo, "`guide.md`\n"), repo, FILES) == []
    (repo / "local.md").write_text("x\n", encoding="utf-8")
    assert note_problems(write(repo, "`local.md`\n"), repo, FILES) == []


def test_note_check_skips_fences_line_references_and_other_suffixes(repo: Path) -> None:
    body = "`gone.md:3`\n`gone.txt`\n```\n`gone.md`\n```\n"
    assert note_problems(write(repo, body), repo, FILES) == []
