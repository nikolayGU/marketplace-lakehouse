# Change process

## When to use

You have an idea for a change to this repository (a column, a model, a DAG, an alert, a check, a document) and you want to know in which order it becomes an accepted change: what to read, which checks to run and when, whether it needs a decision record, and who has to say yes before anything writes data. Read this guide first if you have not changed the repository before. The guides for a concrete change (for example [Add a dbt model, metric or gold column](add-dbt-model.md)) link back here instead of repeating the order.

## Level and prerequisites

Level: basic. You need no Spark or Airflow knowledge to follow the order; the individual guides say what each kind of change needs.

Read first:

- [What is this platform](../start/what-is-this.md) and [Architecture in 5 minutes](../start/architecture-in-5-minutes.md) for the layers a change can touch.
- [Quality gates](../architecture/quality.md) for what the checks look at and where they run.
- [Architecture, Status labels](../architecture/index.md#status-labels) for the four labels used in every guide.
- [Routes by role](../roles/index.md) to see which guide fits your role.

## Files in edit order

A change touches the same kinds of files in the same order, whatever the layer.

1. The code or configuration the change is about. Pick the guide for it in the [Guides index](index.md); the first file of that guide is where you start.
2. The test that pins the change, in `tests/unit/`. Unit tests are run by `make test` at `Makefile:154` (`test`). Open [the Makefile](../../../Makefile).
3. `DECISIONS.md:3` (`decision`): a new record, only if the change is a decision someone might question (step 3 below). Open [the file](../../../DECISIONS.md).
4. The documents that state the changed fact: `README.md:144` (`Quality`) and [OPERATIONS](../../../OPERATIONS.md) when a number, a command or a procedure changes. Open [the README](../../../README.md).
5. The CI definition `.github/workflows/ci.yml:160` (`minio-images`) only when the change adds a check that must run on every pull request; the job table is in [OPERATIONS, CI](../../../OPERATIONS.md#ci). Open [the workflow](../../../.github/workflows/ci.yml).

## Steps

The label of each step is in [Status](change-process.md#status) and in the [worked example](change-process.md#worked-example).

1. Name the layer you change: source, bronze, silver, gold, orchestration, observability or documents. Check: you can point at one guide in the [Guides index](index.md). If none fits, the change is a decision first, go to step 3.
2. Read the data invariants of [Data invariants a change must keep](change-process.md#data-invariants-a-change-must-keep). Check: you can say which of the five your change could break. Not proven: the list is a reading aid, no test checks that you read it. Check it on a copy by naming the invariant of a past commit, for example the fingerprint change in the [worked example](change-process.md#worked-example).
3. Decide whether you need a decision record. `DECISIONS.md:3` (`decision`) says "One entry per decision that someone might question". Write one when the change picks between alternatives that stay reasonable (a tool, a table layout, a guarantee, an accepted risk), changes what an earlier record says, or turns something off. Do not write one for a fix or a rename. A change to a contract always needs one: `contracts/README.md:3` (`contract`) says "Changing one is a contract change: record it in `DECISIONS.md`". Check: a new record has the five parts of `DECISIONS.md:457` (`Status`), `DECISIONS.md:460` (`Context`), `DECISIONS.md:465` (`Decision`), `DECISIONS.md:474` (`Alternatives`) and `DECISIONS.md:478` (`Consequences`), a row in the table at the top, and, when it replaces part of an older record, a note on that record's row (see `DECISIONS.md:455` (`ADR-026`)).
4. Write the change and its test together, in one commit, as `6e114af` and `8164afe` did. Writing the test first and seeing it fail is a recommendation of this guide, not a rule the repository enforces. Check: `uv run pytest tests/unit/<file> -q` passes with the change and fails without it. Not proven: git keeps one commit, so the order inside it cannot be read from history. Check it on a copy by stashing the code and running the test.
5. Run `make lint`, then `make check` (`make lint` and `make test`). They do not run everything CI runs: `dbt parse` and gitleaks are not part of `make check` (they run in CI; `make dbt-parse` runs dbt parse locally), and the Spark, DAG and alert jobs have their own targets ([OPERATIONS, CI](../../../OPERATIONS.md#ci), `OPERATIONS.md:871` (`locally`)). `make hooks` (`Makefile:16` (`hooks`)) installs the pre-commit hooks into `.git`, among them gitleaks (`.pre-commit-config.yaml:30` (`gitleaks`)), so the secret scan runs before a commit too. Run the target of the layer you changed: `make dbt-parse` (`Makefile:205` (`dbt-parse`)), `make dags-check` (`Makefile:175` (`dags-check`)), `make alerts-test` (`Makefile:150` (`alerts-test`)) or `make test-spark` (`Makefile:167` (`test-spark`)). Check: exit 0 for each. A green `make check` with a red CI run is possible.
6. If the change touches `streaming/` or `contracts/`, rebuild the Spark image, then run the full `make verify`. The full run calls `make silver` (`scripts/chaos/lib.sh:124` (`run_silver`)), which runs `spark-silver` (`Makefile:113` (`spark-silver`)) on the local image `lakehouse/spark:dev`, a tag compose never pulls (`docker/compose.yaml:400` (`pull_policy`)); the jobs and the contracts are copied into that image (`streaming/Dockerfile:33` (`spark_jobs`), `streaming/Dockerfile:36` (`contracts`)). Without a rebuild, `verify ok` says nothing about your change. The full run proves the silver MERGE and the contracts only: a change to bronze needs the long-running container `spark-bronze` recreated (`make start`, `Makefile:37` (`spark-bronze`)), a stand action that needs the approval of the owner of the data platform, and `orders_per_minute` and the maintenance jobs are held only by `make test-spark` and CI. Rebuild with `docker compose --env-file .env -f docker/compose.yaml --profile core build spark-bronze` (`OPERATIONS.md:808` (`build`)). The running `silver_upsert` picks up the new image at once, so pause it first, with the approval of the owner of the data platform, as in [Add a source table up to silver](add-source-table.md) and [Add or change a column](add-column.md). `make verify-fast` skips the merge (`scripts/verify.sh:15` (`merge`), `scripts/verify.sh:65` (`full`)) and is enough only for a change that does not alter what the merge writes. The full run writes to silver; see [What writes data and who approves](change-process.md#what-writes-data-and-who-approves). Check: the last line is `verify ok`. If `make verify` refuses because the Airflow scheduler runs, do not work around it: stopping the scheduler is an action on the stand, see [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow).
7. Edits under `airflow/dags/` and `dbt/` reach the running stand: both are mounted into Airflow (`docker/compose.yaml:571` (`dags`), `docker/compose.yaml:572` (`dbt`)), and the next `dbt_build` builds `lake.gold` from an edited model. Pause the DAG first, as in [Add a DAG or a task](add-dag.md#steps) and [Add a dbt model, metric or gold column](add-dbt-model.md#steps). Check: the DAG shows as paused in the Airflow UI. Not proven: no commit records the pause. Check it on a copy of the stand.
8. Update the documents that state the changed fact in the same commit. `tests/unit/test_docs_hygiene.py:218` (`test_relative_links_and_anchors_resolve`) fails on a broken relative link or anchor, and `tests/unit/test_docs_hygiene.py:165` (`test_no_long_dash_in_tracked_text`) on a long dash. Check: `make check` passes (it runs both tests).
9. Open the pull request. CI runs the jobs of [OPERATIONS, CI](../../../OPERATIONS.md#ci) on every pull request and push to main. Check: all jobs green. Not proven: this guide did not open a pull request, and no CI run is recorded for `6e114af`. Check it on a fork by pushing a branch with a trivial document change.

### Data invariants a change must keep

Keep these five. A change that breaks one needs a decision record and the approval of the owner of the data platform.

| Invariant | Where it is stated | What checks it |
|---|---|---|
| A rerun changes nothing: a repeated batch, merge or build gives the same result | `ARCHITECTURE.md:89` (`Re-running`) | `tests/unit/test_silver_upsert.py:321` (`test_replaying_a_batch_changes_nothing`); [Architecture, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once) |
| Silver equals the source for all seven tables: row count, set of primary keys, decimal sums, a fingerprint of every column | `OPERATIONS.md:108` (`seven`), `Makefile:68` (`reconcile`) | `make reconcile`, inside `make verify` at `scripts/verify.sh:69` (`reconcile`); the test `tests/unit/test_reconcile_sql.py:159` (`test_contracts_directory_of_the_repo_is_the_seven_tables_reconcile_knows`) pins the seven |
| Money is a decimal, never a float: a `numeric(p, s)` column arrives as `decimal(p,s)` | `contracts/README.md:29` (`decimal`) | the contract tests in `tests/unit/test_contracts.py`; the reconcile sums every decimal column |
| Deletes are soft: `_is_deleted = true` keeps the row, the consumer filters | `ARCHITECTURE.md:88` (`soft`), `DECISIONS.md:17` (`Soft`) | `tests/unit/test_silver_upsert.py` (merge tests); dbt filters the flag |
| Dates in the marts come from `order_purchase_timestamp`, not from the processing time `_updated_at` | `dbt/models/docs.md:5` (`purchase`) | the doc block and the model code; no single test is named here, `Not proven` |

## Checks

| Command | Expected last line | What it proves | Needs the stand |
|---|---|---|---|
| `make lint` | exit 0; the last line is not recorded, `Not proven` | style and types: ruff, mypy, yamllint, sqlfluff, `compose config`, shell syntax. Target: `Makefile:138` (`lint`) | needs docker and `.env`, not the running stand |
| `make test` | exit 0; the pytest summary is not recorded, `Not proven`; Spark tests skip without Java 17 | unit tests of the whole repository, among them `tests/unit/test_docs_hygiene.py` (links, anchors and long dashes of tracked Markdown, handbook pages included). Target: `Makefile:154` (`test`) | no |
| `make check` | exit 0; the last line is not recorded, `Not proven` | `lint` and `test`; not `dbt parse`, gitleaks, `dags-check`, `alerts-test` or `test-spark`. Target: `Makefile:157` (`check`) | needs docker and `.env` |
| `make verify-fast` | `verify ok` | bronze took no Kafka offset twice and has no gap, and silver equals Postgres on the seven tables; reads only, writes nothing to the lake. Target: `Makefile:65` (`verify-fast`) | yes |
| `make verify` | `verify ok` | the same after one silver merge; it writes to silver. Target: `Makefile:62` (`verify`) | yes |
| `make reconcile` | exit 0 | Postgres against silver on the seven tables, the part of `verify` that compares values. Target: `Makefile:68` (`reconcile`) | yes |
| CI, [OPERATIONS, CI](../../../OPERATIONS.md#ci) | all jobs green | lint and unit tests on a clean runner, plus image, alert and Spark jobs | no |

What each proves, in one line: `make check` proves the code and the tests agree; `make verify-fast` proves the stand holds the data the source holds right now; `make verify` proves the same after a merge, but only with a rebuilt Spark image (step 6). Neither `verify` target proves that the change is correct, only that it broke no invariant on the data in the stand. The text of `verify` is in [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) and in `README.md:144` (`Quality`).

`make verify` refuses (exit 2) while the Airflow scheduler runs or while a replayer answers on port 8000 ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) and `scripts/verify.sh:7` (`verify`)); do not work around the refusal.

### Where to check: a copy of the stand

Most steps say "check on a copy". A copy of the stand is a clean clone of the repository on another machine or VM. It is not a second stand beside the running one, and it holds no data of the running stand.

- The path: clone, `make secrets`, set `REPLAY_DATA=sample` in `.env` (`README.md:90` (`REPLAY_DATA`)), `make bootstrap`; the host needs 12 GB of memory and 20 GB of disk (`README.md:84` (`12 GB`)). CI walks the same path (`.github/workflows/smoke.yml:43` (`configuration`), `.github/workflows/smoke.yml:51` (`bootstrap`)). Carry your patch with ordinary git. Measured: smoke runs are dated in [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke); the path on your own machine is Not proven.
- The smoke workflow is a narrow copy. It runs `make bootstrap` and two rounds of `make replay-burst` and `make verify` on the sample (`.github/workflows/smoke.yml:56` (`replay-burst`)), on the branch you start it on (`workflow_dispatch`, `.github/workflows/smoke.yml:8` (`workflow_dispatch`)), so push the branch first. You cannot run a manual step in it, such as an `ALTER` or pausing a DAG.
- What does not exist: a second stand on the same host next to the running one. The port numbers are fixed in `docker/compose.yaml:74` (`BIND_IP`), only the address changes. The merge container has one name for the whole host, `airflow/dags/silver_upsert.py:54` (`lakehouse-silver-merge`), and a second stack would collide on it (`OPERATIONS.md:627` (`global`)). The image tags `lakehouse/*` (`:dev`, and also `lakehouse/superset:6.1.0` and `lakehouse/minio:<release>`) are shared, so building the clone replaces the image of the running stand (`docker/compose.yaml:275` (`lakehouse/spark:dev`), `docker/compose.yaml:760` (`lakehouse/superset:6.1.0`)). A copy of the data of the running stand (a clone of its volumes) does not exist in the repository either: a copy runs on the sample.
- So "check on a copy" means a check on such a clean stand. If you have none, the step stays Not proven. Run it on the running stand only with the approval of the owner of the data platform.

## What writes data and who approves

- Edits to tests and documents write nothing to the stand, and neither do `make lint`, `make test`, `make check` and `make verify-fast`. A rebuild of the Spark image is a stand action: the running `silver_upsert` and the maintenance DAGs pick up the new image at once (step 6). Edits under `airflow/dags/` and `dbt/` are different: they are mounted into the running Airflow (`docker/compose.yaml:571` (`dags`), `docker/compose.yaml:572` (`dbt`), `docker/compose.yaml:597` (`dags`)), so a saved edit is live; see step 7.
- Two roles approve. The owner of the data platform approves everything done to the stand and to the data: writes to the source, bronze, silver and gold, changes to source settings, pausing a DAG, and every destructive operation. One exception: the on-call engineer may unpause `dq_checks` on their own when no work in progress (a chaos scenario, a DAG edit) needs the pause; ask whoever paused it first. `dq_checks` writes no table: it reads bronze, silver, gold and Postgres, keeps its counters in Airflow Variables and sends metrics (`airflow/dags/dq_checks.py:16` (`statsd`), `airflow/dags/dq_checks.py:66` (`Variable.set`)). The owner of the data approves what data and metrics mean: a changed metric definition, a column with a new meaning. The other guides use these two names.
- Writes to silver: the full `make verify` (one silver merge) and `make silver`. Writes to `lake.gold`: `make dbt-build`, and a `dbt_build` run on an edited model. Writes to the source: `make migrate` (`Makefile:22` (`migrate`)), `make replay-load` (`Makefile:25` (`replay-load`)), `make replay-start` (`Makefile:28` (`replay-start`)), `make replay-live` (`Makefile:77` (`replay-live`)), `make replay-burst` and `make cdc-snapshot` (`Makefile:115` (`cdc-snapshot`)); see [Add a source table up to silver](add-source-table.md) and [Add or change a column](add-column.md).
- Settings of the source database or the connector, and a contract change that adds a column, are changes to the source of the data. [OPERATIONS](../../../OPERATIONS.md) calls the contract change the owner's gate (`OPERATIONS.md:254` (`gate`)).
- Destructive operations need an explicit yes each time: `make nuke` (`OPERATIONS.md:141` (`nuke`)), `make replay-reset` (`Makefile:31` (`replay-reset`)), removing the protection of a table (`OPERATIONS.md:423` (`owner`)), resetting a checkpoint (`OPERATIONS.md:785` (`Reset`)), a hand fix of a quarantined delete (`OPERATIONS.md:248` (`approves`)). A table drop on Lakekeeper removes its files; see [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog).
- Opening a pull request writes nothing to the stand. Who merges it is not recorded in the repository files this guide reads. Not proven: ask the owner of the data platform before the first merge.

## Rollback

1. A change that never reached the stand: `git revert` the commit. CI and `make check` run again on the revert.
2. A change that reached silver or gold: revert the code, then bring the data back by the guide of that layer; gold is rebuilt from silver by dbt, see [Add a dbt model, metric or gold column, Rollback](add-dbt-model.md#rollback).
3. A decision record is not deleted. Write a new record that supersedes it and mark the old row, as ADR-026 did for the image source of ADR-004 (`DECISIONS.md:455` (`ADR-026`)).

Not proven: no revert of a change that reached silver is recorded. Check it on a copy of the stand.

## Worked example

Commit `6e114af` replaced the MinIO and `mc` images with images built from the pinned source (ADR-026). It is a change with its tests, its CI job, its decision record and its documents. `git show --stat 6e114af` lists 10 files:

| File | Change | Guide place |
|---|---|---|
| `docker/minio/Dockerfile` | new, 72 lines: the build | step 1 |
| `docker/compose.yaml` | 20 lines: `build:` in place of `image:` | step 1 |
| `tests/unit/test_minio_image.py` | new, 144 lines, for example `tests/unit/test_minio_image.py:36` (`test_minio_and_mc_are_built_from_the_dockerfile_not_pulled`) | step 4 |
| `tests/unit/test_workflows.py` | 27 lines, `tests/unit/test_workflows.py:148` (`test_the_minio_images_are_built_through_the_layer_cache_in_ci`) | step 4 |
| `scripts/check-minio-images.sh` | new, 102 lines: the check the CI job runs | edit order, item 5 |
| `.github/workflows/ci.yml` | 29 lines: the job `minio-images` | edit order, item 5 |
| `.github/workflows/smoke.yml` | 6 lines | edit order, item 5 |
| `DECISIONS.md` | 70 lines: the record `DECISIONS.md:455` (`ADR-026`) with its five parts, a table row, a note on ADR-004 | step 3 |
| `OPERATIONS.md`, `README.md` | 42 and 18 lines: the procedure and the CI facts | step 8 |

The commit shows steps 1, 3 and 8 and the files of the edit order: the code, the record with the five parts, the tests, the CI job and the documents landed in one commit, and the tests of step 4 sit in it. A second commit shows a change to an invariant: `8164afe` made `make reconcile` and `make verify` compare a fingerprint of every column, with `tests/unit/test_reconcile_sql.py:137` (`test_table_the_fingerprint_does_not_know_fails_loudly`) and `tests/unit/test_reconcile_shell.py:83` (`test_changed_value_under_equal_counts_and_keys_is_a_difference`), a wording change in `DECISIONS.md` and the matching lines in `OPERATIONS.md`, `README.md` and `docs/evidence.md`.

Neither commit proves:

- step 5 and the targeted checks of step 5: no output is recorded. Not proven.
- steps 6 and 7, the live `verify` and the pause: the commits carry no output of them. The dated runs are in [evidence](../../../docs/evidence.md).
- step 9: no CI run is recorded for `6e114af`. Not proven.
- the test-first order of step 4, and the approvals: a commit does not record either.
- a change that needs a new record because it breaks an invariant: neither commit is one.

## Status

| Part | Label |
|---|---|
| Files, commands and line anchors | Implemented: the code exists |
| Steps 1, 3 and 8, and the files of `6e114af` | Verified for the tests the sample carries (`test_minio_image.py`, `test_workflows.py`) and for links and long dashes in documents (`test_docs_hygiene.py`); no test reads `DECISIONS.md`, so the record itself is Implemented only |
| `make verify` and `make verify-fast` | Measured by the dated runs in [evidence](../../../docs/evidence.md); not run for this guide |
| Steps 2, 4 (the order), 5, 6, 7, 9, the rollback of data and the approval rules | Not proven: no recorded output or sample, the check is given in the step |

The guide is Implemented for the order of changes, Verified for the tests and the document checks named above, and Not proven for the live checks and the approvals. Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
