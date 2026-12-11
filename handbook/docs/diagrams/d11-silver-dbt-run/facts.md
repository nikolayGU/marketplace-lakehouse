# Facts behind the activity diagram (d11)

Purpose: one run of the DAG `silver_upsert` and the run of `dbt_build` that its Asset event starts: task order, branches, pools. Level: UML activity, orchestration of two DAGs. Paths are relative to the repository root.

## DAG silver_upsert

| Node or label | file:line | Quote |
|---|---|---|
| DAG silver_upsert, every 5 min, max_active_runs 1, run timeout 30 min | `airflow/dags/silver_upsert.py:30`, `:33`, `:34` | `schedule="*/5 * * * *"`; `max_active_runs=1`; `dagrun_timeout=timedelta(minutes=30)` |
| 1 retry per task, 10 min per task | `airflow/dags/silver_upsert.py:35-39`; `OPERATIONS.md:568` | `"retries": 1`; `"retry_delay": timedelta(minutes=1)`; `"execution_timeout": timedelta(minutes=10)` |
| bronze_has_new_snapshot, @task.short_circuit | `airflow/dags/silver_upsert.py:43-50` | `@task.short_circuit`; `def bronze_has_new_snapshot() -> int \| bool:` |
| Trino: latest snapshot id of lake.bronze.cdc_events$snapshots | `airflow/dags/silver_upsert.py:45`; `airflow/dags/lakehouse/sql.py:5-10` | `trino_rows(settings, sql.LATEST_BRONZE_SNAPSHOT)`; `from lake.bronze."cdc_events$snapshots"` ... `order by committed_at desc limit 1` |
| compare with Variable silver_upsert_last_bronze_snapshot | `airflow/dags/silver_upsert.py:47-48`; `airflow/dags/lakehouse/settings.py:11`; `airflow/dags/lakehouse/checks.py:12-16` | `remembered = Variable.get(LAST_BRONZE_SNAPSHOT, default=None)`; `LAST_BRONZE_SNAPSHOT = "silver_upsert_last_bronze_snapshot"`; `if latest is None or str(latest) == remembered: return None` |
| decision "new snapshot?", branch no: downstream tasks skipped, merge not started, no Asset event | `airflow/dags/silver_upsert.py:3-4`, `:50`; `OPERATIONS.md:568` | "A run without a new bronze snapshot skips the merge and publishes no Asset event, so dbt_build sleeps."; `return new if new is not None else False`; "skips the run when silver has merged every bronze snapshot" |
| run ends, dbt_build sleeps | `airflow/dags/silver_upsert.py:3-4` | "so dbt_build sleeps" |
| merge, DockerOperator, pool lake_writers | `airflow/dags/silver_upsert.py:52-58`; `airflow/dags/lakehouse/spark_task.py:25`; `airflow/dags/lakehouse/settings.py:23` | `DockerOperator(task_id="merge", ...)`; `**spark_job_kwargs(LAKE_WRITERS_POOL)`; `"pool": pool`; `LAKE_WRITERS_POOL = "lake_writers"` |
| container lakehouse-silver-merge | `airflow/dags/silver_upsert.py:54`, `:8-9` | `container_name="lakehouse-silver-merge"`; "a second start fail with 409 while one exists: one Airflow merge at a time" |
| spark-silver runs silver_upsert (AvailableNow, MERGE per table) | `airflow/dags/silver_upsert.py:55`; `streaming/spark_jobs/silver_upsert.py:1-3` | `command=["silver_upsert"]`; "one MERGE per table per micro-batch ... `Trigger.AvailableNow`" |
| decision "merge succeeded?", branch no: task fails after one retry | `airflow/dags/silver_upsert.py:36`, `:6-8` | `"retries": 1`; "auto_remove="force" ... so a timeout stops Spark" |
| no Asset event on failure | `airflow/dags/silver_upsert.py:56` | `outlets=[Asset(SILVER_ASSET_NAME)]` on the task `merge`. Airflow documentation, asset-aware scheduling: a task "marks an asset as updated only if the task completes successfully" |
| no Variable change on failure; the next run reads the newest bronze snapshot and Spark resumes from its checkpoint | `airflow/dags/silver_upsert.py:67`, `:60-64`, `:47-50`; `streaming/spark_jobs/silver_upsert.py:3-6`; `airflow/dags/lakehouse/checks.py:12-16` | `snapshot >> merge >> remember_snapshot(snapshot)`: `remember_snapshot` is the only writer of the Variable. Not running it after a failed `merge` is the default `trigger_rule` `all_success` (Airflow documentation, trigger rules). The next run compares the newest bronze snapshot with the Variable (`new_bronze_snapshot`); Spark continues from its checkpoint ("reads every bronze snapshot committed since the last run") |
| remember_snapshot: Variable.set the snapshot id read before the merge | `airflow/dags/silver_upsert.py:60-64` | "The id read before the merge, not bronze's current one: whatever bronze committed during the merge is the next run's work." |
| Variable also read by dq_checks | `airflow/dags/lakehouse/settings.py:9-11` | "Id of the bronze snapshot that silver_upsert merged last; dq_checks reads it to tell rest from work in flight." |

## Asset and DAG dbt_build

