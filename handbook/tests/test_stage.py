"""The staging step copies handbook pages, rewrites links that leave the docs folder,
pulls in the repo files they point at, and inlines BPMN sources."""

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import stage


def write(root: Path, rel: str, text: str = "") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


LANGUAGES_TOML = """
[[pages]]
language = "en"
patterns = ["diagrams/*/facts.md", "en/**", "reference/**"]

[[pages]]
language = "ru"
patterns = ["**"]

[single_language]
patterns = ["diagrams/*/facts.md", "single.md"]
"""
NOTE_EN = '!!! note "This page exists only in Russian"'
NOTE_RU = '!!! note "Страница пока только на английском"'


@pytest.fixture
def tree(tmp_path: Path) -> dict[str, Path]:
    repo = tmp_path / "repo"
    vendor = tmp_path / "vendor"
    write(vendor, "mermaid.min.js", "// mermaid")
    write(repo, "README.md", "# Top\n\nSee [ops](OPERATIONS.md#run-book) and [dir](docs/).\n")
    write(repo, "OPERATIONS.md", "## Run book\n\n![pic](docs/pic.svg)\n[up](../outside.md)\n")
    write(repo, "docs/pic.svg", "<svg/>")
    write(repo, ".env", "SECRET=1\n")
    write(repo, "handbook/docs/index.md", "# Home\n")
    write(repo, "handbook/languages.toml", LANGUAGES_TOML)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    return {
        "repo": repo,
        "docs": repo / "handbook/docs",
        "vendor": vendor,
        "stage": tmp_path / "stage",
    }


def rules_of(tree: dict[str, Path]) -> "stage.LanguageRules":
    return stage.load_rules(tree["repo"] / "handbook/languages.toml")


def run(tree: dict[str, Path], untracked: tuple[str, ...] = (), lang: str = "ru") -> Path:
    """Track everything in the fixture repo (except `untracked`), then stage."""
    excludes = [f":(exclude){rel}" for rel in untracked]
    subprocess.run(["git", "add", "-A", "--", ".", *excludes], cwd=tree["repo"], check=True)
    stage.build_stage(
        repo=tree["repo"],
        docs=tree["docs"],
        stage_dir=tree["stage"],
        vendor=tree["vendor"],
        lang=lang,
        rules=rules_of(tree),
    )
    return tree["stage"]


def test_link_outside_docs_is_rewritten_to_staged_repo_copy(tree: dict[str, Path]) -> None:
    write(tree["docs"], "lessons/one.md", "[ops](../../../OPERATIONS.md#run-book)\n")
    out = run(tree)
    page = (out / "lessons/one.md").read_text(encoding="utf-8")
    assert page == "[ops](../repo/OPERATIONS.md#run-book)\n"
    assert (out / "repo/OPERATIONS.md").is_file()


def test_html_attributes_are_rewritten(tree: dict[str, Path]) -> None:
    write(tree["docs"], "a.md", '<img src="../../docs/pic.svg"> <a href="../../README.md">r</a>\n')
    out = run(tree)
    page = (out / "a.md").read_text(encoding="utf-8")
    assert 'src="repo/docs/pic.svg"' in page
    assert 'href="repo/README.md"' in page


def test_links_inside_docs_external_and_anchors_are_untouched(tree: dict[str, Path]) -> None:
    text = "[a](b.md) [x](https://example.com/a) [m](mailto:a@b.c) [h](#here) [r](/root)\n"
    write(tree["docs"], "a.md", text)
    write(tree["docs"], "b.md", "# B\n")
    assert (run(tree) / "a.md").read_text(encoding="utf-8") == text


def test_links_in_code_are_untouched(tree: dict[str, Path]) -> None:
    text = "```\n[x](../../README.md)\n```\n`[y](../../README.md)`\n"
    write(tree["docs"], "a.md", text)
    out = run(tree)
    assert (out / "a.md").read_text(encoding="utf-8") == text
    assert not (out / "repo").exists()


def test_link_with_code_in_its_label_is_rewritten(tree: dict[str, Path]) -> None:
    write(tree["docs"], "a.md", "[`top` doc](../../README.md)\n")
    out = run(tree)
    assert (out / "a.md").read_text(encoding="utf-8") == "[`top` doc](repo/README.md)\n"


