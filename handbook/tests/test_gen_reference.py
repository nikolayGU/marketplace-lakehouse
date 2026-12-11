"""Tests of the reference page generators, on small fixtures and on the real repo."""

import re
import shutil
import sys
from collections.abc import Callable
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
    "reference/gold-catalog.md",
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
    assert "| items | price | Unit price | decimal(10,2) | number | no | no |" in text
    assert "| items | seq | - | int | integer | yes | yes |" in text
    assert "| source table |" not in text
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


def gold_part(text: str) -> str:
    return text.split("\n## Gold\n")[1]


def internal_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    for folder, model in (("staging", "stg_x"), ("intermediate", "int_x")):
        (repo / f"dbt/models/{folder}/_{folder}.yml").parent.mkdir(parents=True, exist_ok=True)
        (repo / f"dbt/models/{folder}/_{folder}.yml").write_text(
            f"models:\n  - name: {model}\n    columns:\n      - name: raw_id\n"
            "        description: Raw key.\n",
            encoding="utf-8",
        )
    return repo


def test_columns_gold_splits_consumer_and_internal_models(tmp_path: Path) -> None:
    gold = gold_part(g.gen_columns(internal_repo(tmp_path), []))
    consumer, internal = gold.split("### Internal models")
    assert "### Consumer models" in consumer
    assert "| fct_x | x_id |" in consumer and "| dim_y | y_id |" in consumer
    assert "stg_x" not in consumer and "int_x" not in consumer
    assert "| stg_x | raw_id |" in internal and "| int_x | raw_id |" in internal
    assert "fct_x" not in internal
    assert "internal build steps" in internal.split("| model |")[0]
    assert "not readable" in internal.split("| model |")[0]


def test_columns_gold_empty_description_is_not_declared(out: Path) -> None:
    gold = gold_part(read(out, "reference/columns.md"))
    assert "| fct_x | status | not declared | accepted_values, relationships |" in gold
    assert "| dim_y | y_id | not declared | not_null |" in gold
    assert "| fct_x | x_id | Key of x. |" in gold


def yml_model(name: str, description: str = "Described.") -> str:
    return (
        f"models:\n  - name: {name}\n    columns:\n      - name: c1\n"
        f"        description: '{description}'\n"
    )


def place_yml(
    tmp_path: Path, rel: str, name: str, description: str = "Described."
) -> tuple[list[str], str]:
    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    path = repo / "dbt/models" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yml_model(name, description), encoding="utf-8")
    problems: list[str] = []
    return problems, g.gen_columns(repo, problems)


def split_gold(text: str) -> tuple[str, str]:
    consumer, internal = gold_part(text).split("### Internal models")
    return consumer, internal


def test_gold_split_follows_the_name_prefix_in_a_marts_subfolder(tmp_path: Path) -> None:
    problems, text = place_yml(tmp_path, "marts/finance/_s.yml", "fct_sub")
    consumer, internal = split_gold(text)
    assert "| fct_sub | c1 |" in consumer and "fct_sub" not in internal
    assert problems == []


def test_gold_consumer_prefix_outside_marts_is_a_problem(tmp_path: Path) -> None:
    problems, text = place_yml(tmp_path, "schema.yml", "fct_root")
    consumer, _ = split_gold(text)
    assert "| fct_root | c1 |" in consumer
    assert any("fct_root" in p and "marts" in p for p in problems)


def test_gold_internal_model_in_marts_is_a_problem(tmp_path: Path) -> None:
    problems, text = place_yml(tmp_path, "marts/_s.yml", "stg_hidden")
    consumer, internal = split_gold(text)
    assert "stg_hidden" in internal and "stg_hidden" not in consumer
    assert any("stg_hidden" in p for p in problems)


def test_gold_internal_prefix_in_staging_marts_subfolder_stays_internal(tmp_path: Path) -> None:
    problems, text = place_yml(tmp_path, "staging/marts/_s.yml", "stg_hidden")
    consumer, internal = split_gold(text)
    assert "stg_hidden" in internal and "stg_hidden" not in consumer
    assert problems == []


def test_gold_blank_description_is_not_declared(tmp_path: Path) -> None:
    _, text = place_yml(tmp_path, "marts/_b.yml", "fct_blank", "   ")
    assert "| fct_blank | c1 | not declared |" in text


