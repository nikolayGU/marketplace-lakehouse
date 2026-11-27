"""Generate reference pages for the handbook site from repository files.

Usage: python handbook/tools/gen_reference.py --repo <repo root> --out <stage dir>

Reads contracts, dbt yml, alert rules, the Makefile, compose and DAG files and writes Markdown
pages under <out>. Files linked from a page are copied to <out>/repo/<path>. Compose
`environment` blocks are never read.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

import stage
import yaml

Problems = list[str]

DEFAULT_METADATA = [
    ("_is_deleted", "boolean"),
    ("_last_lsn", "bigint"),
    ("_updated_at", "timestamp"),
]
TECHNICAL_MEANING = {
    "_last_lsn": (
        "Postgres LSN of the last event applied to the row; null for rows read by an incremental "
        "snapshot. The merge applies only a newer LSN."
    ),
    "_is_deleted": "True after a delete event: deletes are soft, the consumer filters (ADR-009).",
    "_updated_at": "Processing time of the merge that wrote the row, not business time.",
}
SILVER_SOURCES = (
    "contracts/silver/*.json",
    "contracts/README.md",
    "streaming/spark_jobs/silver_upsert.py",
)


def cell(value: object) -> str:
    text = " ".join(str(value).split())
    return text.replace("|", "\\|")


def row(*values: object) -> str:
    return "| " + " | ".join(cell(v) for v in values) + " |"


def table(header: list[str], rows: list[list[object]]) -> list[str]:
    lines = [row(*header), "|" + "|".join("---" for _ in header) + "|"]
    lines += [row(*r) for r in rows]
    return lines


def page(title: str, sources: list[str], body: list[str]) -> str:
    head = [
        f"# {title}",
        "",
        f"Generated at build time from {', '.join(sources)}; do not edit.",
        "",
    ]
    return "\n".join(head + body).rstrip() + "\n"


def write(out: Path, rel: str, text: str) -> None:
    target = out / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def rel_of(repo: Path, path: Path) -> str:
    return path.relative_to(repo).as_posix()


def load_json(repo: Path, path: Path, problems: Problems) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problems.append(f"could not parse {rel_of(repo, path)}: {exc}")
        return None
    return data if isinstance(data, dict) else None


def load_yaml(repo: Path, path: Path, problems: Problems) -> dict[str, Any] | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        problems.append(f"could not parse {rel_of(repo, path)}: {str(exc).splitlines()[0]}")
        return None
    return data if isinstance(data, dict) else None


def type_text(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return "-" if value is None else str(value)


# ---------------------------------------------------------------- columns


def technical_columns(repo: Path) -> list[tuple[str, str]]:
    path = repo / "streaming/spark_jobs/silver_upsert.py"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return sorted(DEFAULT_METADATA)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "METADATA" for t in node.targets
        ):
            try:
                value = ast.literal_eval(node.value)
                return [(str(n), str(t)) for n, t in value]
            except (ValueError, TypeError):
                break
    return sorted(DEFAULT_METADATA)


def column_tests(column: dict[str, Any]) -> str:
    names: list[str] = []
    for key in ("data_tests", "tests"):
        for item in column.get(key) or []:
            names.append(item if isinstance(item, str) else next(iter(item)))
    return ", ".join(names)


def gen_columns(repo: Path, problems: Problems) -> str:
    rows: list[list[object]] = []
    for path in sorted((repo / "contracts/silver").glob("*.json")):
        data = load_json(repo, path, problems)
        if data is None:
            continue
        pk = data.get("x-primary-key", [])
        required = data.get("required", [])
        for name, spec in data.get("properties", {}).items():
            rows.append(
                [
                    path.stem,
                    name,
                    spec.get("x-silver-type", "-"),
                    type_text(spec.get("type")),
                    "yes" if name in required else "no",
                    "yes" if name in pk else "no",
                    data.get("x-source-table", "-"),
                    spec.get("description", ""),
                ]
            )
    body = ["## Silver", ""]
    body += table(
        [
            "table",
            "column",
            "silver type",
            "wire type",
            "required",
            "primary key",
            "source table",
            "description",
        ],
        rows,
    )
    body += [
        "",
        "### Technical columns",
        "",
        "Every silver table also gets these columns "
        "(`streaming/spark_jobs/silver_upsert.py`, `contracts/README.md`).",
        "",
    ]
    tech = [[f"`{n}`", t, TECHNICAL_MEANING.get(n, "")] for n, t in technical_columns(repo)]
    body += table(["column", "type", "meaning"], tech)
    gold: list[list[object]] = []
    for path in sorted((repo / "dbt/models").glob("**/*.yml")):
        data = load_yaml(repo, path, problems)
        for model in (data or {}).get("models") or []:
            for col in model.get("columns") or []:
                gold.append(
                    [model["name"], col["name"], col.get("description", ""), column_tests(col)]
                )
    body += ["", "## Gold", ""]
    body += table(["model", "column", "description", "tests"], gold)
    return page("Column dictionary", [*SILVER_SOURCES, "dbt/models/**/*.yml"], body)


# ---------------------------------------------------------------- contracts


def schema_rows(props: dict[str, Any], required: list[str], prefix: str = "") -> list[list[object]]:
    rows: list[list[object]] = []
    for name, spec in props.items():
        details: list[str] = []
        if "enum" in spec:
            details.append("enum: " + ", ".join(str(v) for v in spec["enum"]))
        for key in ("minimum", "maximum"):
            if key in spec:
                details.append(f"{key}: {spec[key]}")
        details += [f"{k}: {v}" for k, v in spec.items() if k.startswith("x-")]
        if "description" in spec:
            details.append(spec["description"])
        rows.append(
            [
                f"`{prefix}{name}`",
                type_text(spec.get("type")),
                "yes" if name in required else "no",
                "; ".join(details),
            ]
        )
        if isinstance(spec.get("properties"), dict):
            rows += schema_rows(spec["properties"], spec.get("required", []), f"{prefix}{name}.")
    return rows


def gen_contracts(repo: Path, out: Path, problems: Problems, tracked: set[str]) -> str:
    paths = [
        repo / "contracts/cdc-envelope.schema.json",
        *sorted((repo / "contracts/silver").glob("*.json")),
    ]
    body: list[str] = []
    header = ["field", "type", "required", "details"]
    for path in paths:
        data = load_json(repo, path, problems)
        if data is None:
            continue
        rel = rel_of(repo, path)
        stage.safe_copy(repo, out, rel, tracked)
        name = "cdc-envelope" if path.name.startswith("cdc-envelope") else f"silver/{path.stem}"
        body += [f"## {name}", "", f"Source: [{rel}](../repo/{rel})", ""]
        if "title" in data:
            body += [str(data["title"]), ""]
        if "x-source-table" in data:
            body += [
                f"Source table: `{data['x-source-table']}`. "
                f"Primary key: {', '.join(f'`{k}`' for k in data.get('x-primary-key', []))}.",
                "",
            ]
        body += table(header, schema_rows(data.get("properties", {}), data.get("required", [])))
        body.append("")
    return page(
        "Data contracts", ["contracts/cdc-envelope.schema.json", "contracts/silver/*.json"], body
    )


# ---------------------------------------------------------------- alerts


def alert_rules(repo: Path, problems: Problems) -> list[tuple[str, dict[str, Any]]]:
    path = repo / "observability/prometheus/alerts.yml"
    data = load_yaml(repo, path, problems) if path.is_file() else None
    rules: list[tuple[str, dict[str, Any]]] = []
    for group in (data or {}).get("groups") or []:
        for rule in group.get("rules") or []:
            if "alert" in rule:
                rules.append((group.get("name", ""), rule))
    return rules


def count_alert_rules(repo: Path) -> int:
    return len(alert_rules(repo, []))


def gen_alerts(repo: Path, out: Path, problems: Problems, tracked: set[str]) -> str:
    rows: list[list[object]] = []
    for group, rule in alert_rules(repo, problems):
        ann = rule.get("annotations") or {}
        url = ann.get("runbook_url", "")
        link = ""
        if url:
            if stage.safe_copy(repo, out, url, tracked):
                link = f"[{url}](../repo/{url})"
            else:
                link = url
                problems.append(f"alerts.yml: runbook not found: {url}")
        rows.append(
            [
                group,
                rule["alert"],
                rule.get("for", "-"),
                (rule.get("labels") or {}).get("severity", "-"),
                ann.get("summary", ""),
                link,
            ]
        )
    body = table(["group", "alert", "for", "severity", "summary", "runbook"], rows)
    return page("Alerts", ["observability/prometheus/alerts.yml"], body)


# ---------------------------------------------------------------- make


TARGET = re.compile(r"^([A-Za-z0-9_.%-]+):(?!=)[^#\n]*?## (.*)$")
SECTION = re.compile(r"^# -{5,} (.+?)\s*$")


def gen_make(repo: Path, problems: Problems) -> str:
    sections: list[tuple[str, list[list[object]]]] = [("general", [])]
    try:
        lines = (repo / "Makefile").read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        problems.append(f"could not parse Makefile: {exc}")
        lines = []
    for line in lines:
        if m := SECTION.match(line):
            sections.append((m.group(1), []))
        elif m := TARGET.match(line):
            sections[-1][1].append([f"`{m.group(1)}`", m.group(2)])
    body: list[str] = []
    for name, rows in sections:
        if rows:
            body += [f"## {name}", "", *table(["target", "description"], rows), ""]
    return page("Make commands", ["Makefile"], body)


# ---------------------------------------------------------------- compose


def compose_services(repo: Path, problems: Problems) -> dict[str, dict[str, Any]]:
    path = repo / "docker/compose.yaml"
    data = load_yaml(repo, path, problems) if path.is_file() else None
    services = (data or {}).get("services") or {}
    return {str(k): v for k, v in services.items() if isinstance(v, dict)}


def count_services(repo: Path) -> int:
    return len(compose_services(repo, []))


def image_or_build(svc: dict[str, Any]) -> str:
    if "image" in svc:
        return f"`{str(svc['image']).split('@')[0]}`"
    build = svc.get("build")
    if isinstance(build, dict):
        build = build.get("context", "")
    return f"build `{build}`" if build is not None else "-"


def gen_compose(repo: Path, problems: Problems) -> str:
    rows: list[list[object]] = []
    for name, svc in compose_services(repo, problems).items():
        limits = ((svc.get("deploy") or {}).get("resources") or {}).get("limits") or {}
        deps = svc.get("depends_on") or []
        dep_names = list(deps) if isinstance(deps, (list, dict)) else []
        rows.append(
            [
                name,
                ", ".join(str(p) for p in svc.get("profiles") or []) or "-",
                image_or_build(svc),
                limits.get("memory", "-"),
                ", ".join(f"`{p}`" for p in svc.get("ports") or []) or "-",
                ", ".join(str(d) for d in dep_names) or "-",
            ]
        )
    body = [
        "Image digests are omitted, ports are shown as written in the file "
        "(variables are not resolved).",
        "",
        *table(
            ["service", "profiles", "image or build", "memory limit", "ports", "depends on"], rows
        ),
    ]
    return page("Ports and profiles", ["docker/compose.yaml"], body)


# ---------------------------------------------------------------- dags


def module_constants(tree: ast.Module) -> dict[str, str]:
    consts: dict[str, str] = {}
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            consts[node.targets[0].id] = node.value.value
    return consts


def schedule_text(node: ast.expr | None, consts: dict[str, str]) -> str:
    if node is None:
        return "-"
    if isinstance(node, ast.Constant):
        return f"`{node.value}`"
    if isinstance(node, (ast.List, ast.Tuple)):
        parts: list[str] = []
        for el in node.elts:
            if isinstance(el, ast.Call) and getattr(el.func, "id", "") == "Asset" and el.args:
                arg = el.args[0]
                if isinstance(arg, ast.Constant):
                    name = str(arg.value)
                elif isinstance(arg, ast.Name):
                    name = consts.get(arg.id, arg.id)
                else:
                    name = ast.unparse(arg)
                parts.append(f"Asset `{name}`")
            else:
                parts.append(f"`{ast.unparse(el)}`")
        return ", ".join(parts)
    return f"`{ast.unparse(node)}`"


def first_paragraph(doc: str | None) -> str:
    if not doc:
        return ""
    return " ".join(doc.strip().split("\n\n")[0].split())


PAUSED_KEY = "AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION"


def paused_default(repo: Path) -> bool | None:
    """Value of the one key read from docker/airflow/airflow.env; no other key is parsed."""
    path = repo / "docker/airflow/airflow.env"
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == PAUSED_KEY:
            return value.strip().strip("\"'").lower() == "true"
    return None


def dag_rows(repo: Path, problems: Problems) -> list[list[object]]:
    default_paused = paused_default(repo)
    rows: list[list[object]] = []
    shared: dict[str, str] = {}
    for helper in sorted((repo / "airflow/dags/lakehouse").glob("*.py")):
        try:
            shared |= module_constants(ast.parse(helper.read_text(encoding="utf-8")))
        except (OSError, SyntaxError):
            continue
    for path in sorted((repo / "airflow/dags").glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError) as exc:
            problems.append(f"could not parse {rel_of(repo, path)}: {exc}")
            continue
        consts = {**shared, **module_constants(tree)}
        purpose = first_paragraph(ast.get_docstring(tree))
        for node in ast.walk(tree):
            call: ast.Call | None = None
            dag_id = ""
            if isinstance(node, ast.FunctionDef):
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call) and getattr(dec.func, "id", "") == "dag":
                        call, dag_id = dec, node.name
            elif isinstance(node, ast.Call) and getattr(node.func, "id", "") == "DAG":
                call = node
                if node.args and isinstance(node.args[0], ast.Constant):
                    dag_id = str(node.args[0].value)
            if call is None:
                continue
            kw = {k.arg: k.value for k in call.keywords if k.arg}
            if isinstance(kw.get("dag_id"), ast.Constant):
                dag_id = str(kw["dag_id"].value)
            override = kw.get("is_paused_upon_creation")
            paused = default_paused
            if isinstance(override, ast.Constant) and isinstance(override.value, bool):
                paused = override.value
            rows.append(
                [
                    dag_id,
                    schedule_text(kw.get("schedule"), consts),
                    "-" if paused is None else "yes" if paused else "no",
                    f"`{rel_of(repo, path)}`",
                    purpose,
                ]
            )
    return rows


def count_dags(repo: Path) -> int:
    return len(dag_rows(repo, []))


def gen_dags(repo: Path, problems: Problems) -> str:
    body = table(
        ["dag_id", "schedule", "paused on creation", "file", "purpose"], dag_rows(repo, problems)
    )
    return page("DAGs", ["airflow/dags/*.py"], body)


# ---------------------------------------------------------------- main


def generate(repo: Path, out: Path, tracked: set[str] | None = None) -> Problems:
    problems: Problems = []
    if tracked is None:
        tracked = stage.tracked_files(repo)
    write(out, "reference/columns.md", gen_columns(repo, problems))
    write(out, "reference/contracts.md", gen_contracts(repo, out, problems, tracked))
    write(out, "reference/alerts.md", gen_alerts(repo, out, problems, tracked))
    write(out, "engineering/make-commands.md", gen_make(repo, problems))
    write(out, "engineering/ports-profiles.md", gen_compose(repo, problems))
    write(out, "engineering/dags.md", gen_dags(repo, problems))
    return problems


def main(argv: list[str] | None = None, tracked: set[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    problems = generate(args.repo.resolve(), args.out.resolve(), tracked)
    for problem in problems:
        print(f"gen_reference: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