| Node or label | file:line | Quote |
|---|---|---|
| Asset lake.silver, outlet of merge | `airflow/dags/lakehouse/settings.py:8`; `airflow/dags/silver_upsert.py:56` | `SILVER_ASSET_NAME = "lake.silver"`; `outlets=[Asset(SILVER_ASSET_NAME)]` |
| event on a successful merge (Asset published only at the merge, not on a skipped run) | `airflow/dags/silver_upsert.py:3-4`; `OPERATIONS.md:568` | "publishes no Asset event" on a skipped run; "`merge` starts spark-silver ... and publishes the Asset `lake.silver`". "On success": Airflow documentation, asset-aware scheduling ("marks an asset as updated only if the task completes successfully") |
| DAG dbt_build, schedule: Asset lake.silver, max_active_runs 1, run timeout 20 min | `airflow/dags/dbt_build.py:15`, `:18`, `:19` | `schedule=[Asset(SILVER_ASSET_NAME)]`; `max_active_runs=1`; `dagrun_timeout=timedelta(minutes=20)` |
| no retries | `airflow/dags/dbt_build.py:1-3`, `:20` | "No retries: a failed test stays failed."; `default_args={"execution_timeout": timedelta(minutes=15)}` (no `retries`) |
| decision "dbt_build DAG paused?", branch yes: no event queued, none replayed on unpause, gold stays behind silver until the next merge with events or a manual trigger | `OPERATIONS.md:580-584`; `ARCHITECTURE.md:99-103` | "A paused `dbt_build` loses Asset events. Airflow 3.3 queues no Asset event for a DAG that is paused ... and does not replay it on unpause"; "trigger it once by hand (`airflow dags trigger dbt_build`)" |
| dbt_build task, BashOperator, pool gold_writers, 15 min | `airflow/dags/dbt_build.py:24-28`, `:20`; `airflow/dags/lakehouse/settings.py:26` | `BashOperator(task_id="dbt_build", pool=GOLD_WRITERS_POOL, bash_command=dbt_command("build") ...)`; `execution_timeout=15 min`; `GOLD_WRITERS_POOL = "gold_writers"` |
| dbt build of lake.gold through Trino, models and tests together | `airflow/dags/lakehouse/settings.py:105-110`; `dbt/profiles.yml:2-12`; `OPERATIONS.md:569` | `f"{DBT} {subcommand} --project-dir ..."` with `dbt_command("build")`; `type: trino`, `database: lake`, `schema: gold`; "`dbt build` of `lake.gold` from `/opt/dbt-venv`" |
| decision "build and tests pass?", branch no: task fails, no retry, a failed test stays failed | `airflow/dags/dbt_build.py:1-3`; `docs/failure-scenarios.md:422-428` | "No retries: a failed test stays failed."; `make chaos-break-dbt-test`: "`dbt_build` red in the Airflow UI" |
| gold marts rebuilt | `ARCHITECTURE.md:96-98` | "dbt on Trino builds `stg_*` views, `int_*` models and marts ... after every silver merge, triggered by the Asset `lake.silver`" |
| Writer pools, 1 slot each | `OPERATIONS.md:546`; `Makefile:127-130` | "pools lake_writers and gold_writers, 1 slot each"; `airflow pools set lake_writers 1`, `airflow pools set gold_writers 1` |
| lake_writers: silver_upsert merge and the silver and bronze tasks of iceberg_maintenance and iceberg_orphans | `OPERATIONS.md:571`; `DECISIONS.md:442`; `airflow/dags/iceberg_maintenance.py:6`, `:54`, `:68`, `:73`, `:82-85`; `airflow/dags/iceberg_orphans.py:51`, `:59-62` | `@task(pool=LAKE_WRITERS_POOL)` (optimize); the tasks `rewrite_position_deletes`, `expire_silver`, `compact_bronze`, `orphans_silver`, `orphans_bronze_metadata` take the same pool; "Silver tasks share the pool lake_writers with" the merge |
| gold_writers: dbt_build and the gold maintenance | `airflow/dags/lakehouse/settings.py:24-26`; `DECISIONS.md:442` | "Gold writers: dbt_build and the gold maintenance, so a CREATE OR REPLACE and an expire_snapshots of one table never commit at once (ADR-025)." |
| Start and end circles, diamonds | UML activity notation | no repository source; drawing convention |

## Gaps

- Task skip on "no new snapshot" is a short-circuit: Airflow marks `merge` and `remember_snapshot` skipped (Airflow behaviour). The diagram says "downstream tasks skipped" without naming the state.
- "Failed task emits no Asset event" and "remember_snapshot does not run after a failed merge" rest on the Airflow documentation (cited above), not on repo text. The retry (1 retry, 1 min delay) is drawn only in the DAG header, not as a loop.
- `dq_checks`, `iceberg_maintenance` and `iceberg_orphans` are not drawn, except as users of the pools and the Variable (notes).
- A manual `dbt_build` run with `dbt_vars` in its conf (`airflow/dags/dbt_build.py:3-4`) is not drawn: the diagram shows the run started by the Asset.
- Whether a merge that finds no new events still publishes the Asset event is not drawn as a branch: the Asset is published whenever the task `merge` succeeds, and the task runs only after the snapshot check passes (`ADR-025` notes one empty merge after a bronze compaction snapshot).
- A trigger of a paused DAG stays queued (`OPERATIONS.md:561`); this differs from the Asset event, which is lost (`OPERATIONS.md:580`). Only the Asset case is drawn.
- Timeouts (10 min, 15 min, 20 min, 30 min) are the configured limits, not measured durations.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0, `handbook/tools/versions.txt`) and a dark PNG from `dark.d2` into `handbook/.cache/media`; no `dark.svg`. The same command by hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