def test_linked_markdown_is_followed_recursively(tree: dict[str, Path]) -> None:
    write(tree["docs"], "a.md", "[top](../../README.md)\n")
    out = run(tree)
    assert (out / "repo/OPERATIONS.md").is_file()
    assert (out / "repo/docs/pic.svg").is_file()
    copied = (out / "repo/README.md").read_text(encoding="utf-8")
    source = (tree["repo"] / "README.md").read_text(encoding="utf-8")
    assert copied == source.replace("[dir](docs/)", "dir")  # a folder link becomes text


def test_secrets_directories_and_outside_links_are_not_copied(tree: dict[str, Path]) -> None:
    write(tree["repo"].parent, "x.md", "# Outside the repo\n")
    write(tree["docs"], "a.md", "[e](../../.env) [d](../../docs/) [o](../../../x.md)\n")
    out = run(tree)
    assert not (out / "repo/.env").exists()
    assert not (out / "repo/docs").exists()
    assert not list(out.rglob("x.md"))
    assert (out / "a.md").read_text(encoding="utf-8") == (
        "[e](../../.env) [d](../../docs/) [o](../../../x.md)\n"
    )


def test_symlink_pointing_outside_the_repo_is_not_copied(tree: dict[str, Path]) -> None:
    write(tree["repo"].parent, "x.md", "# Outside the repo\n")
    (tree["repo"] / "link.md").symlink_to("../x.md")
    write(tree["docs"], "a.md", "[l](../../link.md)\n")
    out = run(tree)
    assert not (out / "repo/link.md").exists()
    assert (out / "a.md").read_text(encoding="utf-8") == "[l](../../link.md)\n"


def test_untracked_and_ignored_files_are_not_copied(tree: dict[str, Path]) -> None:
    write(tree["repo"], ".gitignore", "local.md\ndata/raw/\n")
    write(tree["repo"], "local.md", "# Local notes\n")
    write(tree["repo"], "data/raw/a.csv", "1,2\n")
    text = "[l](../../local.md) [r](../../data/raw/a.csv)\n"
    write(tree["docs"], "a.md", text)
    out = run(tree)
    assert not (out / "repo/local.md").exists()
    assert not (out / "repo/data").exists()
    assert (out / "a.md").read_text(encoding="utf-8") == text


def test_secret_names_are_stopped_by_the_blacklist_even_when_tracked(
    tree: dict[str, Path],
) -> None:
    write(tree["repo"], ".mcp.json", "{}")
    write(tree["repo"], ".pgpass", "x")
    text = "[m](../../.mcp.json) [p](../../.pgpass)\n"
    write(tree["docs"], "a.md", text)
    out = run(tree)
    assert not (out / "repo/.mcp.json").exists()
    assert not (out / "repo/.pgpass").exists()
    assert (out / "a.md").read_text(encoding="utf-8") == text


def test_tracked_symlink_to_an_ignored_or_secret_file_is_not_copied(
    tree: dict[str, Path],
) -> None:
    write(tree["repo"], ".gitignore", "local-notes.md\n")
    write(tree["repo"], "local-notes.md", "# private\n")
    write(tree["repo"], "id_rsa.key", "KEY")
    (tree["repo"] / "docs").mkdir(exist_ok=True)
    (tree["repo"] / "docs/notes.md").symlink_to("../local-notes.md")
    (tree["repo"] / "docs/plain.md").symlink_to("../id_rsa.key")
    write(tree["docs"], "a.md", "[n](../../docs/notes.md) [p](../../docs/plain.md)\n")
    out = run(tree)
    assert not list(out.rglob("notes.md")) and not list(out.rglob("plain.md"))
    assert not list(out.rglob("id_rsa.key"))
    assert "private" not in "".join(
        p.read_text(encoding="utf-8", errors="ignore") for p in out.rglob("*") if p.is_file()
    )


def test_untracked_draft_in_handbook_docs_is_not_copied(tree: dict[str, Path]) -> None:
    write(tree["docs"], "draft.md", "# Draft\n")
    write(tree["docs"], "kept.md", "# Kept\n")
    out = run(tree, untracked=("handbook/docs/draft.md",))
    assert (out / "kept.md").is_file()
    assert not (out / "draft.md").exists()


