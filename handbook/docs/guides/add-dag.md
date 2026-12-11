# Add a DAG or a task

## When to use

You need a new Airflow DAG, or a new task in a DAG that is not one of the maintenance DAGs. Examples: a job that runs on a schedule, a DAG that wakes when another one publishes an Asset, a Spark task that writes to silver. A new data check is a special case, see [Add a data quality check](add-quality-check.md). The maintenance DAGs `iceberg_maintenance` and `iceberg_orphans` stay as they are: their policy is [ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy), and `make dags-check` looks `iceberg_maintenance` up by name (`Makefile:192` (`iceberg_maintenance`)). A change there starts with a decision record, see [Change process](change-process.md). A new maintenance DAG (optimize, `expire_snapshots`, rewrite, orphans) changes the same policy, so it starts with a decision record too, see [Change process](change-process.md), step 3, and then follows the steps below. To change the schedule of an existing DAG, see [Change the schedule of an existing DAG](add-dag.md#change-the-schedule-of-an-existing-dag).

## Level and prerequisites

Level: intermediate. You write Python and know what a DAG, a task and a pool are. A check "on a copy" in this guide means a copy of the stand: see [Change process, Where to check](change-process.md#where-to-check-a-copy-of-the-stand).

Read first:

- [Engineering, DAGs](../engineering/dags.md) for the list of DAGs and what each one does.
- [Architecture, Building blocks](../architecture/building-blocks.md) for where Airflow sits between bronze, silver and gold.
- [Engineering, Tests](../engineering/tests.md) for what `make check` and `make dags-check` cover.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

1. `tests/unit/test_dags.py:792` (`test_the_gold_pool_has_one_slot_and_dbt_build_takes_it`): the test that pins the new wiring, written first. The per-file checks of timeouts and forced removal need no new test, they pick up a new file by itself, see step 3 of [Steps](add-dag.md#steps). Open [the file](../../../tests/unit/test_dags.py).
2. `airflow/dags/lakehouse/settings.py:26` (`GOLD_WRITERS_POOL`): shared names (pools, the Asset name, Variable names). Add a constant only if the new DAG needs one, and read step 2 of [Steps](add-dag.md#steps) first, because every DAG imports this file. The code in `airflow/dags/lakehouse/` imports no Airflow, so the unit tests run it on the host, and `.airflowignore` keeps it out of DAG parsing (`airflow/dags/.airflowignore:1` (`lakehouse/`)). Open [the file](../../../airflow/dags/lakehouse/settings.py).
3. `airflow/dags/dbt_build.py:15` (`Asset`): the DAG file, one file per DAG under `airflow/dags/<name>.py`. This one is the smallest model of a DAG with an Asset schedule. Open [the file](../../../airflow/dags/dbt_build.py).
4. `airflow/dags/lakehouse/spark_task.py:9` (`spark_job_kwargs`): the arguments of a Spark task, with forced container removal and the pool as the first argument. Use it, do not edit it: `iceberg_maintenance` and `iceberg_orphans` import it too, see step 2 of [Steps](add-dag.md#steps). Open [the file](../../../airflow/dags/lakehouse/spark_task.py).
5. `Makefile:127` (`airflow-init`): only for a new pool; the target sets the pools of the stand. Open [the file](../../../Makefile).
6. `airflow/README.md:6` (`Schedule`): the table of DAGs, with the schedule and no timeouts. Open [the file](../../../airflow/README.md).
7. `OPERATIONS.md:566` (`Schedule`): the same table in the operations document, which also carries the timeouts. Open [the file](../../../OPERATIONS.md).
8. The places that pin the number of DAGs, see step 10 of [Steps](add-dag.md#steps).
9. Only for a new Spark job: `streaming/spark_jobs/<job>.py`, a module that the Spark image starts as `run-job.sh <job> [args]` (`streaming/run-job.sh:2` (`job`)); the DAG passes `command=[job, *args]` (`airflow/dags/lakehouse/spark_task.py:10` (`command`)). Add its test file to `SPARK_TESTS` (`Makefile:160` (`SPARK_TESTS`)); `make test-spark` runs the tests in the image. Rebuild the image after the change, see [Change process](change-process.md), step 6. Sample: `432190e` (`streaming/spark_jobs/maintenance.py`, `tests/unit/test_maintenance.py`). Open [the Makefile](../../../Makefile).

## Steps

The label of each step is in [Status](add-dag.md#status) and in the [worked example](add-dag.md#worked-example).

A check "on a copy" means a separate checkout with its own stack, never the running stand: the stand has fixed container names and ports (`airflow/dags/silver_upsert.py:54` (`container_name`)), so a second stack on the same host collides with it.

1. Read a DAG that is built like the one you want. For a schedule from an Asset: `airflow/dags/dbt_build.py:15` (`Asset`). For a cron schedule and a Spark task: `airflow/dags/silver_upsert.py:30` (`schedule`). For a cron DAG that only reads: `airflow/dags/dq_checks.py:71` (`schedule`). For a maintenance DAG with Spark: `airflow/dags/iceberg_maintenance.py:35` (`dag`), sample commit `432190e`. Open [the file](../../../airflow/dags/iceberg_maintenance.py).
2. Know what a saved edit reaches. `airflow/dags` is mounted into the scheduler and the DAG processor (`docker/compose.yaml:571` (`airflow/dags`), `docker/compose.yaml:597` (`airflow/dags`)), and the processor re-reads the files every 60 seconds (`docker/airflow/airflow.env:18` (`REFRESH_INTERVAL`)); a new DAG file shows up within a minute ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). A new DAG file needs no pause: a new DAG starts paused (`docker/airflow/airflow.env:9` (`DAGS_ARE_PAUSED_AT_CREATION`), pinned by `tests/unit/test_dags.py:1073` (`test_airflow_env_pauses_new_dags`)). An edit of an existing DAG file changes that DAG: pause it first with `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags pause <dag_id>` (the form of `OPERATIONS.md:554` (`exec airflow-scheduler`), the verb of `OPERATIONS.md:576` (`pause`)), then wait until its running run ends in the Airflow UI, because a pause does not stop a run in flight (compare `OPERATIONS.md:576` (`wait until`)). An edit in `airflow/dags/lakehouse/` changes every DAG that imports the file: all five import `lakehouse.settings`, and three import `lakehouse.spark_task` (`grep -n '^from lakehouse' airflow/dags/*.py`), `iceberg_maintenance` and `iceberg_orphans` among them. A syntax error there stops the parsing and the runs of all of them. So change shared code only when the new DAG cannot carry the change in its own file or in a new module of its own. If shared code must change, the owner of the data platform approves it and names the DAGs to pause; the `iceberg_*` DAGs stay as ADR-025 sets them and are paused only with that approval. Check: the DAG shows as paused in the Airflow UI. Not proven: no commit records the pause. Check it on a copy. This step needs the approval in [What writes data and who approves](add-dag.md#what-writes-data-and-who-approves).
3. Write the test first and see it fail. A test of your own wiring follows `tests/unit/test_dags.py:792` (`test_the_gold_pool_has_one_slot_and_dbt_build_takes_it`). Three checks run for every file `airflow/dags/*.py` without a line from you (`tests/unit/test_dags.py:1133` (`DAG_FILES`)): `tests/unit/test_dags.py:1154` (`test_every_dag_ends_a_run_that_hangs`), `tests/unit/test_dags.py:1163` (`test_every_task_has_an_execution_timeout_within_the_dagrun_timeout`) and `tests/unit/test_dags.py:1194` (`test_every_task_ends_all_its_attempts_before_the_dagrun_timeout`). They read the file, not the loaded DAG, so the file must call `@dag(...)` with a `dagrun_timeout=timedelta(...)` and `default_args={"execution_timeout": timedelta(...)}` written as literals (`tests/unit/test_dags.py:1136` (`duration`)). Check: `uv run pytest tests/unit/test_dags.py -q`, the new test fails before step 4.
4. Write the DAG in `airflow/dags/<name>.py`, as in `airflow/dags/dbt_build.py:15` (`Asset`). Give the DAG `dagrun_timeout` and every task an `execution_timeout`. All attempts of a task must fit in the run: `(retries + 1) * execution_timeout + retries * retry_delay` stays below `dagrun_timeout` (`Makefile:189` (`all attempts do not fit`)). Put code that needs no Airflow into `airflow/dags/lakehouse/`, so it is tested on the host. A new Spark job needs the files of item 9 of [Files in edit order](add-dag.md#files-in-edit-order). Check: `uv run pytest tests/unit/test_dags.py -q`, last line `<n> passed in <t>s`.
5. Pick the pool by what the task writes. A task that writes silver takes `LAKE_WRITERS_POOL` (`airflow/dags/lakehouse/settings.py:23` (`LAKE_WRITERS_POOL`)); a task that writes gold takes `GOLD_WRITERS_POOL` (`airflow/dags/lakehouse/settings.py:26` (`GOLD_WRITERS_POOL`)). Both pools have one slot, so two Airflow tasks of one pool never run at once (`Makefile:128` (`lake_writers`), `Makefile:130` (`gold_writers`)). A Spark task gets its pool as the first argument of `**spark_job_kwargs(LAKE_WRITERS_POOL)`, as at `airflow/dags/silver_upsert.py:57` (`spark_job_kwargs`). A silver maintenance task (optimize, expire, rewrite) commits to silver and takes `LAKE_WRITERS_POOL`; a gold maintenance task takes `GOLD_WRITERS_POOL` ([ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy), `DECISIONS.md:442` (`Pools`)). A pool of its own would not order it with the merge. Check: `uv run pytest tests/unit/test_dags.py -q`.
6. For a new pool, add the constant to `settings.py`, a `pools set` line to `airflow-init` (`Makefile:127` (`airflow-init`)), and a test like `tests/unit/test_dags.py:801` (`test_the_lake_writers_pool_has_one_slot`), which reads the Makefile text. Check: the unit test passes. The second pool, `gold_writers`, is the sample: `0134d57` added the constant, `780795e` the line in `airflow-init`, `432190e` the test and `pool=GOLD_WRITERS_POOL` in `dbt_build.py`. Running `make airflow-init` then creates the pool in the running Airflow, which writes to the stand; see [What writes data and who approves](add-dag.md#what-writes-data-and-who-approves). Not proven: no commit records that run. Check on a copy: run it and read `airflow pools list` (`OPERATIONS.md:554` (`pools list`)).
7. For a DAG that wakes on data, the publisher lists the Asset in `outlets` (`airflow/dags/silver_upsert.py:56` (`outlets`)) and the consumer in `schedule` (`airflow/dags/dbt_build.py:15` (`Asset`)). The name comes from one constant (`airflow/dags/lakehouse/settings.py:8` (`SILVER_ASSET_NAME`)). A consumer that is paused misses the event and does not get it back, so trigger it once by hand after unpausing, with the approval in [What writes data and who approves](add-dag.md#what-writes-data-and-who-approves) ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). Check: `uv run pytest tests/unit/test_dags.py -q`. Not proven for a new Asset name: only `lake.silver` exists. Check on a copy: add a publisher and a consumer under a lab name and read the two `schedule` values in the Airflow UI.
8. A task that starts a Docker container must remove it with force: the arguments from `spark_job_kwargs` do that (`airflow/dags/lakehouse/spark_task.py:24` (`auto_remove`)), and a plain `DockerOperator(...)` must set `auto_remove="force"`. Without it a timed-out Spark job keeps writing. The unit test is `tests/unit/test_dags.py:1284` (`test_every_docker_operator_removes_its_container_with_force`). Check: `uv run pytest tests/unit/test_dags.py -q`.
9. Run the DAG check: `make dags-check`. It imports every DAG file in the Airflow image, offline (`Makefile:182` (`import_errors`)), and repeats the timeout, retry and forced-removal rules on the loaded DAGs. Check: exit 0, the last line starts with the number of DAGs and `dags import, timeouts, retry budget, force removal and the maintenance switch checked:` (`Makefile:197` (`dags import`)). Not proven: the rules came after both samples, see the [worked example](add-dag.md#worked-example), and no output of the run is recorded in a public document. Check on a copy: add a DAG without `dagrun_timeout` and read the line `<dag>: no dagrun_timeout` (`Makefile:186` (`no dagrun_timeout`)).
10. Add a row for the DAG to the two tables, `airflow/README.md:6` (`Schedule`) with the schedule, and `OPERATIONS.md:566` (`Schedule`) with the schedule and the timeouts. A new DAG also changes numbers that other files pin: `handbook/tests/test_gen_reference.py:307` (`count_dags`) fails `./build.sh --check`, and the list or the count of DAGs stands in `docs/evidence.md:25` (`iceberg_orphans`), `handbook/docs/diagrams/d02-containers/facts.md:92` (`All five DAGs`) and `handbook/docs/diagrams/d02-containers/model.d2:48` (`iceberg_orphans`). Find more with `git grep -nE 'five DAGs|iceberg_orphans' -- ':!docs/planning'`. Check: read the tables; no test compares them with the code. Sample: `84772f8` added the rows of `silver_upsert` and `dbt_build` to `OPERATIONS.md`, `617a8b0` those of `dq_checks` and `iceberg_maintenance` to `OPERATIONS.md` and `airflow/README.md`. Not proven: the pinned counts of the site, no commit adds a DAG after they existed. Check on a copy: add a DAG file and run `./build.sh --check` in `handbook/`.
11. Lint and run all unit tests: `make check`. Check: [Checks](add-dag.md#checks).
12. Read the import errors, then unpause the DAG last. First `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags list-import-errors` prints no error (`OPERATIONS.md:555` (`list-import-errors`)). Then `... airflow dags unpause <dag_id>` in the same form (`OPERATIONS.md:560` (`unpause`)). If it is `dbt_build`, trigger it once by hand, because Airflow does not queue the Asset event of a paused DAG; the unpause and the trigger need the approval in [What writes data and who approves](add-dag.md#what-writes-data-and-who-approves). Check: the first run ends green in the Airflow UI. Not proven: no commit records the unpause or the first run. Check on a copy.

### Change the schedule of an existing DAG

Example: `silver_upsert` from every 5 minutes to every 10. This changes a decision, not only a line of code.

- The schedule is one literal: `airflow/dags/silver_upsert.py:30` (`schedule`). No test pins it today (`grep -n schedule tests/unit/test_dags.py` shows only other DAGs). Write one first and see it fail, in the form of `tests/unit/test_dags.py:963-967` (`test_orphans_dag_is_a_weekly_dry_run_by_default`), which asserts the `schedule` of `iceberg_orphans` through `dag_keywords`.
- Pause the DAG before the edit and wait for its running run to end, as in step 2. Unpause it last, as in step 12.
- Two decisions set the schedule: [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), `DECISIONS.md:117` (`every 5 minutes`), and [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator), `DECISIONS.md:189` (`every 5 minutes`). A new interval needs a record or an "As built" note in the ADR, with the approval of the owner of the data platform.
- The alert `FreshnessAbove15m` fires above 900 seconds of silver lag (`observability/prometheus/alerts.yml:91` (`> 900`)). Inference from the code, not a measurement: at 10 minutes the lag can reach the interval plus the run time, so the margin to the alert is smaller. Decide whether to move the threshold in the same change.
- The chaos script `scripts/chaos/silver-kill.sh` waits for the next `*/5` border (`scripts/chaos/silver-kill.sh:6` (`*/5`)), with a limit of 360 seconds (`scripts/chaos/silver-kill.sh:116` (`SILVER_KILL_START_WAIT`)). The comment ties the wait to the 5 minute border, so with 10 minutes the limit probably is too short: check before the next chaos run.
- Find the documents that name the old interval: `git grep -nE '(\*/5|every 5 min|5 minutes|5-minute|5 min\b)' -- ':!docs/planning' ':!*.svg' ':!handbook/docs/diagrams/prototypes' ':!handbook/docs/guides/add-dag*' | grep -iE 'silver|merge|upsert'`. On 2026-12-11 it printed 60 lines in 36 files. Fix them in the same change.
- The owner of the data platform approves the change, the pause and the unpause (see [What writes data and who approves](add-dag.md#what-writes-data-and-who-approves)).

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `uv run pytest tests/unit/test_dags.py -q` | `<n> passed in <t>s` | timeouts, retry budget, forced removal, pools and Asset wiring, read from the DAG files; needs no stack and no Docker |
| `make dags-check` `Makefile:175` (`dags-check`) | exit 0; the last line is `<n> dags import, timeouts, retry budget, force removal and the maintenance switch checked: [<dag ids>]`; `Not proven`: no recorded output | every DAG file imports in the Airflow image, offline, with `docker/airflow/airflow.env`; the same timeout, retry and removal rules on the loaded DAGs; every task of `iceberg_maintenance` except `optimize` waits for the switch: the run parameter `expire_and_compact` and the task with `@task.short_circuit` (`airflow/dags/iceberg_maintenance.py:46` (`short_circuit`)); the rule knows only this DAG (`Makefile:192` (`iceberg_maintenance`)) |
| `make lint` `Makefile:138` (`lint`) | exit 0 | ruff, mypy, yamllint, sqlfluff and shell checks |
| `make check` `Makefile:157` (`check`) | exit 0 | `lint` and the unit tests, among them `tests/unit/test_dags.py` |

`make dags-check` needs the image `lakehouse/airflow:dev` (`Makefile:173` (`AIRFLOW_IMAGE`)), which `make up PROFILE=orchestrate` builds on its first run (`OPERATIONS.md:545` (`builds lakehouse/airflow:dev`)); it runs with `--network none` and reads `airflow/dags` read-only; it does not touch the stack. CI runs it as the job `airflow-image` (`.github/workflows/ci.yml:155` (`dags-check`)). The checks that read the loaded DAGs are the ones the unit tests cannot do: the DAG files are parsed as text on the host, because Airflow is not installed there.

## What writes data and who approves

- Steps 3 to 5 and 7 to 11 change files and run tests. They write nothing to the stack. Step 6 runs `make airflow-init`, which does write, see below.
- `airflow/dags` is mounted into the running Airflow. A saved edit is read by Airflow within a minute, so a DAG that is unpaused can run half-edited, and an edit of shared code in `airflow/dags/lakehouse/` reaches every DAG that imports it (step 2). Pause the DAG before the edit, wait for its running run to end, and unpause it last. The owner of the data platform approves the pause and the unpause of a DAG on the stand, and any edit of shared code; a pause of `iceberg_maintenance` or `iceberg_orphans` needs that approval by name.
- A task you add writes data when the DAG runs, not when you save the file: a silver task commits to silver through the merge or `optimize`, a gold task through dbt. The pools serialise the Airflow tasks of one pool; a task that writes a layer without its pool breaks that guarantee. The owner of the data platform approves a new task that writes silver or gold.
- `make airflow-init` writes pools to the Airflow database of the running stack. It is safe to re-run (`Makefile:127` (`airflow-init`)), and the owner of the data platform approves it for a new pool.
- A manual trigger of `silver_upsert` or `dbt_build` starts a write to silver or gold. Do it only with the approval of the owner of the data platform. While `silver_upsert` is unpaused, `make silver` and `make verify` must not run, because two processes would share one checkpoint ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).

## Rollback

1. Pause the DAG (`airflow dags pause <dag_id>`).
2. `git revert` the commit. The mount makes the reverted file visible to Airflow within a minute.
3. If the change added a pool, the pool stays in the Airflow database after the revert: `make airflow-init` only sets pools, it does not remove one. Not proven: no removal of a pool is recorded. Check on a copy: run `airflow pools delete <name>` and read `airflow pools list`.
4. A DAG that stored a Variable leaves it in the Airflow database, as `silver_upsert` does with `silver_upsert_last_bronze_snapshot` (`airflow/dags/lakehouse/settings.py:11` (`LAST_BRONZE_SNAPSHOT`)). Not proven: no revert of a DAG is recorded. Check on a copy: revert a DAG and read `airflow variables list`.
5. Unpause the DAGs you paused, with the approval above. For `dbt_build`, trigger it once.

## Worked example

Two commits built the first four DAGs, and four more commits are samples for single steps. None is a single guide step run in order, they show which files a new DAG touches.

`84772f8` added `silver_upsert` and `dbt_build`. `git show --stat 84772f8`:

| File | Change | Guide step |
|---|---|---|
| `airflow/dags/dbt_build.py` | new, 31 lines, `schedule=[Asset(SILVER_ASSET_NAME)]` | 4, 7 |
| `airflow/dags/silver_upsert.py` | new, 70 lines, cron schedule, pool `lake_writers`, `outlets=[Asset(...)]` | 4, 5, 7 |
| `airflow/dags/lakehouse/settings.py` | new, 78 lines, the pool and Asset names | 5, 7 |
| `airflow/dags/lakehouse/checks.py`, `clients.py`, `sql.py` | new, shared code | 4 |
| `airflow/dags/.airflowignore` | new, `lakehouse/` | 4 |
| `tests/unit/test_dags.py` | 81 new lines | 3 |
| `OPERATIONS.md`, `ARCHITECTURE.md`, `DECISIONS.md` | the DAG table and the decision | 10 |

`617a8b0` added `dq_checks` and `iceberg_maintenance`. `git show --stat 617a8b0`: two DAG files (85 and 34 lines), 28, 22 and 53 new lines in `checks.py`, `clients.py` and `sql.py`, a 51 line change of `tests/unit/test_dags.py`, and a 17 line change of `airflow/README.md`. It proves steps 3, 4 and 5 for a cron DAG that reads, and a pool on a plain task. It also changed the two DAG tables of step 10, but no test compares them with the code.

`2afb936` added the first pool, `lake_writers`, to `airflow-init` and set `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION`. It proves the shape of step 6 for one pool, and the new-DAGs-start-paused rule of step 2. The second pool is `0134d57`, `780795e` and `432190e`, see step 6.

`e2ae619` came later (2026-10-30) and added the timeout, retry-budget, forced-removal and fixed-name rules to `Makefile`, `tests/unit/test_dags.py` and `tests/unit/test_makefile.py`. It is the source of steps 3 and 8 and of those rules in step 9. The target `dags-check` itself came in `37638ef` (2026-10-24), and the check of the maintenance switch in `22a8748` (2026-11-10). The two samples above predate all three, so what `make dags-check` enforces today is `Not proven` by `84772f8` and `617a8b0`. The unit tests cover most of it, see [Status](add-dag.md#status).

`649cb68` is the sample for a task added to an existing DAG: it added the task `cdc_progress` to `dq_checks` (`airflow/dags/dq_checks.py`, 55 lines), with 343 lines in `tests/unit/test_dags.py`, and `0134d57` added `reconcile_values` to it the same way. They prove steps 3 and 4 for a one-task change.

They do not prove:

- the pause of an edited DAG (step 2) and the unpause with a trigger (step 12): no commit records them. `Not proven`.
- a new Asset name (step 7), the run of `make airflow-init` for a new pool (step 6), the pinned counts of the site (step 10) and the output of `make dags-check` (step 9). `Not proven`.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Steps 3, 4, 5, 8, 11 | Verified: `tests/unit/test_dags.py` covers timeouts, retry budget, forced removal and pool wiring; `84772f8`, `617a8b0`, `e2ae619`, `649cb68` are the samples |
| Step 6, files only | Verified: the unit tests read the Makefile text; `0134d57`, `780795e`, `432190e` are the samples |
| Step 10, the two tables | Implemented: `84772f8` and `617a8b0` are the samples, no test holds the tables |
| Step 9, `make dags-check` | Implemented: the target and its rules exist, and CI runs it; Not proven for this guide: no run recorded, the rules postdate the first two samples |
| Steps 2, 7, 12, the run of `make airflow-init`, the pinned counts of step 10 and the rollback | Not proven: no sample, the check is given in the step |

The guide is Implemented and Verified for a new DAG file that follows the existing pattern, and Not proven for the pause and the live unpause, the live run of `airflow-init` and a new Asset. Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
