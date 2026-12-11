"""Optional dbt docs and column lineage artifacts: page generation, staging, command safety."""

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import dbt_docs
import gen_reference as g

FIX = Path(__file__).parent / "fixtures" / "dbt_docs"
HANDBOOK = Path(__file__).resolve().parents[1]
REPO = HANDBOOK.parent


def test_page_with_artifacts_has_counts_date_and_links(tmp_path: Path) -> None:
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, FIX)
    text = (out / "reference/dbt-docs.md").read_text(encoding="utf-8")
    assert "2026-11-27T10:00:00" in text and "2026-11-27T10:00:05" in text
    assert "| Models | 2 |" in text
    assert "| Tests | 3 |" in text
    assert "| Sources | 1 |" in text
    assert "| Exposures | 2 |" in text
    assert "(../dbt-docs/index.html)" in text and "(../lineage-colibri/index.html)" in text
    assert "./build.sh dbt" in text and "not generated" not in text
    assert (out / "dbt-docs/index.html").is_file()
    assert (out / "lineage-colibri/index.html").is_file()


def test_page_without_artifacts_has_no_links_and_does_not_fail(tmp_path: Path) -> None:
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, tmp_path / "missing")
    text = (out / "reference/dbt-docs.md").read_text(encoding="utf-8")
    assert "not generated in this build" in text and "./build.sh dbt" in text
    assert "index.html" not in text
    assert not (out / "dbt-docs").exists() and not (out / "lineage-colibri").exists()


def test_page_with_only_dbt_docs_links_only_that(tmp_path: Path) -> None:
    cache = tmp_path / "dbt"
    (cache / "target").mkdir(parents=True)
    (cache / "target/static_index.html").write_text("<html/>", encoding="utf-8")
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    text = (out / "reference/dbt-docs.md").read_text(encoding="utf-8")
    assert "(../dbt-docs/index.html)" in text and "lineage-colibri" not in text


def test_commands_never_write_into_dbt_target_or_logs() -> None:
    plan = dbt_docs.commands(REPO, HANDBOOK, "2026-11-27")
    dbt_cmd, colibri_cmd = plan[0], plan[1]
    assert dbt_cmd.cwd == REPO / "dbt"
    cache = HANDBOOK / ".cache" / "dbt"
    args = dbt_cmd.args
    target = Path(args[args.index("--target-path") + 1])
    logs = Path(args[args.index("--log-path") + 1])
    assert target == cache / "target" and logs == cache / "logs"
    for path in (target, logs):
        assert path.is_absolute() and not path.is_relative_to(REPO / "dbt")
    assert args[:6] == ["uv", "run", "--no-sync", "dbt", "docs", "generate"]
    assert "--static" in args
    assert "dbt-colibri==0.3.7" in colibri_cmd.args
    assert colibri_cmd.args[colibri_cmd.args.index("--exclude-newer") + 1] == "2026-11-27"
    assert "--disable-telemetry" in colibri_cmd.args
    assert colibri_cmd.env["DO_NOT_TRACK"] == "1"


def test_commands_refuse_a_handbook_that_resolves_into_dbt(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "dbt").mkdir(parents=True)
    with pytest.raises(ValueError):
        dbt_docs.commands(repo, repo / "dbt" / "x", "2026-11-27")


def test_external_hosts_are_unique_and_sorted(tmp_path: Path) -> None:
    hosts = dbt_docs.external_hosts([FIX / "target/static_index.html", FIX / "colibri/index.html"])
    assert hosts == ["cdn.example.com", "fonts.example.net", "tiles.example.org"]


def test_dry_run_prints_commands_and_runs_nothing(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(HANDBOOK / "tools/dbt_docs.py"),
            "--repo",
            str(REPO),
            "--handbook",
            str(HANDBOOK),
            "--exclude-newer",
            "2026-11-27",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "dbt docs generate" in result.stdout and "colibri generate" in result.stdout


def test_copied_html_has_no_absolute_repo_or_home_paths(tmp_path: Path) -> None:
    repo = tmp_path / "home" / "user" / "proj"
    cache = repo / "handbook" / ".cache" / "dbt"
    (cache / "target").mkdir(parents=True)
    (cache / "colibri").mkdir(parents=True)
    leak = f'{{"root_path": "{repo}/dbt", "path": "{cache}/target/x", "h": "/home/user/y"}}'
    (cache / "target/static_index.html").write_text(leak, encoding="utf-8")
    (cache / "colibri/index.html").write_text(leak, encoding="utf-8")
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache, repo)
    for rel in ("dbt-docs/index.html", "lineage-colibri/index.html"):
        text = (out / rel).read_text(encoding="utf-8")
        assert str(repo) not in text and "/home/" not in text
        assert "<repo>/dbt" in text