def test_symlinks_in_handbook_docs_are_not_copied(tree: dict[str, Path]) -> None:
    write(tree["repo"].parent, "x.md", "# Outside\n")
    (tree["docs"] / "link.md").symlink_to("../../../x.md")
    (tree["docs"] / "inner.md").symlink_to("index.md")
    out = run(tree)
    assert (out / "index.md").is_file()
    assert not (out / "link.md").exists() and not (out / "inner.md").exists()


def test_process_documents_are_not_mirrored_and_mirrors_show_them_as_text(
    tree: dict[str, Path],
) -> None:
    for rel in (
        "AGENTS.md",
        "CLAUDE.md",
        "docs/HANDOFF.md",
        "docs/NEXT_SESSION.md",
        "docs/agent-rules.md",
        "docs/planning/plan.md",
        ".claude/skills/task/SKILL.md",
    ):
        write(tree["repo"], rel, "# Process\n")
    write(
        tree["repo"],
        "docs/guide.md",
        "[a](../AGENTS.md) [h](HANDOFF.md) [p](planning/plan.md) "
        "[s](../.claude/skills/task/SKILL.md)\n",
    )
    write(tree["docs"], "a.md", "[g](../../docs/guide.md) [c](../../CLAUDE.md)\n")
    out = run(tree)
    assert (out / "repo/docs/guide.md").is_file()
    assert not (out / "repo/AGENTS.md").exists()
    assert not (out / "repo/CLAUDE.md").exists()
    assert not (out / "repo/docs/HANDOFF.md").exists()
    assert not (out / "repo/docs/planning").exists()
    assert not (out / "repo/.claude").exists()
    guide = (out / "repo/docs/guide.md").read_text(encoding="utf-8")
    assert guide == "a h p s\n"
    assert "[c](../../CLAUDE.md)" in (out / "a.md").read_text(encoding="utf-8")  # own page: kept


def test_hidden_folders_get_a_visible_name_and_links_follow(tree: dict[str, Path]) -> None:
    write(tree["repo"], ".github/guide.md", "# Guide\n")
    write(tree["repo"], "docs/h.md", "[s](../.github/guide.md#x)\n")
    write(tree["docs"], "a.md", "[h](../../docs/h.md) [s](../../.github/guide.md)\n")
    out = run(tree)
    assert (out / "repo/dot-github/guide.md").is_file()
    assert (out / "a.md").read_text(encoding="utf-8") == (
        "[h](repo/docs/h.md) [s](repo/dot-github/guide.md)\n"
    )
    copied = (out / "repo/docs/h.md").read_text(encoding="utf-8")
    assert copied == "[s](../dot-github/guide.md#x)\n"


def test_safe_copy_refuses_traversal_secrets_and_untracked(tree: dict[str, Path]) -> None:
    write(tree["repo"].parent, "x.md", "outside")
    write(tree["repo"], "docs/ok.md", "ok")
    out = tree["stage"]
    out.mkdir()
    tracked = {"README.md", "docs/ok.md", ".env"}
    repo = tree["repo"]
    assert stage.safe_copy(repo, out, "docs/ok.md", tracked)
    assert (out / "repo/docs/ok.md").is_file()
    assert not stage.safe_copy(repo, out, "../x.md", tracked)
    assert not stage.safe_copy(repo, out, ".env", tracked)
    assert not stage.safe_copy(repo, out, "OPERATIONS.md", tracked)
    assert not stage.safe_copy(repo, out, "docs/../../x.md", tracked)
    assert not list(out.rglob("x.md")) and not (out / "repo/.env").exists()


def test_stage_is_recreated_and_deterministic(tree: dict[str, Path]) -> None:
    write(tree["docs"], "a.md", "[top](../../README.md)\n")
    out = run(tree)
    (out / "leftover.txt").write_text("old", encoding="utf-8")
    first = {p.relative_to(out): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}
    out = run(tree)
    second = {p.relative_to(out): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}
    assert "leftover.txt" not in {str(k) for k in second}
    assert {k: v for k, v in first.items() if str(k) != "leftover.txt"} == second


def test_vendor_scripts_are_copied(tree: dict[str, Path]) -> None:
    out = run(tree)
    assert (out / "assets/vendor/mermaid.min.js").read_text(encoding="utf-8") == "// mermaid"


