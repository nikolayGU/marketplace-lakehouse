# Add a data quality check

## When to use

You found a way the data can be wrong and no check says so: a rule on a gold table, a key that must be unique in silver, a number that must match the source. This guide places the new check in the right one of three places and lists the files, tests and approvals. It does not explain what each existing check compares: that is in [Quality](../architecture/quality.md) and in [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow).

The project rule: a check is never weakened to fit a result. If a new check is red, you find out why the data is wrong; you do not loosen the check, raise a threshold or drop a column from it to turn it green. A threshold of a known source anomaly is set once, with a new fact about the source written next to it (the number of bad rows and the name of the threshold variable, as in `dbt/tests/_tests.yml:6` (`assert_payments_match_order_value`)), and with the agreement of the owner of the data. A red result of the day is never that reason. `dbt/tests/_tests.yml:23` (`assert_gold_has_no_deleted_entities`) is the strict kind: any row fails.

## Level and prerequisites

Level: intermediate. You read SQL and Python and know what an Airflow task is. "On a copy" in this guide means a copy of the stand, as defined in [Change process, Where to check](change-process.md#where-to-check-a-copy-of-the-stand).

Read first:

- [Quality](../architecture/quality.md) for the layers that are checked and why there are three kinds of check.
- [Data Reference](../data/index.md) and [Lineage](../data/lineage.md) for the table you want to check.
- [Add a dbt model, metric or gold column](add-dbt-model.md) if the check needs a new column first, and [Add a DAG or a task](add-dag.md) for the rules of the DAG folder.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

Choose the kind first.

| Kind | Use it when | Runs |
|---|---|---|
| A. dbt test on gold | a rule on one gold table or a pair of models, in SQL, with data that dbt built | in `make dbt-build` and in the DAG `dbt_build` |
| B. check in the DAG `dq_checks` | silver against itself, or a layer against Postgres, with a verdict "at rest" | every 15 minutes |
| C. reconcile of source and silver | a new silver table or a new column must match Postgres | `make reconcile`, `make verify`, and `dq_checks` |

### Kind A, a dbt test

1. `dbt/tests/assert_gold_has_no_deleted_entities.sql:1` (`Soft`): a singular test is one `select` that returns the bad rows; no rows means green. Copy its form into `dbt/tests/assert_<what>.sql`. Open [the file](../../../dbt/tests/assert_gold_has_no_deleted_entities.sql).
2. `dbt/tests/_tests.yml:23` (`assert_gold_has_no_deleted_entities`): a description of the test, with the severity and, for a known anomaly of the source, the number of bad rows and the name of the threshold variable. Open [the file](../../../dbt/tests/_tests.yml).
3. Severity, only for a known anomaly of the source: `dbt/tests/assert_payments_match_order_value.sql:7` (`warn_if`) warns above 0 and fails above a threshold from a dbt var, `dbt/tests/assert_payments_match_order_value.sql:8` (`error_if`). A new rule that must always hold has no `config`: it fails on any row. Open [the file](../../../dbt/tests/assert_payments_match_order_value.sql).
4. A rule that applies to many columns is a generic test: `dbt/tests/generic/value_in_range.sql:1` (`value_in_range`), used in `dbt/models/staging/_staging.yml:78` (`value_in_range`). Open [the file](../../../dbt/tests/generic/value_in_range.sql).
5. A unit test that pins the rule without the stand, if the rule can be read from the SQL: `tests/unit/test_dbt_soft_delete.py:95` (`test_the_scan_reads_every_model_that_has_to_filter`). Open [the file](../../../tests/unit/test_dbt_soft_delete.py).

### Kind B, a check in `dq_checks`

1. `airflow/dags/lakehouse/sql.py:25` (`duplicate_keys`): the SQL of the check, built from a table and a key. Open [the file](../../../airflow/dags/lakehouse/sql.py).
2. `airflow/dags/lakehouse/checks.py:113` (`count_differences`): the decision as a plain function of numbers, with no Airflow and no Trino, so a unit test can call it. Open [the file](../../../airflow/dags/lakehouse/checks.py). A comparison by value lives in `airflow/dags/lakehouse/reconcile.py:207` (`gold_stale`). Open [the file](../../../airflow/dags/lakehouse/reconcile.py).
3. `airflow/dags/dq_checks.py:81` (`silver_keys_unique`): the task that runs the query, prints a `dq <name>=<value>` line, sends a gauge and fails the run on a bad value. Open [the file](../../../airflow/dags/dq_checks.py).
4. `airflow/dags/dq_checks.py:478` (`silver_keys_unique`): the list at the end of the DAG, where a new task is added. The run is limited to 14 minutes and each task to 10 (`airflow/dags/dq_checks.py:75` (`dagrun_timeout`)).
5. `airflow/dags/lakehouse/settings.py:20` (`GOLD_STALE_RUNS`): a name of an Airflow Variable, if the check counts runs in a row. Open [the file](../../../airflow/dags/lakehouse/settings.py).
6. `observability/prometheus/alerts.yml:173` (`gold_stale_runs`): an alert on the gauge, if someone must be told. Gauges `lakehouse.dq.*` already reach Prometheus through one mapping, so a new name needs no new mapping. See [Add an alert with a runbook](add-alert.md). Open [the file](../../../observability/prometheus/alerts.yml).
7. `tests/unit/test_dags.py:1470` (`test_gold_older_than_silver_at_rest_counts_a_stale_run`): a test of the task with Airflow stubbed. `tests/unit/test_reconcile.py:293` (`test_gold_is_stale_only_when_silver_changed_after_the_last_rebuild`): a test of the pure function. Open [test_dags.py](../../../tests/unit/test_dags.py) and [test_reconcile.py](../../../tests/unit/test_reconcile.py).
8. `docs/runbooks/dq-checks.md:72` (`red`): what a red new task means and what to do. The rows of `dq_checks` in `OPERATIONS.md:570` (`dq_checks`) and `airflow/README.md:10` (`dq_checks`) list the tasks of the DAG. Open [the runbook](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task).
9. Threshold. A rule that must always hold has no threshold and fails the run on any bad row, as `airflow/dags/dq_checks.py:81` (`silver_keys_unique`). The tasks of `dq_checks` have no configurable threshold today: `QUIET` is a constant of the module (`airflow/dags/lakehouse/checks.py:9` (`QUIET`)), `Settings` (`airflow/dags/lakehouse/settings.py:66` (`Settings`)) reads the environment of the containers, `docker/airflow/airflow.env`, and the Airflow Variables of the project keep only state between runs (`airflow/dags/lakehouse/settings.py:20` (`GOLD_STALE_RUNS`)). A threshold for a known anomaly of the source is a decision, see [Change process](change-process.md), step 3, agreed with the owner of the data. Not proven: no commit adds a threshold to `dq_checks`.

### Kind C, the reconcile of source and silver

1. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): the columns of each table that the fingerprint covers. A table or column that is not here is not compared by value.
2. `scripts/reconcile_sql.py:41` (`value_queries`): builds the same fingerprint queries for the shell. It fails loudly for a table `reconcile.py` does not know. Open [the file](../../../scripts/reconcile_sql.py).
3. `scripts/chaos/lib.sh:264` (`reconcile`): the loop that prints one line per table and sets the exit code. Open [the file](../../../scripts/chaos/lib.sh).
4. `scripts/verify.sh:69` (`reconcile`): `make verify` stops here when silver differs from Postgres. Open [the file](../../../scripts/verify.sh).
5. `tests/unit/test_reconcile_sql.py:113` (`test_cli_value_queries_are_the_ones_the_dag_builds`) and `tests/unit/test_reconcile_shell.py:83` (`test_changed_value_under_equal_counts_and_keys_is_a_difference`). Open [test_reconcile_sql.py](../../../tests/unit/test_reconcile_sql.py) and [test_reconcile_shell.py](../../../tests/unit/test_reconcile_shell.py).

