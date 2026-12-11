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
NOT_DECLARED = "not declared"
CONSUMER_FOLDER = "marts"
CONSUMER_NAME = re.compile(r"(fct|dim|mart)_.*")  # table rule of docker/trino/etc/rules.json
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
    listed = ", ".join(f"`{source}`" for source in sources)
    head = [
        f"# {title}",
        "",
        f"Generated at build time from {listed}; do not edit.",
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


DOC_BLOCK = re.compile(r"\{%-?\s*docs\s+(\w+)\s*-?%\}(.*?)\{%-?\s*enddocs\s*-?%\}", re.S)
DOC_CALL = re.compile(r"\{\{\s*doc\(\s*['\"](\w+)['\"]\s*\)\s*\}\}")


def doc_blocks(repo: Path) -> dict[str, str]:
    blocks: dict[str, str] = {}
    for path in sorted((repo / "dbt/models").glob("**/*.md")):
        for name, body in DOC_BLOCK.findall(path.read_text(encoding="utf-8")):
            blocks[name] = " ".join(body.split())
    return blocks


def resolve_docs(text: str, blocks: dict[str, str], where: str, problems: Problems) -> str:
    def sub(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in blocks:
            problems.append(f"{where}: doc block '{name}' is not defined in dbt/models/**/*.md")
            return match.group(0)
        return blocks[name]

    return DOC_CALL.sub(sub, text)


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
                    spec.get("description") or "-",
                    spec.get("x-silver-type", "-"),
                    type_text(spec.get("type")),
                    "yes" if name in required else "no",
                    "yes" if name in pk else "no",
                ]
            )
    body = [
        "## Silver",
        "",
        "The source table of each silver table is on the data contracts page.",
        "",
    ]
    body += table(
        ["table", "column", "description", "silver type", "wire type", "required", "primary key"],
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
    consumer: list[list[object]] = []
    internal: list[list[object]] = []
    blocks = doc_blocks(repo)
    models_dir = repo / "dbt/models"
    for path in sorted(models_dir.glob("**/*.yml")):
        data = load_yaml(repo, path, problems)
        in_marts = path.relative_to(models_dir).parts[0] == CONSUMER_FOLDER
        for model in (data or {}).get("models") or []:
            name = str(model["name"])
            readable = bool(CONSUMER_NAME.match(name))
            if readable != in_marts:
                problems.append(
                    f"{rel_of(repo, path)} {name}: "
                    + (
                        "name matches the lake_ro rule but the yml is outside dbt/models/marts"
                        if readable
                        else "name does not match the lake_ro rule but the yml is in marts"
                    )
                )
            target = consumer if readable else internal
            for col in model.get("columns") or []:
                where = f"{rel_of(repo, path)} {name}.{col['name']}"
                description = resolve_docs(str(col.get("description", "")), blocks, where, problems)
                target.append(
                    [
                        name,
                        col["name"],
                        description.strip() or NOT_DECLARED,
                        column_tests(col) or "-",
                    ]
                )
    gold_header = ["model", "column", "description", "tests"]
    body += [
        "",
        "## Gold",
        "",
        "Columns are taken from the dbt descriptions (the yml of the models), so the list may be "
        "incomplete: a column that dbt does not list is missing here. A column listed without a "
        f"description shows `{NOT_DECLARED}`, which is not the same as a missing column. "
        "`describe` of the table in Trino gives the full column list.",
        "",
        "### Consumer models",
        "",
        "Models of `dbt/models/marts` (`fct_*`, `dim_*`, `mart_*`), readable through `lake_ro` "
        "for the consumer users `grafana` and `superset` (`docker/trino/etc/rules.json`).",
        "",
        *table(gold_header, consumer),
        "",
        "### Internal models",
        "",
        "Staging and intermediate models are internal build steps, not readable through `lake_ro` "
        "for the consumer users `grafana` and `superset` (`docker/trino/etc/rules.json`).",
        "",
        *table(gold_header, internal),
    ]
    return page(
        "Column dictionary", [*SILVER_SOURCES, "dbt/models/**/*.yml", "dbt/models/**/*.md"], body
    )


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
                link = f"[{Path(url).name}](../repo/{url})"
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


BIND_PREFIX = re.compile(r"^\$\{BIND_IP[^}]*\}:")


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
                ", ".join(f"`{BIND_PREFIX.sub('', str(p))}`" for p in svc.get("ports") or [])
                or "-",
                ", ".join(str(d) for d in dep_names) or "-",
            ]
        )
    body = [
        "Image digests are omitted. Ports are shown as written in the file, without the bind "
        "address prefix `${BIND_IP:?...}:`; other variables are not resolved.",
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
                    f"`{path.name}`",
                    purpose,
                ]
            )
    return rows