def test_bpmn_source_is_inlined_into_the_page(tree: dict[str, Path]) -> None:
    write(tree["docs"], "diagrams/x/p.bpmn", '<?xml version="1.0"?>\n\n<a b="1">&amp;</a>\n')
    write(tree["docs"], "diagrams/x/p.md", '<div class="bpmn-diagram" data-src="p.bpmn"></div>\n')
    out = run(tree)
    page = (out / "diagrams/x/p.md").read_text(encoding="utf-8")
    assert "\n\n" not in page.rstrip("\n")
    assert 'data-src="p.bpmn"' in page
    assert "data-bpmn-xml=" in page
    assert "&lt;a b=&quot;1&quot;&gt;&amp;amp;&lt;/a&gt;" in page


def test_bpmn_source_outside_the_stage_is_not_inlined(tree: dict[str, Path]) -> None:
    write(tree["repo"].parent, "outside.bpmn", "<secret/>")
    text = '<div class="bpmn-diagram" data-src="../outside.bpmn"></div>\n'
    write(tree["docs"], "p.md", text)
    page = (run(tree) / "p.md").read_text(encoding="utf-8")
    assert "data-bpmn-xml" not in page and "secret" not in page


def test_bpmn_div_in_code_fence_is_not_inlined(tree: dict[str, Path]) -> None:
    write(tree["docs"], "p.bpmn", "<a/>")
    text = '```html\n<div class="bpmn-diagram" data-src="p.bpmn"></div>\n```\n'
    write(tree["docs"], "p.md", text)
    assert (run(tree) / "p.md").read_text(encoding="utf-8") == text


def test_generated_pages_overwrite_stubs(tree: dict[str, Path]) -> None:
    write(tree["docs"], "reference/columns.md", "stub\n")
    gen = write(
        tree["repo"],
        "handbook/tools/gen_reference.py",
        "import argparse, pathlib\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--repo'); p.add_argument('--out')\n"
        "a = p.parse_args()\n"
        "out = pathlib.Path(a.out) / 'reference' / 'columns.md'\n"
        "out.parent.mkdir(parents=True, exist_ok=True)\n"
        "out.write_text('generated\\n')\n",
    )
    stage.build_stage(
        repo=tree["repo"],
        docs=tree["docs"],
        stage_dir=tree["stage"],
        vendor=tree["vendor"],
        lang="ru",
        rules=rules_of(tree),
        generator=gen,
    )
    assert (tree["stage"] / "reference/columns.md").read_text(encoding="utf-8") == "generated\n"


