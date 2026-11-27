"""Tests of the reference page generators, on small fixtures and on the real repo."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import gen_reference as g
import stage

FIX = Path(__file__).parent / "fixtures" / "gen_reference"
REAL = Path(__file__).resolve().parents[2]
PAGES = [
    "reference/columns.md",
    "reference/contracts.md",
    "reference/alerts.md",
    "engineering/make-commands.md",
    "engineering/ports-profiles.md",
    "engineering/dags.md",
]


@pytest.fixture(scope="module")
def out(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("stage")
    g.generate(FIX, path, tracked=stage.all_files(FIX))
    return path


def read(out: Path, page: str) -> str:
    return (out / page).read_text(encoding="utf-8")


def test_every_page_has_h1_and_generated_line(out: Path) -> None:
    for page in PAGES:
        lines = read(out, page).splitlines()
        assert lines[0].startswith("# ")
        assert any(
            line.startswith("Generated at build time from ") and line.endswith("; do not edit.")
            for line in lines[:4]
        )


def test_no_long_dashes_or_absolute_paths(out: Path) -> None:
    for page in PAGES:
        text = read(out, page)
        assert "\u2013" not in text and "\u2014" not in text
        assert str(FIX) not in text and str(out) not in text


def test_columns_silver_and_technical(out: Path) -> None:
    text = read(out, "reference/columns.md")
    assert "| items | price | decimal(10,2) | number | no | no | shop.items | Unit price |" in text
    assert "| items | seq | int | integer | yes | yes | shop.items |" in text
    for col, typ in [
        ("_last_lsn", "bigint"),
        ("_is_deleted", "boolean"),
        ("_updated_at", "timestamp"),
    ]:
        assert f"`{col}`" in text and typ in text
    assert "streaming/spark_jobs/silver_upsert.py" in text


def test_columns_gold_tests(out: Path) -> None:
    text = read(out, "reference/columns.md")
    assert "| fct_x | x_id | Key of x. | unique, not_null |" in text
    assert "accepted_values, relationships" in text


def test_contracts_envelope_first_with_links_and_copy(out: Path) -> None:
    text = read(out, "reference/contracts.md")
    assert text.index("cdc-envelope") < text.index("silver/items")
    assert "(../repo/contracts/cdc-envelope.schema.json)" in text
    assert "(../repo/contracts/silver/items.json)" in text
    assert "source.lsn" in text and "integer, null" in text
    assert "enum: c, d" in text
    assert "null on \\| snapshot" in text
    assert (out / "repo/contracts/silver/items.json").is_file()
    assert (out / "repo/contracts/cdc-envelope.schema.json").is_file()


def test_alerts(out: Path) -> None:
    text = read(out, "reference/alerts.md")
    assert (
        "| g1 | FirstAlert | 1m | page | First is down | "
        "[docs/runbooks/first.md](../repo/docs/runbooks/first.md) |" in text
    )
    assert "| g1 | SecondAlert | - | ticket | Second |" in text
    assert (out / "repo/docs/runbooks/first.md").read_text() == "# first runbook\n"


def test_make_commands_sections_and_order(out: Path) -> None:
    text = read(out, "engineering/make-commands.md")
    assert text.index("## setup") < text.index("## quality")
    assert "| `secrets` | create .env |" in text
    assert "start \\| with pipe" in text
    assert "`chaos-%`" in text
    assert "internal" not in text
    assert text.index("`help`") < text.index("`secrets`")


def test_ports_profiles_hides_environment(out: Path) -> None:
    text = read(out, "engineering/ports-profiles.md")
    assert "SUPERSECRET" not in text and "POSTGRES_PASSWORD" not in text
    assert "| db |" in text and "core" in text and "768M" in text
    assert "${BIND_IP:?set}:5432:5432" in text
    assert "| app | core, bi | build `../app` |" in text
    assert "db" in text.split("| app |")[1]
    assert "sha256:f4c66b820c6f974249089d3d16d86a3698eae11e8746eb6644b2271031e91232" not in text


def test_dags(out: Path) -> None:
    text = read(out, "engineering/dags.md")
    assert "| one_dag | `*/5 * * * *` |" in text
    assert "Asset `lake.silver`" in text
    assert "one: first paragraph continues here." in text
    assert "Second paragraph" not in text
    assert "helper" not in text
    assert "yes" in text.split("| one_dag |")[1].splitlines()[0]


def test_dag_paused_column_uses_env_default_and_overrides(out: Path) -> None:
    text = read(out, "engineering/dags.md")
    paused = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells[0] in {"one_dag", "second", "third"}:
            paused[cells[0]] = cells[2]
    assert paused == {"one_dag": "yes", "second": "yes", "third": "no"}
    assert "should-not-appear" not in text


def test_unparsable_file_is_reported_not_fatal(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "contracts/silver").mkdir(parents=True)
    (repo / "contracts/silver/bad.json").write_text("{not json")
    problems = g.generate(repo, tmp_path / "out", tracked={"contracts/silver/bad.json"})
    assert any("bad.json" in p for p in problems)


def test_main_exits_nonzero_when_a_file_cannot_be_parsed(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "contracts/silver").mkdir(parents=True)
    (repo / "contracts/silver/bad.json").write_text("{not json")
    code = g.main(["--repo", str(repo), "--out", str(tmp_path / "out")], tracked=set())
    assert code == 1


def test_alert_runbook_outside_the_repo_or_secret_is_not_copied(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "observability/prometheus").mkdir(parents=True)
    (tmp_path / "x.md").write_text("outside")
    (repo / ".env").write_text("A=1")
    rules = "\n".join(
        f"      - alert: A{i}\n        expr: up\n        annotations:\n          runbook_url: {url}"
        for i, url in enumerate(["../x.md", ".env"])
    )
    (repo / "observability/prometheus/alerts.yml").write_text(
        f"groups:\n  - name: g\n    rules:\n{rules}\n"
    )
    out = tmp_path / "out"
    problems = g.generate(repo, out, tracked={".env", "observability/prometheus/alerts.yml"})
    assert sum("runbook not found" in p for p in problems) == 2
    assert not list(out.rglob("x.md")) and not (out / "repo/.env").exists()


def test_real_repo_smoke(tmp_path: Path) -> None:
    problems = g.generate(REAL, tmp_path)
    assert problems == []
    for page in PAGES:
        text = (tmp_path / page).read_text(encoding="utf-8")
        assert text.startswith("# ")
        assert "Generated at build time from " in text
        assert "\u2014" not in text and str(REAL) not in text
    assert len(list((REAL / "contracts/silver").glob("*.json"))) == 7
    assert read(tmp_path, "reference/columns.md").count("| shop.") >= 7
    assert g.count_alert_rules(REAL) == 16
    assert g.count_services(REAL) == 27
    assert g.count_dags(REAL) == 5


def test_main_does_not_call_every_problem_a_parse_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    (repo / "observability/prometheus").mkdir(parents=True)
    (repo / "observability/prometheus/alerts.yml").write_text(
        "groups:\n  - name: g\n    rules:\n      - alert: A\n        expr: up\n"
        "        annotations:\n          runbook_url: docs/missing.md\n"
    )
    code = g.main(["--repo", str(repo), "--out", str(tmp_path / "out")], tracked=set())
    err = capsys.readouterr().err
    lines = [line for line in err.splitlines() if "runbook not found" in line]
    assert code == 1 and len(lines) == 1 and "could not parse" not in lines[0]


def docs_repo(tmp_path: Path, block_name: str) -> Path:
    import shutil

    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    models = repo / "dbt/models"
    (models / "docs.md").write_text(
        "{% docs gmv %}\nGMV is the sum of price.\nSecond line.\n{% enddocs %}\n", encoding="utf-8"
    )
    (models / "marts/_docs.yml").write_text(
        "models:\n  - name: m_docs\n    columns:\n      - name: gmv\n"
        f"        description: \"{{{{ doc('{block_name}') }}}}\"\n",
        encoding="utf-8",
    )
    return repo


def test_columns_substitutes_doc_blocks(tmp_path: Path) -> None:
    problems: list[str] = []
    text = g.gen_columns(docs_repo(tmp_path, "gmv"), problems)
    assert "GMV is the sum of price. Second line." in text
    assert "doc(" not in text
    assert not any("gmv" in p for p in problems)


def test_columns_unknown_doc_block_is_a_problem(tmp_path: Path) -> None:
    problems: list[str] = []
    g.gen_columns(docs_repo(tmp_path, "nope"), problems)
    assert any("nope" in p for p in problems)