def count_dags(repo: Path) -> int:
    return len(dag_rows(repo, []))


def gen_dags(repo: Path, problems: Problems) -> str:
    body = [
        "Every file is in `airflow/dags/`.",
        "",
        *table(
            ["dag_id", "schedule", "paused on creation", "file", "purpose"],
            dag_rows(repo, problems),
        ),
    ]
    return page("DAGs", ["airflow/dags/*.py"], body)


# ---------------------------------------------------------------- dbt docs (optional)

DBT_REFRESH = "./build.sh dbt"
DBT_SOURCES = ["optional dbt artifacts in handbook/.cache/dbt"]


def manifest_stamp(path: Path) -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return str(data["metadata"]["generated_at"])
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"


def scrub_paths(text: str, repo: Path | None, dbt_cache: Path | None) -> str:
    """Replace absolute local paths (repo, cache, home) so the site does not leak them."""
    pairs: list[tuple[str, str]] = []
    if dbt_cache:
        pairs += [(str(dbt_cache), "<dbt-cache>"), (str(dbt_cache.resolve()), "<dbt-cache>")]
    if repo:
        pairs += [(str(repo), "<repo>"), (str(repo.resolve()), "<repo>")]
    home = Path.home()
    if len(home.parts) >= 3:  # a home of "/" or "/root" would rewrite unrelated paths
        pairs.append((str(home), "<home>"))
    for old, new in sorted(set(pairs), key=lambda p: -len(p[0])):
        text = text.replace(old, new).replace(old.replace("/", "\\/"), new)
    return re.sub(r"/home/[\w.-]+", "<home>", text)