def test_page_does_not_claim_nothing_is_written(tmp_path: Path) -> None:
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, FIX)
    text = (out / "reference/dbt-docs.md").read_text(encoding="utf-8")
    assert "writes nothing" not in text
    assert "does not run models" in text


def test_symlinked_artifacts_are_not_copied(tmp_path: Path) -> None:
    secret = tmp_path / "secret.html"
    secret.write_text("SECRET", encoding="utf-8")
    cache = tmp_path / "dbt"
    (cache / "target").mkdir(parents=True)
    (cache / "colibri").mkdir()
    (cache / "target/static_index.html").symlink_to(secret)
    (cache / "colibri/index.html").symlink_to(secret)
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert not (out / "dbt-docs").exists() and not (out / "lineage-colibri").exists()
    assert "not generated in this build" in (out / "reference/dbt-docs.md").read_text("utf-8")


def test_scrub_skips_a_root_home(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: Path("/")))
    text = '{"a": "/usr/lib/x", "b": "/srv/y"}'
    assert g.scrub_paths(text, None, None) == text


def test_unreadable_manifest_is_said_on_the_page_and_in_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cache = tmp_path / "dbt"
    (cache / "target").mkdir(parents=True)
    (cache / "target/static_index.html").write_text("<html/>", encoding="utf-8")
    (cache / "target/manifest.json").write_text("{not json", encoding="utf-8")
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert "manifest unreadable" in (out / "reference/dbt-docs.md").read_text("utf-8")
    assert "manifest.json" in capsys.readouterr().err


def test_commands_refuse_a_cache_symlinked_into_dbt(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "dbt").mkdir(parents=True)
    handbook = repo / "handbook"
    handbook.mkdir()
    (handbook / ".cache").symlink_to(repo / "dbt")
    with pytest.raises(ValueError):
        dbt_docs.commands(repo, handbook, "2026-11-27")


def test_symlinked_artifact_folder_is_not_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "static_index.html").write_text("SECRET", encoding="utf-8")
    (outside / "index.html").write_text("SECRET", encoding="utf-8")
    cache = tmp_path / "dbt"
    cache.mkdir()
    (cache / "target").symlink_to(outside)
    (cache / "colibri").symlink_to(outside)
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert not (out / "dbt-docs").exists() and not (out / "lineage-colibri").exists()
    assert "not generated in this build" in (out / "reference/dbt-docs.md").read_text("utf-8")


def test_symlinked_cache_root_publishes_nothing_and_reads_no_manifest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    real = tmp_path / "elsewhere"
    (real / "target").mkdir(parents=True)
    (real / "colibri").mkdir()
    (real / "target/static_index.html").write_text("SECRET", encoding="utf-8")
    (real / "colibri/index.html").write_text("SECRET", encoding="utf-8")
    (real / "target/manifest.json").write_text('{"nodes": {}}', encoding="utf-8")
    cache = tmp_path / "dbt"
    cache.symlink_to(real)
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    text = (out / "reference/dbt-docs.md").read_text("utf-8")
    assert not (out / "dbt-docs").exists() and not (out / "lineage-colibri").exists()
    assert "not generated in this build" in text and "Models" not in text


def test_manifest_behind_a_symlinked_target_is_not_read(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "manifest.json").write_text(
        '{"metadata": {"generated_at": "LEAK"}, "nodes": {}}', encoding="utf-8"
    )
    cache = tmp_path / "dbt"
    (cache / "colibri").mkdir(parents=True)
    (cache / "colibri/index.html").write_text("<html/>", encoding="utf-8")
    (cache / "target").symlink_to(outside)
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert "LEAK" not in (out / "reference/dbt-docs.md").read_text("utf-8")


def test_manifest_with_wrong_types_is_unreadable_not_a_crash(tmp_path: Path) -> None:
    cache = tmp_path / "dbt"
    (cache / "target").mkdir(parents=True)
    (cache / "target/static_index.html").write_text("<html/>", encoding="utf-8")
    (cache / "target/manifest.json").write_text('{"nodes": {}, "sources": 5}', encoding="utf-8")
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert "manifest unreadable" in (out / "reference/dbt-docs.md").read_text("utf-8")


def test_catalog_behind_a_symlinked_target_is_not_read(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "catalog.json").write_text(
        '{"metadata": {"generated_at": "LEAK"}, "nodes": {}}', encoding="utf-8"
    )
    cache = tmp_path / "dbt"
    (cache / "colibri").mkdir(parents=True)
    (cache / "colibri/index.html").write_text("<html/>", encoding="utf-8")
    (cache / "target").symlink_to(outside)
    out = tmp_path / "stage"
    g.gen_dbt_docs(out, cache)
    assert "LEAK" not in (out / "reference/dbt-docs.md").read_text("utf-8")
