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
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    return {
        "repo": repo,
        "docs": repo / "handbook/docs",
        "vendor": vendor,
        "stage": tmp_path / "stage",
    }


def run(tree: dict[str, Path], untracked: tuple[str, ...] = ()) -> Path:
    """Track everything in the fixture repo (except `untracked`), then stage."""
    excludes = [f":(exclude){rel}" for rel in untracked]
    subprocess.run(["git", "add", "-A", "--", ".", *excludes], cwd=tree["repo"], check=True)
    stage.build_stage(
        repo=tree["repo"],
        docs=tree["docs"],
        stage_dir=tree["stage"],
        vendor=tree["vendor"],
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
    assert copied == (tree["repo"] / "README.md").read_text(encoding="utf-8")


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


def test_every_process_path_has_a_lychee_exclusion() -> None:
    import re
    import tomllib

    config = tomllib.loads((Path(__file__).resolve().parents[1] / "lychee.toml").read_text())
    patterns = [re.compile(p) for p in config["exclude"]]

    def url(rel: str) -> str:
        page = rel[:-3] + ".html" if rel.endswith(".md") else rel
        return f"file:///x/handbook/site/repo/{page}"

    samples = [url(f) for f in sorted(stage.PROCESS_FILES)]
    samples += [url(d + "any/file.md") for d in stage.PROCESS_DIRS]
    missing = [u for u in samples if not any(p.search(u) for p in patterns)]
    assert missing == []


def test_process_documents_are_not_mirrored_and_links_stay(tree: dict[str, Path]) -> None:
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
    assert guide == (tree["repo"] / "docs/guide.md").read_text(encoding="utf-8")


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
        generator=tree["repo"] / "missing.py",
    )
    assert "warning" in capsys.readouterr().err


def test_stage_outside_cache_is_refused(tree: dict[str, Path]) -> None:
    with pytest.raises(SystemExit):
        stage.main(
            [
                "--repo",
                str(tree["repo"]),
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
        stage.main(["--repo", str(repo), "--handbook", str(tmp_path / "elsewhere")])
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
    stage.main(["--repo", str(tree["repo"]), "--vendor", str(tree["vendor"])])
    argv = calls[0]
    expected = (tree["repo"] / "handbook/.cache/dbt").resolve()
    assert argv[argv.index("--dbt-cache") + 1] == str(expected)