def test_missing_generator_is_skipped_with_a_warning(
    tree: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    stage.build_stage(
        repo=tree["repo"],
        docs=tree["docs"],
        stage_dir=tree["stage"],
        vendor=tree["vendor"],
        lang="ru",
        rules=rules_of(tree),
        generator=tree["repo"] / "missing.py",
    )
    assert "warning" in capsys.readouterr().err


def test_stage_outside_cache_is_refused(tree: dict[str, Path]) -> None:
    with pytest.raises(SystemExit):
        stage.main(
            [
                "--repo",
                str(tree["repo"]),
                "--lang",
                "ru",
                "--stage",
                str(tree["repo"]),
                "--vendor",
                str(tree["vendor"]),
            ]
        )


def test_handbook_outside_repo_is_a_clean_usage_error(tmp_path: Path, capsys) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(SystemExit) as exc:
        stage.main(["--repo", str(repo), "--lang", "ru", "--handbook", str(tmp_path / "elsewhere")])
    assert exc.value.code == 2
    assert "--handbook" in capsys.readouterr().err


def test_dbt_cache_is_passed_to_the_generator(tree: dict[str, Path], tmp_path: Path) -> None:
    log = tmp_path / "argv.txt"
    generator = write(
        tmp_path,
        "gen.py",
        f"import sys, pathlib\npathlib.Path({str(log)!r}).write_text(' '.join(sys.argv[1:]))\n",
    )
    cache = tmp_path / "dbt-cache"
    for extra, expected in ((cache, f"--dbt-cache {cache}"), (None, None)):
        stage.build_stage(
            repo=tree["repo"],
            docs=tree["docs"],
            stage_dir=tree["stage"],
            vendor=tree["vendor"],
            lang="ru",
            rules=rules_of(tree),
            generator=generator,
            tracked=stage.all_files(tree["repo"]),
            dbt_cache=extra,
        )
        argv = log.read_text(encoding="utf-8")
        assert (expected in argv) if expected else ("--dbt-cache" not in argv)


def test_main_passes_the_dbt_cache_to_the_generator(
    tree: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    subprocess.run(["git", "add", "-A"], cwd=tree["repo"], check=True)
    calls: list[list[str]] = []
    real_run = subprocess.run

    def fake_run(argv: list[str], **kwargs: object) -> object:
        if argv[0] == sys.executable:  # the generator; git calls stay real
            calls.append(argv)
            return None
        return real_run(argv, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr(stage.subprocess, "run", fake_run)
    stage.main(["--repo", str(tree["repo"]), "--lang", "ru", "--vendor", str(tree["vendor"])])
    argv = calls[0]
    expected = (tree["repo"] / "handbook/.cache/dbt").resolve()
    assert argv[argv.index("--dbt-cache") + 1] == str(expected)


def test_page_version_is_chosen_per_language(tree: dict[str, Path]) -> None:
    write(tree["docs"], "en/page.md", "# Own\n")
    write(tree["docs"], "en/page.ru.md", "# Перевод\n")
    write(tree["docs"], "guide.md", "# Гид\n")
    write(tree["docs"], "guide.en.md", "# Guide\n")
    ru = run(tree, lang="ru")
    assert (ru / "en/page.md").read_text(encoding="utf-8") == "# Перевод\n"
    assert (ru / "guide.md").read_text(encoding="utf-8") == "# Гид\n"
    en = run(tree, lang="en")
    assert (en / "en/page.md").read_text(encoding="utf-8") == "# Own\n"
    assert (en / "guide.md").read_text(encoding="utf-8") == "# Guide\n"


def test_language_folder_has_no_translation_suffix_files(tree: dict[str, Path]) -> None:
    write(tree["docs"], "en/page.md", "# Own\n")
    write(tree["docs"], "en/page.ru.md", "# Перевод\n")
    write(tree["docs"], "guide.md", "# Гид\n")
    write(tree["docs"], "guide.en.md", "# Guide\n")
    for lang in ("ru", "en"):
        out = run(tree, lang=lang)
        names = [p.name for p in out.rglob("*") if p.is_file()]
        assert not [n for n in names if n.endswith((".ru.md", ".en.md"))]


def test_non_markdown_files_go_to_both_languages(tree: dict[str, Path]) -> None:
    write(tree["docs"], "assets/a.svg", "<svg/>")
    for lang in ("ru", "en"):
        assert (run(tree, lang=lang) / "assets/a.svg").read_text(encoding="utf-8") == "<svg/>"


def test_foreign_language_page_gets_a_note_after_the_heading(tree: dict[str, Path]) -> None:
    write(tree["docs"], "reference/r.md", "# Title\n\nBody\n")
    write(tree["docs"], "ru-only.md", "```\n# in code\n```\n\n# Real\nBody\n")
    ru = run(tree, lang="ru")
    assert (ru / "reference/r.md").read_text(encoding="utf-8") == (
        f"# Title\n\n{NOTE_RU}\n\nBody\n"
    )
    assert (ru / "ru-only.md").read_text(encoding="utf-8").startswith("```")
    en = run(tree, lang="en")
    assert (en / "ru-only.md").read_text(encoding="utf-8") == (
        f"```\n# in code\n```\n\n# Real\n\n{NOTE_EN}\n\nBody\n"
    )
    assert (en / "reference/r.md").read_text(encoding="utf-8") == "# Title\n\nBody\n"


def test_note_goes_to_the_top_without_a_heading(tree: dict[str, Path]) -> None:
    write(tree["docs"], "reference/r.md", "Body only\n")
    out = run(tree, lang="ru")
    assert (out / "reference/r.md").read_text(encoding="utf-8") == f"{NOTE_RU}\n\nBody only\n"


def test_single_language_pages_get_no_note(tree: dict[str, Path]) -> None:
    write(tree["docs"], "diagrams/d01/facts.md", "# Facts\n")
    write(tree["docs"], "single.md", "# Single\n")
    for lang in ("ru", "en"):
        out = run(tree, lang=lang)
        assert (out / "diagrams/d01/facts.md").read_text(encoding="utf-8") == "# Facts\n"
        assert (out / "single.md").read_text(encoding="utf-8") == "# Single\n"


def test_repo_mirror_gets_no_note(tree: dict[str, Path]) -> None:
    write(tree["docs"], "a.md", "[ops](../../OPERATIONS.md)\n")
    out = run(tree, lang="en")
    assert (out / "repo/OPERATIONS.md").read_text(encoding="utf-8").startswith("## Run book")
    assert "note" not in (out / "repo/OPERATIONS.md").read_text(encoding="utf-8")


def test_translation_links_are_rewritten_from_its_folder(tree: dict[str, Path]) -> None:
    write(tree["docs"], "lessons/one.md", "# One\n")
    write(tree["docs"], "lessons/one.en.md", "[ops](../../../OPERATIONS.md)\n")
    out = run(tree, lang="en")
    assert (out / "lessons/one.md").read_text(encoding="utf-8") == "[ops](../repo/OPERATIONS.md)\n"


@pytest.mark.parametrize(
    ("files", "message"),
    [
        (("a.md", "a.en.md", "a.ru.md"), "two translations"),
        (("a.ru.md",), "has no page"),
        (("a.md", "a.ru.md"), "same language"),
        (("en/a.md", "en/a.en.md"), "same language"),
    ],
)
def test_translation_errors_stop_the_build(
    tree: dict[str, Path], files: tuple[str, ...], message: str
) -> None:
    for rel in files:
        write(tree["docs"], rel, "# X\n")
    with pytest.raises(SystemExit) as exc:
        run(tree)
    assert message in str(exc.value)


def test_page_without_a_language_pattern_stops_the_build(tree: dict[str, Path]) -> None:
    write(tree["repo"], "handbook/languages.toml", '[[pages]]\nlanguage = "ru"\npatterns = ["x"]\n')
    with pytest.raises(SystemExit) as exc:
        run(tree)
    assert "index.md" in str(exc.value) and "no pattern" in str(exc.value)


def test_first_matching_pattern_wins(tree: dict[str, Path]) -> None:
    rules = rules_of(tree)
    assert rules.language_of("reference/x.md") == "en"
    assert rules.language_of("other/x.md") == "ru"
    assert rules.language_of("diagrams/d01/facts.md") == "en"
    assert rules.language_of("diagrams/d01/x/facts.md") == "ru"  # `*` stays in one folder


@pytest.mark.parametrize("lang", ["ru", "en"])
def test_generated_page_over_an_english_stub_has_no_note(tree: dict[str, Path], lang: str) -> None:
    write(tree["docs"], "reference/columns.md", "# Stub\n")
    gen = write(
        tree["repo"],
        "handbook/tools/gen_reference.py",
        "import argparse, pathlib\n"
        "p = argparse.ArgumentParser()\n"
        "p.add_argument('--repo'); p.add_argument('--out')\n"
        "a = p.parse_args()\n"
        "pathlib.Path(a.out, 'reference', 'columns.md').write_text('generated\\n')\n",
    )
    subprocess.run(["git", "add", "-A"], cwd=tree["repo"], check=True)
    stage.build_stage(
        repo=tree["repo"],
        docs=tree["docs"],
        stage_dir=tree["stage"],
        vendor=tree["vendor"],
        lang=lang,
        rules=rules_of(tree),
        generator=gen,
    )
    assert (tree["stage"] / "reference/columns.md").read_text(encoding="utf-8") == "generated\n"


def test_lang_is_required(tree: dict[str, Path]) -> None:
    with pytest.raises(SystemExit) as exc:
        stage.main(["--repo", str(tree["repo"]), "--vendor", str(tree["vendor"])])
    assert exc.value.code == 2


@pytest.mark.parametrize("lang", ["ru", "en"])
def test_default_stage_folder_is_per_language(
    tree: dict[str, Path], lang: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    subprocess.run(["git", "add", "-A"], cwd=tree["repo"], check=True)
    real_run = subprocess.run
    monkeypatch.setattr(
        stage.subprocess,
        "run",
        lambda argv, **kw: None if argv[0] == sys.executable else real_run(argv, **kw),
    )
    stage.main(["--repo", str(tree["repo"]), "--lang", lang, "--vendor", str(tree["vendor"])])
    assert (tree["repo"] / "handbook/.cache/stage" / lang / "index.md").is_file()


def test_mirror_shows_off_site_targets_as_text_and_drops_the_ci_badge(
    tree: dict[str, Path],
) -> None:
    write(tree["repo"], ".env.example", "A=1\n")
    write(tree["repo"], "docs/planning/plan.md", "# Plan\n")
    write(tree["repo"], "docs/real.md", "# Real\n")
    write(
        tree["repo"],
        "docs/page.md",
        "[![ci](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)\n"
        "[runs](../../../actions/runs/1) [env](../.env.example#x) [dir](planning/) "
        "[plan](planning/plan.md) [real](real.md) [web](https://example.org/a) [top](#top)\n"
        "`[code](../.env.example)`\n"
        "see the [CI\nworkflow](../../../actions/workflows/ci.yml). Next [ok\ntext](real.md).\n",
    )
    write(tree["docs"], "a.md", "[p](../../docs/page.md)\n")
    out = run(tree)
    mirrored = (out / "repo/docs/page.md").read_text(encoding="utf-8")
    assert mirrored == (
        "\n"
        "runs env dir plan [real](real.md) [web](https://example.org/a) [top](#top)\n"
        "`[code](../.env.example)`\n"
        "see the CI\nworkflow. Next [ok\ntext](real.md).\n"
    )
    assert not (out / "repo/.env.example").exists()


def test_mirror_keeps_linked_image_when_only_the_badge_target_is_on_site(
    tree: dict[str, Path],
) -> None:
    write(tree["repo"], "docs/page.md", "[![pic](pic.svg)](https://example.org)\n")
    write(tree["repo"], "docs/pic.svg", "<svg/>")
    write(tree["docs"], "a.md", "[p](../../docs/page.md)\n")
    out = run(tree)
    assert (out / "repo/docs/page.md").read_text(encoding="utf-8") == (
        "[![pic](pic.svg)](https://example.org)\n"
    )


def test_mirror_unlinks_only_process_env_and_outside_targets(tree: dict[str, Path]) -> None:
    write(tree["repo"], "docs/secretive-token.md", "# T\n")  # excluded by name, not a process file
    write(tree["repo"], "docs/real.md", "# Real\n")
    write(
        tree["repo"],
        "docs/page.md",
        "[t](secretive-token.md) [r](real.md) [m](missing.md) [p](HANDOFF.md)\n",
    )
    write(tree["repo"], "docs/HANDOFF.md", "# H\n")
    write(tree["docs"], "a.md", "[p](../../docs/page.md)\n")
    mirrored = (run(tree) / "repo/docs/page.md").read_text(encoding="utf-8")
    assert mirrored == "[t](secretive-token.md) [r](real.md) [m](missing.md) p\n"


def test_split_link_text_is_left_alone_in_fences_and_inline_code(tree: dict[str, Path]) -> None:
    write(
        tree["repo"],
        "docs/page.md",
        "```\n[a\nb](../../../actions/x)\n```\n"
        "`code [c\nd](../../../actions/x)` tail\n"
        "text `x` [e\nf](../../../actions/x)\n",
    )
    write(tree["docs"], "a.md", "[p](../../docs/page.md)\n")
    mirrored = (run(tree) / "repo/docs/page.md").read_text(encoding="utf-8")
    assert mirrored == (
        "```\n[a\nb](../../../actions/x)\n```\n"
        "`code [c\nd](../../../actions/x)` tail\n"
        "text `x` e\nf\n"
    )


def test_mirror_shows_repo_folders_as_text_and_own_pages_keep_them(tree: dict[str, Path]) -> None:
    write(tree["repo"], "dbt/models/README.md", "# Models\n")
    write(tree["repo"], "dbt/models/a.sql", "select 1\n")
    write(tree["repo"], "scripts/chaos/run.sh", "echo\n")
    write(tree["repo"], "docs/real.md", "# Real\n")
    write(
        tree["repo"],
        "docs/page.md",
        "[m](../dbt/models) [c](../scripts/chaos/) [r](real.md) [d](.) "
        '<a href="../dbt/models">h</a> [f](../dbt/models/a.sql)\n',
    )
    write(tree["docs"], "a.md", "[p](../../docs/page.md) [m](../../dbt/models)\n")
    out = run(tree)
    mirrored = (out / "repo/docs/page.md").read_text(encoding="utf-8")
    assert mirrored == (
        'm c [r](real.md) d <a href="../dbt/models">h</a> [f](../dbt/models/a.sql)\n'
    )
    own = (out / "a.md").read_text(encoding="utf-8")
    assert "[m](../../dbt/models)" in own