Kind C is also one of the steps of a new silver table: the entry in `TABLES` is step 10 of [Add a source table up to silver](add-source-table.md#steps).

## Steps

The label of each step is in [Status](add-quality-check.md#status) and in the [worked example](add-quality-check.md#worked-example).

1. Write down what must hold and how a bad row would look, in one sentence. Pick the kind from the table above. Check: you can state the query that returns the bad rows. Not proven: no commit records this step. Check it by writing the query and running it with `select` in the read-only catalog, see [Connect and query gold](query-gold.md).
2. Pause the DAG. Kinds B and C: `dq_checks`. Kind A: `dbt_build`, because `dbt/` is mounted into the scheduler and a saved test runs in the next build; the pause, the trigger after the unpause and the reason are in [Add a dbt model, metric or gold column](add-dbt-model.md#steps), steps 1, 8 and 10, with the sample `scripts/chaos/silver-kill.sh:78` (`pause`). `airflow/dags` is mounted read only into the scheduler, which runs the tasks (`docker/compose.yaml:571` (`airflow`)), so a saved edit is read at once. Pause first: `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags pause dq_checks`, the form of the pause in [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). A pause longer than 30 minutes fires `DqChecksStale` (`OPERATIONS.md:713` (`DqChecksStale`)). Check: the DAG shows as paused in the Airflow UI. Not proven: no commit records the pause of `dq_checks`. Check it on a copy of the stand.
3. Write the test first and see it fail. For kind B and C that is a unit test of the pure function and of the task; for kind A it is the unit test of Kind A step 5, or a run of the new test on a copy of gold. Check by kind: kind A `uv run pytest tests/unit/test_dbt_soft_delete.py -q` or the new test file; kind B and C `uv run pytest tests/unit/test_reconcile.py tests/unit/test_dags.py -q`. Each is red before step 4 and green after it. The exact last line is not recorded, `Not proven`.
4. Write the check: the SQL, the decision function and the task, or the dbt test and its YAML entry. Do not copy a threshold from the result you see now. Check: `make lint`, exit 0.
5. Run the unit tests and the offline checks: `make check`, and for kind B `make dags-check`, for kind A `make dbt-parse`. Check: [Checks](add-quality-check.md#checks).
6. If the check needs an alert, add it with its runbook, see [Add an alert with a runbook](add-alert.md). Check: `make alerts-test`. Sample: `85f84bb` added the alert `GoldStaleAtRest` and 35 lines of promtool cases. The runbook entry is not in that commit (the rule got its `runbook_url` later, `observability/prometheus/alerts.yml:178` (`runbook_url`)): Not proven here, see the guide for alerts.
7. Run the new check once on the live stand. Kind A: `make dbt-build` while `dbt_build` is paused, see [What writes data and who approves](add-quality-check.md#what-writes-data-and-who-approves). Kind B: unpause the DAG and watch the first run, or trigger it by hand: `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags trigger dq_checks` (the verb of `OPERATIONS.md:601` (`trigger`)), with the approval of the owner of the data platform. Kind C: `make reconcile`. Check: the run is green, or red for a reason you can name. Not proven: no commit records the first run of a new check. Check it on a copy.
8. If the new check is red, stop. Find out whether the data is wrong or the check is wrong. The data is the usual cause: [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow) and the runbook `docs/runbooks/dq-checks.md:72` (`red`) describe what a failed `dq_checks` task means. Fix the cause. Never relax the check to pass. Open [the runbook](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task).
9. Unpause the DAG last: `airflow dags unpause dq_checks` in the scheduler container. For kind A unpause `dbt_build` and trigger it once, see step 2. Check: the DAG runs on schedule within 15 minutes (`airflow/dags/dq_checks.py:71` (`schedule`)). Not proven: no commit records it.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `make lint` | exit 0; includes `sqlfluff lint models macros tests` in `dbt/`. Target: `Makefile:138` (`lint`) | style of the SQL and Python |
| `make check` | exit 0, the pytest summary `<n> passed`; the exact line is not recorded, `Not proven`. Target: `Makefile:157` (`check`) | `lint` and all unit tests, among them the tests of the sample commits |
| `make dags-check` | exit 0; the last line is `<n> dags import, timeouts, retry budget, force removal and the maintenance switch checked: [...]` (`Makefile:197` (`checked`)). Target: `Makefile:175` (`dags-check`) | every DAG file imports offline and every task has a timeout that fits its retries |
| `make dbt-parse` | exit 0, no `ERROR` line, `Not proven` for the exact line. Target: `Makefile:205` (`dbt-parse`) | the dbt project, the new test and its YAML parse |
| `make dbt-build` | `Done. PASS=<n> WARN=<n> ERROR=0 ...`; the run of 2026-11-20 had 0 errors and 4 warnings ([evidence](../../../docs/evidence.md)). Target: `Makefile:208` (`dbt-build`) | the new test passes on live data; needs `make start` |
| `make reconcile` | one line per table, `rows ok keys ok ... values ok`, as in the [evidence](../../../docs/evidence.md) of 2026-10-30; exit 0. Target: `Makefile:68` (`reconcile`) | Postgres and silver agree on rows, keys, sums and the fingerprint of every column |

`make lint`, `make check`, `make dags-check` and `make dbt-parse` run without the stand. `make dbt-build` and `make reconcile` need it.

## What writes data and who approves

- Editing files writes nothing, but the folders `dbt/` and `airflow/dags` are mounted into the live Airflow: see the pause in step 2.
- A dbt test only reads. `make dbt-build` writes to `lake.gold`: every table model is rebuilt in full, see [Add a dbt model, metric or gold column](add-dbt-model.md#what-writes-data-and-who-approves). A new test alone does not change a table, but the build does.
- `dq_checks` reads Postgres and Trino and sends gauges and Airflow Variables (the run counters). It writes no table. A new task that wrote a table would be a different guide.
- `make reconcile` only reads (`docs/evidence.md`: "It only reads"). `make verify` is not part of this guide: it runs a silver merge unless it is `make verify-fast`.
- The DAG folder and `dbt/` are mounted into the live Airflow. While `dq_checks` is unpaused, a saved edit runs on the next schedule, with a half-written check; while `dbt_build` is unpaused, a saved dbt test runs in the next build after a silver merge, and a red test skips the models after it (scenario 9 in [failure scenarios](../../../docs/failure-scenarios.md)). Pause before the edit, unpause last ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).
- Approval: the owner of the data platform approves the pause of a DAG, its trigger and a build into `lake.gold`. The owner of the data approves the meaning of a new rule, and any threshold of a known source anomaly. Nobody approves a weaker check: it is not allowed.

## Rollback

1. Pause `dq_checks` (kinds B and C) or `dbt_build` (kind A).
2. `git revert` the commit that added the check, its tests and its alert.
3. For kind A run the gate again (`make check`), unpause `dbt_build` and trigger it once; the test is gone, and gold is not touched. For kind B unpause the DAG and let one run pass.
4. Airflow Variables of a removed check stay in the metadata database. A Variable that nobody reads does no harm; deleting it is a manual step for the owner of the data platform.
5. If the check was red because of a real data fault, the revert hides the fault, it does not fix it. Do not use the revert for that.

Not proven: no revert of a quality check is recorded. Check it on a copy.

## Worked example

### Kind A: `f648243` and `f723d5e`

`git show --stat f648243` (10 files; the ones for this guide):

| File | Change | Guide step |
|---|---|---|
| `dbt/tests/assert_gold_has_no_deleted_entities.sql` | new file, 55 lines | Kind A 1 |
| `dbt/tests/_tests.yml` | 8 lines | Kind A 2 |
| `dbt/tests/generic/value_in_range.sql` | new file, 13 lines | Kind A 4 |
| `dbt/models/staging/_staging.yml` | 92 lines: the use of the generic tests | Kind A 4 |
| `tests/unit/test_dbt_soft_delete.py` | new file, 151 lines | Kind A 5 |

`git show --stat f723d5e` (11 files) added the four tests of known source anomalies, `dbt/tests/assert_payments_match_order_value.sql` among them (21 lines), with their entries in `dbt/tests/_tests.yml` (17 lines): the sample for the severity of Kind A 3.

The two commits prove the files and unit tests of Kind A. They do not show the pause of `dbt_build`, the build with the new test, or the rollback, and no commit adds a test the way this guide describes it from the first step: those parts are `Not proven`.

Two more commits stand for kinds B and C.

### `85f84bb`, a new check in `dq_checks`

It added the count of runs at rest in which gold is older than silver, and the alert `GoldStaleAtRest`. `git show --stat 85f84bb` lists 9 files:

| File | Change | Guide step |
|---|---|---|
| `airflow/dags/lakehouse/reconcile.py` | 41 lines: the query by snapshots and `gold_stale` | Kind B 2 |
| `airflow/dags/dq_checks.py` | 53 lines: the counting in the task `reconcile_values` | Kind B 3 |
| `airflow/dags/lakehouse/settings.py` | 3 lines: the Variable name | Kind B 5 |
| `observability/prometheus/alerts.yml` | 11 lines: the alert | Kind B 6 |
| `observability/prometheus/alerts_test.yml` | 35 lines: promtool cases | step 6 |
| `tests/unit/test_dags.py` | 163 lines: tests of the task | step 3, Kind B 7 |
| `tests/unit/test_reconcile.py` | 61 lines: tests of the pure function and the table list | step 3, Kind B 7 |
| `scripts/chaos/silver-kill.sh`, `tests/unit/test_chaos_silver_kill.py` | a chaos script and its test | not part of this guide |

The commit proves the code and the tests of a check in the DAG, and the alert with its tests. It does not show the pause of the DAG, the first live run, or the rollback.

### `8164afe`, a sample for `reconcile_sql.py` and `lib.sh`

It made `make reconcile` and `make verify` compare the fingerprint of every column, the one `dq_checks` uses. `git show --stat 8164afe` lists 13 files; the ones for this guide:

| File | Change | Guide step |
|---|---|---|
| `scripts/reconcile_sql.py` | 46 lines | Kind C 2 |
| `scripts/chaos/lib.sh` | 27 lines | Kind C 3 |
| `scripts/verify.sh` | 4 lines, comments only; the call `scripts/verify.sh:69` (`reconcile`) was there before the commit | Kind C 4 |
| `tests/unit/test_reconcile_shell.py` | new file, 128 lines | Kind C 5 |
| `tests/unit/test_reconcile_sql.py` | 46 lines | Kind C 5 |

The other files of the commit (the decision log, `OPERATIONS.md`, `README.md`, `docs/`, the rules file of the repository) are documents of the day and are not a sample of the check. The commit proves kind C for the shell side; for `verify.sh` it proves nothing, the call already existed. It does not prove a new table in `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): that is [Add a source table up to silver](add-source-table.md).

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Kind A: files and unit tests | Verified: `tests/unit/test_dbt_soft_delete.py` covers the soft delete test; `f648243` and `f723d5e` are the samples |
| Kind B and C: the code, tests and alert of the samples | Verified: unit tests and promtool cases cover them, `85f84bb` and `8164afe` are the samples |
| `dq_checks` and the reconcile on live data | Measured: `dq_checks` of 2026-10-29 16:45, every `reconcile_*_differing` 0; `make verify-fast` of 2026-10-30 16:37 UTC, 7 tables `values ok` ([evidence](../../../docs/evidence.md)); not run for this guide |
| `make dbt-build` | Measured: 2026-11-20, 0 errors, 4 warnings ([evidence](../../../docs/evidence.md)); not run for this guide |
| Kind A, a build with a new test, with `dbt_build` paused | Not proven: no commit records the pause or the build; check it on a copy of the stand |
| Steps 1, 2, 7, 9, the runbook entry of step 6 and the rollback | Not proven: no commit records them, the check is given in the step |

Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