def copy_scrubbed(source: Path, dest: Path, repo: Path | None, dbt_cache: Path | None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = source.read_text(encoding="utf-8", errors="replace")
    dest.write_text(scrub_paths(text, repo, dbt_cache), encoding="utf-8")


def published_file(path: Path | None, root: Path | None) -> bool:
    """A real file inside a real cache folder: no symlink on the cache, its folders or the file."""
    if path is None or root is None or root.is_symlink():
        return False
    if not path.is_file() or path.is_symlink() or not path.is_relative_to(root):
        return False
    # Every folder between the cache and the file must be real too.
    return path.resolve() == root.resolve() / path.relative_to(root)


def gen_dbt_docs(out: Path, dbt_cache: Path | None, repo: Path | None = None) -> None:
    """Page for the optional dbt docs and colibri artifacts; copies the HTML into the stage."""
    target = dbt_cache / "target" if dbt_cache else None
    docs_html = target / "static_index.html" if target else None
    lineage_html = dbt_cache / "colibri" / "index.html" if dbt_cache else None
    has_docs = published_file(docs_html, dbt_cache)
    has_lineage = published_file(lineage_html, dbt_cache)
    refresh = [
        f"To refresh, run `{DBT_REFRESH}` from `handbook/` with the stack up. "
        "The command builds the documentation from the dbt project and the Trino catalog "
        "metadata and does not run models. "
        "The artifacts live in `handbook/.cache/dbt/` and are not committed.",
    ]
    if not (has_docs or has_lineage) or target is None:
        body = [
            "The dbt docs site and the column lineage graph are optional artifacts: they need a "
            "running Trino and are not part of a clean build.",
            "",
            "Status: not generated in this build.",
            "",
            *refresh,
        ]
        write(out, "reference/dbt-docs.md", page("dbt docs and column lineage", DBT_SOURCES, body))
        return
    rows: list[list[object]] = []
    manifest = target / "manifest.json"
    manifest_ok = published_file(manifest, dbt_cache)
    try:
        if not manifest_ok:
            raise OSError("not a regular file inside the cache")
        data = json.loads(manifest.read_text(encoding="utf-8"))
        nodes = data.get("nodes", {})
        counts = {"model": 0, "test": 0}
        for node in nodes.values():
            kind = node.get("resource_type")
            if kind in counts:
                counts[kind] += 1
        rows = [
            ["Models", counts["model"]],
            ["Tests", counts["test"]],
            ["Sources", len(data.get("sources", {}))],
            ["Exposures", len(data.get("exposures", {}))],
        ]
    except (OSError, ValueError, AttributeError, TypeError):
        print(
            f"gen_reference: warning: could not read {manifest.name}, counts skipped",
            file=sys.stderr,
        )
    catalog = target / "catalog.json"
    catalog_stamp = manifest_stamp(catalog) if published_file(catalog, dbt_cache) else "unknown"
    body = [
        "dbt docs is the static documentation site generated by dbt from the project metadata. "
        "The column lineage graph comes from dbt-colibri. Both open as standalone pages.",
        "",
        f"- Manifest generated at: {manifest_stamp(manifest) if manifest_ok else 'unknown'}",
        f"- Catalog generated at: {catalog_stamp}",
        "",
    ]
    if rows:
        body += [*table(["Object", "Count"], rows), ""]
    else:
        body += ["Counts: manifest unreadable.", ""]
    if has_docs:
        copy_scrubbed(docs_html, out / "dbt-docs" / "index.html", repo, dbt_cache)
        body.append("- [dbt docs](../dbt-docs/index.html)")
    if has_lineage:
        copy_scrubbed(lineage_html, out / "lineage-colibri" / "index.html", repo, dbt_cache)
        body.append("- [Column lineage (dbt-colibri)](../lineage-colibri/index.html)")
    body += ["", *refresh]
    write(out, "reference/dbt-docs.md", page("dbt docs and column lineage", DBT_SOURCES, body))


# ---------------------------------------------------------------- main


def generate(
    repo: Path, out: Path, tracked: set[str] | None = None, dbt_cache: Path | None = None
) -> Problems:
    problems: Problems = []
    if tracked is None:
        tracked = stage.tracked_files(repo)
    write(out, "reference/columns.md", gen_columns(repo, problems))
    write(out, "reference/contracts.md", gen_contracts(repo, out, problems, tracked))
    write(out, "reference/alerts.md", gen_alerts(repo, out, problems, tracked))
    write(out, "engineering/make-commands.md", gen_make(repo, problems))
    write(out, "engineering/ports-profiles.md", gen_compose(repo, problems))
    write(out, "engineering/dags.md", gen_dags(repo, problems))
    gen_dbt_docs(out, dbt_cache, repo)
    write(out, "reference/gold-catalog.md", gen_marts(repo, out, problems, tracked))
    return list(dict.fromkeys(problems))


def main(argv: list[str] | None = None, tracked: set[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dbt-cache", type=Path, help="folder with target/ and colibri/ artifacts")
    args = parser.parse_args(argv)
    dbt_cache = args.dbt_cache.resolve() if args.dbt_cache else None
    problems = generate(args.repo.resolve(), args.out.resolve(), tracked, dbt_cache)
    for problem in problems:
        print(f"gen_reference: {problem}", file=sys.stderr)
    return 1 if problems else 0


# ---------------------------------------------------------------- gold catalog

MARTS_SOURCES = [
    "dbt/models/marts/*.yml",
    "dbt/models/marts/*.sql",
    "dbt/models/**/*.md",
    "dbt/tests/*.sql",
    "airflow/dags/dbt_build.py",
    "observability/prometheus/alerts.yml",
]
REF_CALL = re.compile(r"\{\{\s*ref\(\s*['\"]([\w.]+)['\"]\s*\)\s*\}\}")
REF_TEXT = re.compile(r"ref\(\s*['\"]([\w.]+)['\"]\s*\)")
THRESHOLD = re.compile(r">=\s*(\d+)")
LAYERS = (("mart_", "mart"), ("fct_", "fact"), ("dim_", "dimension"))
BUILD_DAG = "dbt_build"
SILVER_SCHEDULE = "Asset `lake.silver`"
FRESHNESS_RULES = (("GoldStaleAtRest", "fires after"), ("SilverGoldNotCompared", "after"))
OPERATIONS = "OPERATIONS.md"
FRESHNESS_LINK = f"../repo/{OPERATIONS}#slis-and-thresholds"
UPSTREAM_PLACES = (
    ("dbt/models/staging", ".sql", "staging model"),
    ("dbt/models/intermediate", ".sql", "intermediate model"),
    ("dbt/seeds", ".csv", "seed"),
)


def layer_of(name: str) -> str:
    return next((layer for prefix, layer in LAYERS if name.startswith(prefix)), "-")


def count_tests(item: dict[str, Any]) -> int:
    return sum(len(item.get(key) or []) for key in ("data_tests", "tests"))


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def model_refs(folder: Path, name: str) -> list[str] | None:
    sql = folder / f"{name}.sql"
    if not sql.is_file():
        return None
    refs = REF_CALL.findall(sql.read_text(encoding="utf-8"))
    return [ref for ref in dict.fromkeys(refs) if ref != name]


def upstream_kind(repo: Path, ref: str) -> str | None:
    for folder, suffix, kind in UPSTREAM_PLACES:
        if (repo / folder / f"{ref}{suffix}").is_file():
            return kind
    return None


def singular_tests(repo: Path) -> dict[str, list[str]]:
    tests: dict[str, list[str]] = {}
    for path in sorted((repo / "dbt/tests").glob("*.sql")):
        for ref in dict.fromkeys(REF_TEXT.findall(path.read_text(encoding="utf-8"))):
            tests.setdefault(ref, []).append(path.stem)
    return tests


def declared_owner(model: dict[str, Any]) -> str | None:
    config = model.get("config")
    for meta in (model.get("meta"), config.get("meta") if isinstance(config, dict) else None):
        owner = meta.get("owner") if isinstance(meta, dict) else None
        if isinstance(owner, dict):
            owner = owner.get("name")
        if owner:
            return str(owner)
    return None


def exposure_consumers(
    repo: Path, files: list[tuple[Path, dict[str, Any]]], models: set[str], problems: Problems
) -> dict[str, list[dict[str, Any]]]:
    consumers: dict[str, list[dict[str, Any]]] = {}
    for path, data in files:
        for exposure in data.get("exposures") or []:
            for dep in exposure.get("depends_on") or []:
                if str(dep).lstrip().startswith("source("):
                    continue
                found = REF_TEXT.search(str(dep))
                name = found.group(1) if found else str(dep)
                if name not in models:
                    problems.append(
                        f"{rel_of(repo, path)} {exposure.get('name')}: "
                        f"depends_on '{name}' is not a gold model of dbt/models/marts"
                    )
                    continue
                consumers.setdefault(name, []).append(exposure)
    return consumers


def refresh_line(repo: Path, problems: Problems) -> str:
    link = f"[`{BUILD_DAG}`](../engineering/dags.md)"
    for dag_id, schedule, *_ in dag_rows(repo, []):
        if dag_id == BUILD_DAG:
            if str(schedule) == SILVER_SCHEDULE:
                return f"after every silver merge ({schedule}), DAG {link}"
            return f"DAG {link}, schedule {schedule}"
    problems.append(f"airflow/dags: DAG {BUILD_DAG} not found, refresh line of the gold catalog")
    return f"DAG {link} not found"


def freshness_line(repo: Path, problems: Problems) -> str:
    rules = {rule["alert"]: rule for _, rule in alert_rules(repo, [])}
    runs: list[str] = []
    for alert, phrase in FRESHNESS_RULES:
        match = THRESHOLD.search(str(rules.get(alert, {}).get("expr", "")))
        if match is None:
            problems.append(f"observability/prometheus/alerts.yml: no threshold of {alert}")
            return ""
        runs.append(f"`{alert}` {phrase} {match.group(1)} runs")
    return (
        "`dq_checks` compares gold with silver at rest and counts the runs: "
        f"{runs[0]} with gold older than silver, {runs[1]} without a comparison."
    )


def consumer_line(exposure: dict[str, Any]) -> str:
    owner = (exposure.get("owner") or {}).get("name", "not declared")
    label = exposure.get("label") or exposure.get("name", "")
    url = exposure.get("url")
    where = f" ({url})" if url else ""
    return f"- {label}{where}, owner: {owner}"


def gen_marts(repo: Path, out: Path, problems: Problems, tracked: set[str]) -> str:
    blocks = doc_blocks(repo)
    marts = repo / "dbt/models/marts"
    files: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(marts.glob("*.yml")):
        data = load_yaml(repo, path, problems)
        if data is not None:
            files.append((path, data))
    entries: list[tuple[str, dict[str, Any], Path]] = []
    for path, data in files:
        for model in data.get("models") or []:
            entries.append((model["name"], model, path))
    entries.sort(key=lambda entry: entry[0])
    names = {name for name, _, _ in entries}
    for sql in sorted(marts.glob("*.sql")):
        if sql.stem not in names:
            problems.append(
                f"{rel_of(repo, sql)}: no model {sql.stem} in the yml of dbt/models/marts"
            )
    consumers = exposure_consumers(repo, files, names, problems)
    refresh = refresh_line(repo, problems)
    freshness = freshness_line(repo, problems)
    singular = singular_tests(repo)
    if not stage.safe_copy(repo, out, OPERATIONS, tracked):
        problems.append(
            f"{OPERATIONS}: not found or not tracked, freshness link of the gold catalog"
        )
    summary: list[list[object]] = [
        [
            f"[{name}](#{name})",
            layer_of(name),
            ", ".join(e.get("label") or e["name"] for e in consumers.get(name, []))
            or "no declared consumer",
        ]
        for name, _, _ in entries
    ]
    body = [
        "Gold models of `dbt/models/marts`. Upstream and consumers are taken from the dbt "
        "declarations (`ref` in the SQL, `depends_on` of the exposures), not from the lineage "
        "graphs, so they can differ from what the graphs show.",
        "",
        "## Summary",
        "",
        *table(["model", "layer", "consumers"], summary),
    ]
    for name, model, path in entries:
        where = f"{rel_of(repo, path)} {name}"
        description = resolve_docs(str(model.get("description", "")), blocks, where, problems)
        columns = model.get("columns") or []
        tests = count_tests(model) + sum(count_tests(col) for col in columns)
        refs = model_refs(path.parent, name)
        if refs is None:
            problems.append(f"{where}: no SQL file {name}.sql next to the yml")
            upstream = "no SQL file found next to the yml"
        elif not refs:
            upstream = "none"
        else:
            parts: list[str] = []
            for ref in refs:
                kind = None if ref in names else upstream_kind(repo, ref)
                if ref in names:
                    parts.append(f"[{ref}](#{ref})")
                elif kind:
                    parts.append(f"`{ref}` ({kind})")
                else:
                    problems.append(
                        f"{where}: ref '{ref}' is not a gold model, staging, intermediate or seed"
                    )
                    parts.append(f"`{ref}` (not found in dbt)")
            upstream = ", ".join(parts)
        owners = consumers.get(name, [])
        owner = declared_owner(model)
        singular_names = ", ".join(singular.get(name, [])) or "none"
        body += [
            "",
            f"## {name}",
            "",
            f"Layer: {layer_of(name)}.",
            "",
            "**Description**",
            "",
            " ".join(description.split()) or "No description in dbt.",
            "",
            f"**Columns and tests**: {plural(len(columns), 'documented column')}, "
            f"{plural(tests, 'generic test')} in the yml. "
            "Per column detail in the [Column dictionary](columns.md).",
            "",
            f"**Singular tests**: {singular_names}.",
            "",
            f"**Upstream**: {upstream}.",
            "",
            f"**Refresh**: {refresh}.",
            "",
            f"**Freshness**: see [OPERATIONS.md, SLIs and thresholds]({FRESHNESS_LINK}). "
            "There is no gauge for the age of gold "
            "([how fresh is the data](../guides/query-gold.md#how-fresh-is-the-data)). "
            f"{freshness}".rstrip(),
            "",
            "**Consumers**",
            "",
            *(
                [consumer_line(e) for e in owners]
                if owners
                else ["- no declared consumer in the dbt exposures"]
            ),
            "",
            f"**Owner**: {owner}." if owner else "**Owner**: not declared in dbt (`meta.owner`).",
            "",
            "**How to query**: [Connect and query gold](../guides/query-gold.md).",
        ]
    return page("Gold catalog", MARTS_SOURCES, body)


if __name__ == "__main__":
    raise SystemExit(main())