def test_real_repo_consumer_models_match_the_trino_rule(tmp_path: Path) -> None:
    g.generate(REAL, tmp_path)
    consumer, internal = split_gold(read(tmp_path, "reference/columns.md"))

    def names(part: str) -> set[str]:
        rows = [line.split("|")[1].strip() for line in part.splitlines() if line.startswith("| ")]
        return {n for n in rows if n not in ("model", "")}

    assert names(consumer) and names(internal)
    assert all(re.match(r"(fct|dim|mart)_", n) for n in names(consumer))
    assert not any(re.match(r"(fct|dim|mart)_", n) for n in names(internal))


def test_gold_headings_name_the_consumer_users(out: Path) -> None:
    gold = gold_part(read(out, "reference/columns.md"))
    assert gold.count("`grafana` and `superset`") == 2
    assert gold.count("docker/trino/etc/rules.json") == 2


def test_gold_catalog_freshness_links_to_the_guide(out: Path) -> None:
    text = read(out, "reference/gold-catalog.md")
    assert "../guides/query-gold.md#how-fresh-is-the-data" in text


def test_columns_gold_header_says_list_may_be_incomplete(out: Path) -> None:
    head = gold_part(read(out, "reference/columns.md")).split("### ")[0]
    assert "may be incomplete" in head and "describe" in head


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
        "[first.md](../repo/docs/runbooks/first.md) |" in text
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
    assert "BIND_IP:?...}:" in text.split("| service")[0]  # named once, above the table
    assert "| `5432:5432` |" in text.split("| db |")[1].splitlines()[0]
    assert "${BIND_IP" not in text.split("| service")[1]
    assert "| app | core, bi | build `../app` |" in text
    assert "db" in text.split("| app |")[1]
    assert "sha256:f4c66b820c6f974249089d3d16d86a3698eae11e8746eb6644b2271031e91232" not in text


def test_dags(out: Path) -> None:
    text = read(out, "engineering/dags.md")
    assert "| one_dag | `*/5 * * * *` |" in text
    assert "| `one.py` |" in text and "airflow/dags/one.py" not in text.split("| dag_id")[1]
    assert "| second | Asset `lake.silver` |" in text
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
    assert "| source table |" not in read(tmp_path, "reference/columns.md")
    assert g.count_alert_rules(REAL) == 16
    assert g.count_services(REAL) == 27
    assert g.count_dags(REAL) == 5
    catalog = read(tmp_path, "reference/gold-catalog.md")
    headings = [line for line in catalog.splitlines() if line.startswith("## ")]
    assert len(headings) == 9 and headings[0] == "## Summary"
    assert "Data platform" in catalog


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


def section(text: str, model: str) -> str:
    parts = text.split(f"\n## {model}\n")
    assert len(parts) == 2, f"one section expected for {model}"
    return parts[1].split("\n## ")[0]


def test_gold_catalog_summary_and_one_section_per_model(out: Path) -> None:
    text = read(out, "reference/gold-catalog.md")
    assert text.startswith("# Gold catalog\n")
    assert "Generated at build time from " in text and "\u2014" not in text
    assert str(FIX) not in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Summary",
        "## dim_y",
        "## fct_x",
    ]
    assert "| [fct_x](#fct_x) | fact | Dashboard of x |" in text
    assert "| [dim_y](#dim_y) | dimension | no declared consumer |" in text


def test_gold_catalog_model_section_facts(out: Path) -> None:
    text = section(read(out, "reference/gold-catalog.md"), "fct_x")
    assert "Fact of x." in text
    assert "2 documented columns, 4 generic tests in the yml" in text
    assert "(columns.md)" in text
    assert "[dim_y](#dim_y)" in text
    assert "stg_x" in text and text.count("stg_x") == 1
    assert "after every silver merge" in text and "Asset `lake.silver`" in text
    assert "../engineering/dags.md" in text
    assert "OPERATIONS.md" in text and "no gauge for the age of gold" in text
    assert "`GoldStaleAtRest` fires after 2 runs" in text
    assert "`SilverGoldNotCompared` after 24 runs" in text
    assert "(../repo/OPERATIONS.md#slis-and-thresholds)" in text
    assert "**Singular tests**: assert_x_has_key." in text
    assert "`stg_x` (staging model)" in text and "`seed_z` (seed)" in text
    assert "**Owner**: not declared in dbt (`meta.owner`)." in text
    assert "Dashboard of x" in text and "http://127.0.0.1:9000/x" in text
    assert "Data platform" in text
    assert "not declared in dbt (`meta.owner`)" in text
    assert "../guides/query-gold.md" in text


