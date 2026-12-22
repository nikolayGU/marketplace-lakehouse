# Tests and checks

Reference table of the checks in this project: the command, where it runs, whether it writes data and the state of its evidence. Audience: engineers deciding which check to run.

What each layer catches and why there are several is in [Quality](../architecture/quality.md) (chapter 10); this page does not repeat it. All commands are listed in [Make commands](make-commands.md).

## Checks at a glance

"Writes data?" says whether the check changes anything in the stack (Postgres, Kafka, Iceberg tables, Airflow state). Local stamp files are not counted.

| Check | State | Command | Scope | Where it runs | Writes data? |
|---|---|---|---|---|---|
| Lint | Verified | `make lint` | `ruff`, `mypy`, `yamllint`, `sqlfluff`, `bash -n`, `shellcheck`, `docker compose config -q` ([`Makefile`](../../../Makefile)) | local; CI job `lint-and-test` | no |
| Unit tests | Verified | `make test` | `pytest tests/unit` ([tests/README.md](../../../tests/README.md)) | local; CI job `lint-and-test` | no |
| Make check | Verified | `make check` | `make lint` and `make test` on one tree; records a local stamp ([`Makefile`](../../../Makefile)) | local only | no |
| Spark tests | Verified | `make test-spark` | the Spark unit tests in the Spark image; a skip fails the run ([tests/README.md](../../../tests/README.md#skips-on-a-host)) | local (Docker); CI job `spark-tests` | no |
| Reconcile SQL on a test database | Verified | `pytest tests/unit/test_reconcile_postgres.py` | the reconcile SQL against a throwaway Postgres database | CI step in `lint-and-test` with `RECONCILE_TEST_DSN`; skips locally unless set. Never point the variable at the stack's Postgres: the test creates and force-drops its own database ([`ci.yml`](../../../.github/workflows/ci.yml), [tests/README.md](../../../tests/README.md#skips-on-a-host)) | its own test database only |
| DAG check | Verified | `make dags-check` | DAG files import offline in the Airflow image; timeouts and retries; forced container removal; every maintenance task except `optimize` waits for the switch ([`Makefile`](../../../Makefile)) | local (Docker); CI job `airflow-image` | no |
| Alert rules | Verified by promtool, 2026-11-06; live firing of 7 of 16 rules Measured, 2026-10-23 and 2026-10-29 ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)) | `make alerts-test` | `promtool` check and test of `observability/prometheus/alerts_test.yml` | local (Docker); CI job `alerts-test` | no |
| dbt parse | Verified | `make dbt-parse` | the dbt project parses without a warehouse (`--target ci`) | local; CI job `lint-and-test` | no |
| Pre-commit hooks | Implemented | `make hooks` installs them | file hygiene, `ruff`, `yamllint`, `gitleaks` on each commit ([`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)) | local, on `git commit` | no |
| Verify | Measured, 2026-10-29 19:16 UTC ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make verify` | bronze caught up with Kafka, no offset taken twice, no gap between the first and the last offset taken per partition (the start of a partition is not checked), all seven tables in bronze, then `reconcile` | local, needs the stack | yes: runs one silver merge |
| Verify, fast | Measured, 2026-10-30 16:37 UTC ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make verify-fast` | the same without the merge | local, needs the stack | no |
| Reconcile | Measured, 2026-10-29 for rows, keys and sums, 2026-10-30 for column values ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make reconcile` | Postgres against live silver, 7 tables, by count, keys, decimal sums and a row fingerprint ([`scripts/chaos/lib.sh`](../../../scripts/chaos/lib.sh), [`scripts/reconcile_sql.py`](../../../scripts/reconcile_sql.py)) | local, needs the stack; inside `verify` and some chaos scripts | no |
| dbt tests | Measured, 2026-11-20 ([evidence, Status](../../../docs/evidence.md#status)) | `make dbt-build` | generic and singular tests of gold ([dbt/README.md](../../../dbt/README.md)); outcomes in the next section | local, needs Trino; Airflow DAG `dbt_build` | yes: builds `lake.gold` |
| `dq_checks` | Measured, 2026-10-29 ([evidence, First live run](../../../docs/evidence.md#first-live-run-2026-10-29)) | DAG `dq_checks` | periodic source, silver and gold comparison ([`airflow/dags/dq_checks.py`](../../../airflow/dags/dq_checks.py), [runbook](../../../docs/runbooks/dq-checks.md)) | Airflow, every 15 minutes | reads the lake and Postgres, sends metrics, writes no table; stores run counters and the CDC position as Airflow Variables in `postgres-meta` |
| Clean-clone smoke | Measured, green on 2026-10-29, latest run 2026-12-21 (the older version, one round) ([evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)) | workflow `smoke.yml` | `make bootstrap`, two rounds of replay and `make verify`, `make bootstrap` again on the committed sample ([`smoke.yml`](../../../.github/workflows/smoke.yml)) | CI, manual and weekly | yes, on a throwaway runner |

Full wording of the longest cells in the column Scope:

- Unit tests: `pytest tests/unit` ([tests/README.md](../../../tests/README.md)). On a host without Java 17 the Spark tests skip, and the Iceberg tests of the silver MERGE run only under `make test-spark` ([skips](../../../tests/README.md#skips-on-a-host))
- Verify: bronze caught up with Kafka, no offset taken twice, no gap between the first and the last offset taken per partition (the start of a partition is not checked), all seven tables in bronze, then `reconcile`; ends with `verify ok` ([`scripts/verify.sh`](../../../scripts/verify.sh))

## dbt test outcomes

Not every singular test warns first ([`dbt/tests/_tests.yml`](../../../dbt/tests/_tests.yml)):

- Four source-anomaly tests warn above 0 rows and fail above a threshold set by a dbt var: `assert_payments_match_order_value`, `assert_delivered_not_before_carrier`, `assert_products_have_category`, `assert_categories_have_translation`.
- `assert_mart_daily_sales_matches_full_recompute` and `assert_gold_has_no_deleted_entities` fail on any row.
- `assert_chaos_break_test` returns rows only under `--vars '{chaos_break_test: true}'`, the switch of chaos scenario 9, and is otherwise empty.

The dated run of 2026-11-20 had 0 errors and 4 warnings ([evidence, Status](../../../docs/evidence.md#status)).

## What CI runs

CI has six jobs: `lint-and-test`, `hadolint`, `alerts-test`, `spark-tests`, `airflow-image` and `minio-images` ([OPERATIONS, CI](../../../OPERATIONS.md#ci)). The smoke workflow stops at silver, so gold, the Asset chain, `dq_checks` and the dashboards rest on the dated manual runs in [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke), not on CI.

## Not part of make check, run by its own CI workflow

The handbook has its own unit tests in `handbook/tests` and a `./build.sh --check` step (diagram drift, offline links, typos, unit tests). Neither is part of `make check`. In CI the separate workflow `handbook` runs `./build.sh --check` on every pull request and push to `main` ([`handbook.yml`](../../../.github/workflows/handbook.yml), [`handbook/build.sh`](../../../handbook/build.sh)).

## Reading a result

- Silver is effectively-once in the sense that its final state equals the source for the tables and columns compared. This page does not claim exactly-once from source to sink.
- A green `make check` says nothing about live data; `verify ok` is Measured only for the runs dated in evidence.
- Labels: Implemented (code exists), Verified (a named test or check in the repository), Measured (live numbers with a date), Not proven.

## Run one test

The full suite is `make test`. To run less, use these forms from the repository root.

| What | Command | Notes |
|---|---|---|
| One unit test | `uv run pytest tests/unit/test_dags.py::test_secrets_go_to_private_environment_only -q` | writes nothing to the stack; checked on 2026-12-08: `1 passed` |
| One unit test file | `uv run pytest tests/unit/test_dags.py -q` | same |
| Spark tests | `make test-spark SPARK_TESTS=test_silver_upsert.py` | `make test-spark` runs them in the image `lakehouse/spark:dev`, for a host without Java 17; `SPARK_TESTS` is passed to pytest as is (`Makefile:171`), so it takes file names; a `file::test` id is Not proven, the default list is at `Makefile:160`, the command at `Makefile:167`; a skip fails the run |
| One dbt model | `cd dbt && uv run dbt build --profiles-dir . --target dev --select <model>` | writes to `lake.gold`; needs the stack and the approval of the owner of the data platform |
| dbt without a warehouse | `make dbt-parse` | parses the project with `--target ci`, writes nothing (`Makefile:205`) |

Import roots come from `pyproject.toml:71`: `replayer` is in `oltp/`, `spark_jobs` in `streaming/`, `lakehouse` in `airflow/dags/`. This is why `pytest` finds them without an install, and why the Spark image sees the same names. Spark tests on a host without Java 17 skip, see [Skips on a host](../../../tests/README.md#skips-on-a-host).

## Sources

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, CI](../../../OPERATIONS.md#ci)
- [evidence, Reconciliation: source against silver](../../../docs/evidence.md#reconciliation-source-against-silver)
- [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)
- [tests/README.md](../../../tests/README.md)
- [dbt/README.md](../../../dbt/README.md)
- [dq-checks runbook](../../../docs/runbooks/dq-checks.md)
- [`Makefile`](../../../Makefile)
- [`scripts/verify.sh`](../../../scripts/verify.sh)
- [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)
