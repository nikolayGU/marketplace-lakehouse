"""Every column of a gold consumer model is declared in dbt yml and has a description.

The reference column dictionary shows only the columns declared in yml, so a missing declaration
or an empty description silently thins it out.
"""

import shutil
import sys
from pathlib import Path

import pytest
import yaml

REAL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REAL / "tests" / "unit"))

from dbt_sql import output_columns  # noqa: E402

MARTS = Path("dbt/models/marts")
YMLS = ("_core.yml", "_marts.yml")


def gold_column_problems(repo: Path) -> list[str]:
    """Problems of the yml of the gold models against their SQL; empty when all is described."""
    problems: list[str] = []
    seen: list[str] = []
    for name in YMLS:
        data = yaml.safe_load((repo / MARTS / name).read_text(encoding="utf-8"))
        for model in data["models"]:
            seen.append(model["name"])
            sql = (repo / MARTS / f"{model['name']}.sql").read_text(encoding="utf-8")
            actual = output_columns(sql)
            columns = model.get("columns") or []
            declared = {c["name"].lower() for c in columns}
            if missing := sorted(actual - declared):
                problems.append(f"{model['name']}: not declared in yml: {', '.join(missing)}")
            if extra := sorted(declared - actual):
                problems.append(f"{model['name']}: in yml but not in SQL: {', '.join(extra)}")
            if bare := sorted(
                c["name"] for c in columns if not str(c.get("description") or "").strip()
            ):
                problems.append(f"{model['name']}: no description: {', '.join(bare)}")
    if len(seen) != 8:
        problems.append(f"expected 8 gold models in yml, found {len(seen)}")
    return problems + models_without_yml(repo, seen)


def copy_marts(tmp_path: Path) -> Path:
    shutil.copytree(REAL / MARTS, tmp_path / MARTS)
    return tmp_path


def test_real_repo_gold_columns_described() -> None:
    assert gold_column_problems(REAL) == []


def test_column_without_description_fails(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_core.yml"
    text = yml.read_text(encoding="utf-8")
    old = "        description: Order identifier, the grain of the model.\n"
    assert old in text
    yml.write_text(text.replace(old, "", 1), encoding="utf-8")
    problems = gold_column_problems(repo)
    assert problems == ["fct_orders: no description: order_id"]


def test_column_not_declared_fails(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_core.yml"
    data = yaml.safe_load(yml.read_text(encoding="utf-8"))
    model = next(m for m in data["models"] if m["name"] == "dim_customers")
    model["columns"] = [c for c in model["columns"] if c["name"] != "customer_city"]
    yml.write_text(yaml.safe_dump(data), encoding="utf-8")
    problems = gold_column_problems(repo)
    assert problems == ["dim_customers: not declared in yml: customer_city"]


@pytest.mark.parametrize("name", ["fct_orders", "dim_customers"])
def test_problem_message_names_model(tmp_path: Path, name: str) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_core.yml"
    data = yaml.safe_load(yml.read_text(encoding="utf-8"))
    model = next(m for m in data["models"] if m["name"] == name)
    model["columns"][-1]["description"] = ""
    yml.write_text(yaml.safe_dump(data), encoding="utf-8")
    assert any(p.startswith(f"{name}: no description: ") for p in gold_column_problems(repo))


def test_column_in_yml_but_not_in_sql_fails(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_marts.yml"
    text = yml.read_text(encoding="utf-8")
    assert "      - name: late_rate\n" in text
    yml.write_text(
        text.replace("      - name: late_rate\n", "      - name: late_ratio\n", 1), encoding="utf-8"
    )
    problems = gold_column_problems(repo)
    assert any(p.endswith("in yml but not in SQL: late_ratio") for p in problems)
    assert any("not declared in yml: late_rate" in p for p in problems)


def test_missing_model_fails_on_model_count(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_core.yml"
    data = yaml.safe_load(yml.read_text(encoding="utf-8"))
    data["models"] = data["models"][:-1]
    yml.write_text(yaml.safe_dump(data), encoding="utf-8")
    assert "expected 8 gold models in yml, found 7" in gold_column_problems(repo)


def test_extra_model_fails_on_model_count(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    yml = repo / MARTS / "_core.yml"
    data = yaml.safe_load(yml.read_text(encoding="utf-8"))
    extra = dict(data["models"][0])
    data["models"].append(extra)
    yml.write_text(yaml.safe_dump(data), encoding="utf-8")
    assert "expected 8 gold models in yml, found 9" in gold_column_problems(repo)


def models_without_yml(repo: Path, declared: list[str]) -> list[str]:
    """Every `.sql` model of the marts folder must have an entry in the yml."""
    return [
        f"{path.stem}: SQL model without a yml entry"
        for path in sorted((repo / MARTS).glob("*.sql"))
        if path.stem not in declared
    ]


def test_sql_model_without_yml_entry_fails(tmp_path: Path) -> None:
    repo = copy_marts(tmp_path)
    (repo / MARTS / "mart_new.sql").write_text("select 1 as x\n", encoding="utf-8")
    assert gold_column_problems(repo) == ["mart_new: SQL model without a yml entry"]
