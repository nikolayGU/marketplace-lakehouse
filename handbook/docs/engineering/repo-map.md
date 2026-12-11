# Repository map

Where things live in the repository and which file describes each folder. Audience: an engineer on the first day in the repository. The list of top-level names comes from `git ls-files | cut -d/ -f1 | sort -u`.

Run commands from the repository root. Paths in the tables are relative to it.

## Top-level folders and files

| Path | What is inside | Described in |
|---|---|---|
| `airflow` | the DAG files and the helper package `lakehouse`, and the Airflow image | [airflow/README.md](../../../airflow/README.md) |
| `connect` | the Debezium connector config and the scripts that register it and start a snapshot | [connect/README.md](../../../connect/README.md) |
| `contracts` | the CDC envelope schema and one JSON Schema contract per silver table | [contracts/README.md](../../../contracts/README.md) |
| `data` | the full dataset (fetched, not committed) and the committed 2 000-order sample | [data/README.md](../../../data/README.md) |
| `dbt` | the dbt project: staging, intermediate and mart models, seeds, macros, tests | [dbt/README.md](../../../dbt/README.md) |
| `docker` | `compose.yaml` and the build files and settings of single services (Airflow, Connect, MinIO, Postgres, Superset, Trino) | [`docker/compose.yaml`](../../../docker/compose.yaml), [Ports and profiles](ports-profiles.md) |
| `docs` | the evidence, failure scenarios, interview notes, supply chain, runbooks and images | second table below |
| `handbook` | this site: pages, generators, build script, tests | [handbook/README.md](../../../handbook/README.md) |
| `observability` | Prometheus rules and scrape config, Grafana, exporters | [observability/README.md](../../../observability/README.md) |
| `oltp` | the source system: Postgres migrations and the replayer that feeds it | [oltp/README.md](../../../oltp/README.md) |
| `scripts` | bootstrap, verify, reconcile, chaos scenarios, demos and helper scripts | [scripts/README.md](../../../scripts/README.md) |
| `streaming` | the Spark image and the Spark jobs (bronze, silver, `orders_per_minute`, maintenance) | [streaming/README.md](../../../streaming/README.md) |
| `tests` | unit tests and fixtures | [tests/README.md](../../../tests/README.md) |
| `.github` | the CI workflows `ci.yml`, `smoke.yml` and `handbook.yml` | [OPERATIONS, CI](../../../OPERATIONS.md#ci) |
| `README.md`, `ARCHITECTURE.md`, `OPERATIONS.md`, `DECISIONS.md` | overview, design, runbook of commands and the decision records | [README](../../../README.md) |
| `Makefile` | every command you run by name | [Make commands](make-commands.md) |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python version, dev dependencies, settings of ruff, mypy and pytest | [Conventions](conventions.md) |
| `.pre-commit-config.yaml`, `.sqlfluff`, `.yamllint` | settings of the pre-commit hooks and of two linters | [Conventions](conventions.md) |
| `.env.example`, `.gitignore`, `LICENSE.md` | the template of `.env` (`make secrets` generates `.env` from it), ignore rules, licence | [README, Quick start](../../../README.md#quick-start) |

Other top-level files and folders are internal working notes. You do not need to read them.

## Inside the larger folders

| Path | What is inside | Described in |
|---|---|---|
| `docker/airflow`, `docker/connect`, `docker/minio`, `docker/postgres-meta`, `docker/superset`, `docker/trino` | one folder per service that has its own image or settings; the Superset dashboards are YAML under `docker/superset/dashboards` | [Ports and profiles](ports-profiles.md) |
| `scripts/chaos` | one script per failure scenario, run as `make chaos-<name>` | [Failure scenarios](../../../docs/failure-scenarios.md) |
| `scripts/lakekeeper`, `scripts/obs`, `scripts/demo` | catalog bootstrap and table protection, the dashboard check, the watermark demo | [scripts/README.md](../../../scripts/README.md) |
| `tests/unit`, `tests/fixtures` | the pytest files; Debezium records shaped after live topics | [tests/README.md](../../../tests/README.md), [Tests and checks](tests.md) |
| `docs/runbooks` | one page per alert or failure: DAG failed, connector failed, containers, disk full, `dq_checks`, freshness, slot WAL growth, Spark stalled | [OPERATIONS](../../../OPERATIONS.md) |
| `docs/evidence.md`, `docs/failure-scenarios.md`, `docs/interview-notes.md`, `docs/supply-chain.md` | dated measurements, what each chaos script proved, interview questions, how images and actions are pinned | [Evidence](../../../docs/evidence.md), [Supply chain](../../../docs/supply-chain.md) |
| `handbook/docs`, `handbook/tools`, `handbook/tests` | the pages, the generators and checks, the handbook's own tests | [handbook/README.md](../../../handbook/README.md), [Change the handbook](../guides/change-handbook.md) |

## I want to change X

| I want to change | Start with | Guide |
|---|---|---|
| a column that already flows to silver | a migration in `oltp/migrations`, then `contracts/silver/<table>.json` | [Add or change a column](../guides/add-column.md) |
| a new source table | a migration in `oltp/migrations` | [Add a source table up to silver](../guides/add-source-table.md) |
| a gold column, a metric or a dbt model | `dbt/models/marts` and its YAML next to it | [Add a dbt model, metric or gold column](../guides/add-dbt-model.md) |
| a DAG or a task | `airflow/dags` | [Add a DAG or a task](../guides/add-dag.md) |
| an alert | `observability/prometheus/alerts.yml` and `observability/prometheus/alerts_test.yml` | [Add an alert with a runbook](../guides/add-alert.md) |
| a data quality check | `dbt/tests/_tests.yml` for gold, `airflow/dags/dq_checks.py` for the periodic comparison | [Add a data quality check](../guides/add-quality-check.md) |
| a chart or a dataset of the Superset dashboard | the YAML under `docker/superset/dashboards` | [Add a dbt model, metric or gold column](../guides/add-dbt-model.md) |
| a page or a diagram of this handbook | `handbook/docs` | [Change the handbook](../guides/change-handbook.md) |
| nothing yet, I only need a number from gold | the catalog `lake_ro` | [Connect and query gold](../guides/query-gold.md) |

Before any change, read the [change process](../guides/change-process.md): order of edits, checks, and who approves what.

## Not proven

- The tables list folders and files as `git ls-files` shows them on 2026-12-08. A new folder appears here only when someone edits this page.

## Sources

- [README](../../../README.md)
- [airflow/README.md](../../../airflow/README.md)
- [scripts/README.md](../../../scripts/README.md)
- [tests/README.md](../../../tests/README.md)
- [`docker/compose.yaml`](../../../docker/compose.yaml)
