"""Public text of the handbook carries no process words (FORBIDDEN of test_guides.py).

Checked: every tracked file under `docs/`, except the vendor logos in `docs/diagrams/_icons`
(everything there but `.md`, so `LICENSES.md` is checked), plus `zensical.toml`,
`zensical.en.toml` and `README.md`. A binary file (a NUL byte in the first 8000 bytes, as git
decides) is skipped; a text file that is not UTF-8 is reported as `not UTF-8`.
No vendor library is tracked under `docs/assets` (only `css/extra.css`, `js/bpmn-init.js`,
`js/diagram-scroll.js` and `js/lang-switch.js`), so there is no other exception.
A hit prints file, line, word.
The regex counts only a word that starts at a word boundary: `reagents`, `nonagent` and
`mclaude` pass.
"""

import subprocess
from pathlib import Path

import pytest
from test_guides import FORBIDDEN

REPO = Path(__file__).resolve().parents[2]
HANDBOOK = REPO / "handbook"
EXTRA_FILES = {Path("README.md"), Path("zensical.toml"), Path("zensical.en.toml")}
EXCLUDED = Path("docs/diagrams/_icons")


def is_public_text(rel: Path) -> bool:
    if rel in EXTRA_FILES:
        return True
    if rel.parts[:1] != ("docs",):
        return False
    return EXCLUDED not in rel.parents or rel.suffix == ".md"


def is_binary(data: bytes) -> bool:
    return b"\0" in data[:8000]


def tracked(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", "."],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [Path(p) for p in out.split("\0") if p]


def forbidden_hits(root: Path, files: list[Path]) -> list[str]:
    hits: list[str] = []
    for rel in files:
        path = root / rel
        if not is_public_text(rel) or not path.is_file():
            continue
        data = path.read_bytes()
        if is_binary(data):
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            hits.append(f"{rel}: not UTF-8")
            continue
        for number, line in enumerate(text.splitlines(), 1):
            hits += [
                f"{rel}:{number}: forbidden word '{m.group(0)}'" for m in FORBIDDEN.finditer(line)
            ]
    return hits


def test_public_text_has_no_forbidden_words() -> None:
    problems = forbidden_hits(HANDBOOK, tracked(HANDBOOK))
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    "rel",
    [
        "docs/diagrams/x/model.d2",
        "docs/x.md",
        "docs/diagrams/x/p.bpmn",
        "docs/diagrams/x/enterprise.svg",
        "docs/diagrams/_icons/LICENSES.md",
        "docs/diagrams/x/build.py",
        "docs/assets/js/x.js",
        "docs/diagrams/x/g.mmd",
        "docs/x.html",
        "docs/x.txt",
        "docs/site/a.svg",
        "zensical.toml",
        "zensical.en.toml",
        "README.md",
    ],
)
def test_word_is_caught(tmp_path: Path, rel: str) -> None:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("ok line\nfor agents here\n", encoding="utf-8")
    assert forbidden_hits(tmp_path, [Path(rel)]) == [f"{rel}:2: forbidden word 'agent'"]


@pytest.mark.parametrize("word", ["reagents", "nonagent", "mclaude", "-javaagent"])
def test_word_inside_another_word_passes(tmp_path: Path, word: str) -> None:
    path = tmp_path / "docs/x.md"
    path.parent.mkdir(parents=True)
    path.write_text(f"{word} jar\n", encoding="utf-8")
    assert forbidden_hits(tmp_path, [Path("docs/x.md")]) == []


@pytest.mark.parametrize(
    "rel", ["docs/diagrams/_icons/a.svg", "docs/diagrams/_icons/a.png", "other/a.md"]
)
def test_other_files_are_skipped(tmp_path: Path, rel: str) -> None:
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("agent\n", encoding="utf-8")
    assert forbidden_hits(tmp_path, [Path(rel)]) == []


def test_binary_file_is_skipped(tmp_path: Path) -> None:
    path = tmp_path / "docs/x.png"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\x89PNG\x00\xff\xfe agent")
    assert forbidden_hits(tmp_path, [Path("docs/x.png")]) == []


def test_text_file_that_is_not_utf8_is_a_problem(tmp_path: Path) -> None:
    path = tmp_path / "docs/x.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"agent \xff\n")
    assert forbidden_hits(tmp_path, [Path("docs/x.md")]) == ["docs/x.md: not UTF-8"]