def test_gold_catalog_model_without_consumer(out: Path) -> None:
    text = section(read(out, "reference/gold-catalog.md"), "dim_y")
    assert "no declared consumer" in text
    assert "1 documented column, 2 generic tests in the yml" in text


def test_gold_catalog_unknown_depends_on_ref_is_a_problem(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    with (repo / "dbt/models/marts/_exposures.yml").open("a", encoding="utf-8") as handle:
        handle.write("      - ref('ghost')\n")
    problems: list[str] = []
    text = g.gen_marts(repo, tmp_path / "out", problems, stage.all_files(repo))
    assert any("ghost" in p for p in problems)
    assert "## fct_x" in text


def build_catalog(tmp_path: Path, edit: Callable[[Path], None]) -> tuple[str, list[str]]:
    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    edit(repo)
    problems: list[str] = []
    text = g.gen_marts(repo, tmp_path / "out", problems, stage.all_files(repo))
    return text, problems


def append(repo: Path, rel: str, text: str) -> None:
    with (repo / rel).open("a", encoding="utf-8") as handle:
        handle.write(text)


def test_gold_catalog_layer_of_upstream_follows_the_folder(tmp_path: Path) -> None:
    text, problems = build_catalog(
        tmp_path, lambda r: append(r, "dbt/models/marts/fct_x.sql", "-- {{ ref('ghost_up') }}\n")
    )
    assert any("ghost_up" in p for p in problems)
    assert "`ghost_up` (not found" in text


def test_gold_catalog_intermediate_upstream(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        (repo / "dbt/models/intermediate").mkdir()
        (repo / "dbt/models/intermediate/int_q.sql").write_text("select 1\n")
        append(repo, "dbt/models/marts/fct_x.sql", "-- {{ ref('int_q') }}\n")

    text, problems = build_catalog(tmp_path, edit)
    assert "`int_q` (intermediate model)" in text
    assert problems == []


def test_gold_catalog_singular_tests_listed_by_name(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        (repo / "dbt/tests/assert_other.sql").write_text("select * from {{ ref('fct_x') }}\n")
        (repo / "dbt/tests/assert_unrelated.sql").write_text("select * from {{ ref('stg_x') }}\n")

    text, _ = build_catalog(tmp_path, edit)
    assert "**Singular tests**: assert_other, assert_x_has_key." in section(text, "fct_x")
    assert "**Singular tests**: none." in section(text, "dim_y")
    assert "assert_unrelated" not in text


def test_gold_catalog_owner_from_meta(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        path = repo / "dbt/models/marts/_m.yml"
        path.write_text(
            path.read_text().replace(
                "    description: Fact of x.\n",
                "    description: Fact of x.\n    meta:\n      owner: Sales team\n",
            )
        )
        path = repo / "dbt/models/marts/_dim.yml"
        path.write_text(
            path.read_text().replace(
                "    description: Dimension of y.\n",
                "    description: Dimension of y.\n    config:\n      meta:\n        owner:\n"
                "          name: Core team\n",
            )
        )

    text, _ = build_catalog(tmp_path, edit)
    assert "**Owner**: Sales team." in section(text, "fct_x")
    assert "**Owner**: Core team." in section(text, "dim_y")


def test_gold_catalog_refresh_names_silver_only_for_the_silver_asset(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        path = repo / "airflow/dags/dbt_build.py"
        path.write_text(path.read_text().replace("[Asset(SILVER_ASSET_NAME)]", "'0 * * * *'"))

    text, _ = build_catalog(tmp_path, edit)
    refresh = next(line for line in section(text, "fct_x").splitlines() if "Refresh" in line)
    assert "silver" not in refresh and "`0 * * * *`" in refresh


def test_gold_catalog_missing_build_dag_is_a_problem(tmp_path: Path) -> None:
    _, problems = build_catalog(tmp_path, lambda r: (r / "airflow/dags/dbt_build.py").unlink())
    assert any("dbt_build" in p for p in problems)


def test_gold_catalog_thresholds_come_from_alerts_yml(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        path = repo / "observability/prometheus/alerts.yml"
        path.write_text(path.read_text().replace(">= 24", ">= 36").replace(">= 2", ">= 3"))

    text, _ = build_catalog(tmp_path, edit)
    assert "`GoldStaleAtRest` fires after 3 runs" in text
    assert "`SilverGoldNotCompared` after 36 runs" in text


def test_gold_catalog_missing_threshold_rule_is_a_problem(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        path = repo / "observability/prometheus/alerts.yml"
        path.write_text(path.read_text().replace("GoldStaleAtRest", "Renamed"))

    text, problems = build_catalog(tmp_path, edit)
    assert any("GoldStaleAtRest" in p for p in problems)
    assert "fires after" not in text


def test_gold_catalog_source_in_depends_on_is_skipped(tmp_path: Path) -> None:
    _, problems = build_catalog(
        tmp_path,
        lambda r: append(r, "dbt/models/marts/_exposures.yml", "      - source('s', 't')\n"),
    )
    assert problems == []


def test_gold_catalog_model_without_sql_and_sql_without_model_are_problems(
    tmp_path: Path,
) -> None:
    def edit(repo: Path) -> None:
        (repo / "dbt/models/marts/dim_y.sql").unlink()
        (repo / "dbt/models/marts/orphan.sql").write_text("select 1\n")

    _, problems = build_catalog(tmp_path, edit)
    assert any("dim_y" in p and "no SQL" in p for p in problems)
    assert any("orphan" in p for p in problems)


def test_gold_catalog_unparsable_yml_is_reported_once(tmp_path: Path) -> None:
    def edit(repo: Path) -> None:
        (repo / "dbt/models/marts/_bad.yml").write_text("models: [unclosed\n")

    out_dir = tmp_path / "out"
    repo = tmp_path / "repo"
    shutil.copytree(FIX, repo)
    edit(repo)
    problems = g.generate(repo, out_dir, tracked=stage.all_files(repo))
    assert sum("_bad.yml" in p for p in problems) == 1


def test_gold_catalog_operations_link_target_is_copied(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    g.generate(FIX, out_dir, tracked=stage.all_files(FIX))
    assert (out_dir / "repo/OPERATIONS.md").is_file()
    _, problems = build_catalog(tmp_path, lambda r: (r / "OPERATIONS.md").unlink())
    assert any("OPERATIONS.md" in p for p in problems)


def test_consumer_name_pattern_equals_the_trino_table_rule() -> None:
    import json  # local import keeps the line numbers the guides cite

    rules = json.loads((REAL / "docker/trino/etc/rules.json").read_text(encoding="utf-8"))
    patterns = [
        rule["table"]
        for rule in rules["tables"]
        if rule.get("user") == "grafana|superset"
        and rule.get("catalog") == "lake_ro"
        and rule.get("schema") == "gold"
        and "table" in rule
    ]
    assert patterns == [g.CONSUMER_NAME.pattern], "trino rule table pattern != g.CONSUMER_NAME"


def test_gold_internal_name_containing_a_consumer_prefix_stays_internal(tmp_path: Path) -> None:
    problems, text = place_yml(tmp_path, "staging/_s.yml", "stg_dim_x")
    consumer, internal = split_gold(text)
    assert "| stg_dim_x | c1 |" in internal and "stg_dim_x" not in consumer
    assert problems == []


def test_generated_line_wraps_every_source_in_code_so_masks_are_not_emphasis(out: Path) -> None:
    for page in PAGES:
        line = next(
            ln for ln in read(out, page).splitlines() if ln.startswith("Generated at build time")
        )
        outside_code = re.sub(r"`[^`]*`", "", line)
        assert "*" not in outside_code, line
    assert "`contracts/silver/*.json`" in read(out, "reference/columns.md")


def test_dag_file_column_holds_a_bare_file_name(out: Path) -> None:
    dags = read(out, "engineering/dags.md")
    assert "/" not in "".join(re.findall(r"\| `([^`]*\.py)` \|", dags)), (
        "file column holds a bare file name"
    )


def test_columns_tables_have_no_wide_unused_column(out: Path) -> None:
    text = read(out, "reference/columns.md")
    silver = text.split("## Silver")[1].split("###")[0]
    header = next(line for line in silver.splitlines() if line.startswith("| table"))
    cells = [c.strip() for c in header.strip("|").split("|")]
    assert cells.index("description") == cells.index("column") + 1
    assert len(cells) <= 7


def test_real_contracts_page_names_the_source_table_of_each_silver_table(tmp_path: Path) -> None:
    g.generate(REAL, tmp_path)
    text = read(tmp_path, "reference/contracts.md")
    sections = text.split("\n## silver/")[1:]
    assert len(sections) == 7
    for section in sections:
        assert "Source table: `shop." in section.split("\n## ")[0], section[:40]
