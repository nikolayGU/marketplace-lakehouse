# On-call: an alert fires

For the engineer who sees a firing alert for the first time. The page gives the alert, how urgent it is, the runbook, the first step, the logs and the actions that need approval. Every row below is a quote of `observability/prometheus/alerts.yml` or of a runbook; the labels are from [status labels](../architecture/index.md#status-labels).

## An alert fires: where to start

Alerts are delivered nowhere: there is no Alertmanager (ADR-023, `observability/prometheus/alerts.yml:2`). Read them in the Prometheus UI at `http://127.0.0.1:9090/alerts`, with `curl -s 127.0.0.1:9090/api/v1/alerts`, or on the Firing alerts panel ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)). The rules are Implemented and Verified by `make alerts-test` (`observability/prometheus/alerts.yml:5`). "No `for`" means the rule fires as soon as the expression is true.

In one minute:

1. Open the Prometheus UI and read the alert name and its labels (`dag_id`, `name`, `job`, `cause`).
2. Find the name in the table: it gives the severity, the meaning and the runbook; the first step is in the list under the table.
3. Run the first step, then follow the runbook. A first step reads, it does not change the stand.

| Alert | Severity, threshold, `for` | What it means | Runbook |
|---|---|---|---|
| `ConnectorNotRunning` | `page`: no running task of `shop-connector`, `for` 1m | No CDC: bronze stops growing | [connector-failed](../../../docs/runbooks/connector-failed.md) |
| `SlotWalRetainedHigh` | `page`: `shop_slot` over 64 MiB and inactive, or over 512 MiB, `for` 5m | Nobody reads the slot, or the reader cannot keep up; Postgres keeps the WAL and the VM disk fills | [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md) |
| `SlotWalHeldIdle` | `warn`: slot active, over 64 MiB for a whole hour, at most 512 MiB, at least 200 samples in the hour, no `for` | The reader is fine and the source did not write: nothing to fix | [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md) |
| `SparkNoBatch5m` | `page`, two rules: no batch for over 300 s, `for` 1m; metrics series absent, `for` 5m | The bronze query is stuck, or its driver is gone | [spark-stalled](../../../docs/runbooks/spark-stalled.md) |
| `SparkRestartLoop` | `page`: more than 2 starts of `spark-bronze` in 10 minutes, no `for` | The driver dies before its first batch | [spark-stalled](../../../docs/runbooks/spark-stalled.md) |
| `FreshnessAbove15m` | `warn`, two rules: silver lag over 900 s, no `for`; lag series absent, `for` 15m | Silver is behind bronze, or the lag is not reported | [freshness](../../../docs/runbooks/freshness.md) |
| `DqChecksStale` | `warn`, two rules: last run older than 1800 s, no `for`; stamp series absent, `for` 15m | `dq_checks` has not finished a run, so its gauges stop | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `CdcStalledSourceWrites` | `warn`: the gauge is 1 for 20 minutes, at least 70 samples, no `for` | The source wrote and the slot confirmed nothing for two `dq_checks` runs | [connector-failed](../../../docs/runbooks/connector-failed.md) |
| `SilverGoldNotCompared` | `warn`: 24 or more runs without a comparison (6 hours), no `for` | Silver and gold were not compared: a replay with no pause, or gold not rebuilt | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `GoldStaleAtRest` | `warn`: 2 or more runs (30 minutes) with gold older than silver, no `for` | `dbt_build` is paused or red | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `ScrapeTargetDown` | `warn`: `up == 0` except the job `spark-orders-per-minute`, `for` 2m | Prometheus cannot scrape a target, so that target's own alerts are silent; with `postgres-exporter` down `SlotWalRetainedHigh` and `SlotWalHeldIdle` are silent and CDC is not affected ([which alerts](../../../docs/runbooks/containers.md#scrapetargetdown)) | [containers](../../../docs/runbooks/containers.md) |
| `AirflowDagFailed` | `warn`: a failed run in the last 30 minutes, no `for` | A DAG named in the label `dag_id` has a red run | [airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md) |
| `ContainerRestarting` | `warn`: the start time of a compose container changed in 15 minutes, no `for` | A container restarted, often a planned restart | [containers](../../../docs/runbooks/containers.md) |

First step of each alert:

- `ConnectorNotRunning`: Read the connector status: `make connector-status`
- `SlotWalRetainedHigh`: Is the connector there: `make connector-status`
- `SlotWalHeldIdle`: Confirm the slot state in `make psql` (step 3)
- `SparkNoBatch5m`: `docker inspect -f '{{.State.Status}} {{.RestartCount}}' lakehouse-spark-bronze-1`
- `SparkRestartLoop`: `make logs S=spark-bronze`
- `FreshnessAbove15m`: Is `silver_upsert` unpaused (Airflow UI, `http://127.0.0.1:8090`) and the scheduler up: `make status`
- `DqChecksStale`: Is `dq_checks` unpaused (Airflow UI, `http://127.0.0.1:8090`) and the scheduler up: `make status`
- `CdcStalledSourceWrites`: `make status`, then `make connector-status` (step 7)
- `SilverGoldNotCompared`: Is a replay running without a pause: `make replay-status`
- `GoldStaleAtRest`: `airflow dags list-runs dbt_build` in the scheduler container
- `ScrapeTargetDown`: Find the target with the `api/v1/targets` command of step 1, then `make status`
- `AirflowDagFailed`: Read `dag_id` in `curl -s 127.0.0.1:9090/api/v1/alerts`, then open the red task log
- `ContainerRestarting`: `docker inspect -f '{{.RestartCount}} {{.State.OOMKilled}}' <name>`

No alert watches the disk. Its runbook is [disk-full](../../../docs/runbooks/disk-full.md): the first four steps only read. Not proven live: no full disk was run on this stack.

The runbooks of `FreshnessAbove15m` and `DqChecksStale` start with `docker compose ps airflow-scheduler`. From the repository root it works, because `.env` is created from `.env.example` and that file sets `COMPOSE_PROJECT_NAME=lakehouse` (`.env.example:3`), and the project name is enough for `ps`. From another directory it fails with "no configuration file provided". `make status` shows the containers of all profiles (`Makefile:48-49`).

The on-call engineer may unpause `dq_checks` without the approval of the owner of the data platform, if the pause is not needed by work in progress (a chaos scenario, a DAG edit): ask whoever paused it first. `dq_checks` writes no table: it reads bronze, silver, gold and Postgres, keeps its counters in Airflow Variables and sends metrics (`airflow/dags/dq_checks.py:16` (`statsd`), `airflow/dags/dq_checks.py:66` (`Variable.set`)). Pausing any DAG still needs the owner's approval ([change process](../guides/change-process.md#what-writes-data-and-who-approves)).

## No alerts, but the data stands still

- Alerts are not delivered (no Alertmanager, ADR-015 and ADR-023 in `DECISIONS.md`): read `curl -s 127.0.0.1:9090/api/v1/alerts`.
- `DqChecksStale` with `cause="gone"` together with `FreshnessAbove15m` means that `dq_checks` is not reporting: only that DAG sends both metrics (`airflow/dags/dq_checks.py:159` (`silver_lag_seconds`), `airflow/dags/dq_checks.py:440` (`last_run_timestamp_seconds`)), and `silver_upsert` can be running. Tell them apart by the last runs of both (`airflow dags list-runs dq_checks` and `airflow dags list-runs silver_upsert` in the scheduler container, or the Airflow UI). If `dq_checks` is missing from the DAG list of the dag-processor, after a host or Docker Desktop restart this can be empty DAG folders under running containers: see [After a host or Docker Desktop restart](../../../docs/runbooks/containers.md#after-a-host-or-docker-desktop-restart).
- With no replay running there is no new data, and that is normal: `make replay-status`.
- A `postgres-exporter` that is up but not connected to the database (`pg_up 0`) does not fire `ScrapeTargetDown` and hides the slot metrics: no rule watches it, but the container healthcheck looks for `pg_up 1`, so `make status` shows it as unhealthy (`docker/compose.yaml:701` (`pg_up`), [ScrapeTargetDown](../../../docs/runbooks/containers.md#scrapetargetdown)).

## Severity

The file has 16 rules: 5 carry `severity: page` and 11 carry `severity: warn` (`observability/prometheus/alerts.yml:14`, `observability/prometheus/alerts.yml:44`). The five `page` rules are `ConnectorNotRunning`, `SlotWalRetainedHigh`, both `SparkNoBatch5m` rules and `SparkRestartLoop`. They all watch the path into bronze: the connector, the slot and the bronze driver. Every rule on silver, gold, DAGs, containers and scraping is `warn`. That is a reading of the file: no document states a criterion for the split.

Severity routes nothing, because there is no Alertmanager. Not proven: who reacts to `page` or `warn` and how fast. No such rule is written in the repository, so the company substitutes its own on-call policy.

## Where the logs are

| What | How | Source |
|---|---|---|
| Any container | `make logs S=<service>`, that is `compose logs -f --tail=200` | `Makefile:51` (`logs`) |
| Airflow task | The UI at `http://127.0.0.1:8090`; without `AIRFLOW_API_SECRET_KEY` the UI shows no task log | `OPERATIONS.md:73` (`8090`), `OPERATIONS.md:537` (`AIRFLOW_API_SECRET_KEY`) |
| Spark | UI on 4040 (bronze), 4041 (bronze metrics), 4042 (silver, only while `make silver` runs), 4043 (`orders_per_minute`, profile `stateful`) | `OPERATIONS.md:67` (`4040`), `OPERATIONS.md:71` (`4043`) |
| Kafka Connect | `make connector-status`, then `make logs S=kafka-connect`; the API is on 8083 | `Makefile:118` (`connector-status`), `OPERATIONS.md:63` (`8083`) |
| Rotation | `json-file`, 20 MB, 3 files (`docker/compose.yaml:12-16`), on every service: through `x-common` (`docker/compose.yaml:20`) or directly on the five one-shot jobs. No test checks it | `docker/compose.yaml:15` (`max-size`), `docker/compose.yaml:16` (`max-file`) |
| CI smoke | On failure the artifact `smoke-logs` holds the container state and the last 200 log lines of every service | `OPERATIONS.md:867` (`smoke-logs`) |

## Reload data (backfill)

There is no backfill by date in Airflow: all five DAGs have `catchup=False` (`airflow/dags/silver_upsert.py:32`, `airflow/dags/dbt_build.py:17`, `airflow/dags/dq_checks.py:73`, `airflow/dags/iceberg_maintenance.py:38`, `airflow/dags/iceberg_orphans.py:32`). Four paths exist. The owner of the data platform approves each of them ([change process](../guides/change-process.md#what-writes-data-and-who-approves)).

- `make cdc-snapshot`, or `make cdc-snapshot TABLES="shop.orders"`: Asks the running connector for an incremental snapshot: the source is re-read into the topics as `op=r`, the slot and offsets stay put (`connect/snapshot.sh:4`). A key that silver already holds with a streamed LSN is not changed by a snapshot: it catches up with its next streamed change (`OPERATIONS.md:246`, ADR-019). Writes: the source database (a signal row in `cdc.debezium_signal` and watermark rows per chunk, ADR-019), then the Kafka topics, bronze and, at the next `silver_upsert` run, silver.
- `dbt build ... --select mart_daily_sales --full-refresh`, from silver: Rebuilds the whole mart; `make dbt-build` does not pass the flag. The command is in step 9 of [Add a dbt model, metric or gold column](../guides/add-dbt-model.md). Not proven: no commit adds a column to that mart. Writes: `lake.gold`.
- `airflow dags trigger dbt_build` in the scheduler container (`OPERATIONS.md:449` (`trigger`)): Rebuilds every other mart. `dbt_build` starts by itself on the silver Asset (`airflow/dags/dbt_build.py:15` (`Asset`)), so a manual run is needed when no silver merge with an event will follow: the event was lost while the DAG was paused (`OPERATIONS.md:598` (`paused`)), or silver does not change because there is no new bronze and `silver_upsert` skips the run without an Asset (`OPERATIONS.md:568` (`skips the run`)). Each run replaces every table model except the incremental `mart_daily_sales` (`dbt/dbt_project.yml:20` (`replace`), `dbt/dbt_project.yml:26` (`table`), `dbt/models/marts/mart_daily_sales.sql:5` (`incremental`)); staging and intermediate are views (`dbt/dbt_project.yml:22` (`view`)). No flag is needed for those tables; the DAG has no run by date and one run takes the silver of the moment. It needs `dbt_build` unpaused, and the owner of the data platform approves it like the paths above. A column filled in the source by an `UPDATE` (step 11 of [Add or change a column](../guides/add-column.md)) reaches the table marts with the next `dbt_build`, which follows the next silver merge; old days of `mart_daily_sales` need the item above. Writes: `lake.gold`.
- Quarantine: Quarantined events are not retried. A key silver never received arrives with its next change or with a snapshot of its table. A quarantined delete needs a hand fix that the owner of the data platform approves (`OPERATIONS.md:248`). Writes: nothing by itself.

## Do not do without approval

Each action below needs an explicit yes from the owner of the data platform, every time, as [change process](../guides/change-process.md#what-writes-data-and-who-approves) and [OPERATIONS](../../../OPERATIONS.md#maintenance) say.

- `make nuke` (`OPERATIONS.md:141`), deleting volumes, a checkpoint or a bucket, `expire_snapshots`, `remove_orphan_files` ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance), [disk-full](../../../docs/runbooks/disk-full.md), step 4).
- Dropping the replication slot or the `connect-offsets` topic: this forces a new initial snapshot, and the events between the old and the new slot are gone ([connector-failed](../../../docs/runbooks/connector-failed.md), step 6, and [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md), step 5).
- Removing the protection of a table, or dropping a table on Lakekeeper: it removes the files (`OPERATIONS.md:413` (`blast-radius`)).
- `make silver` and the full `make verify`: both write silver. `make verify-fast` only reads.
- `make replay-burst`, `make replay-start`, `make replay-live`, `make replay-reset`.
- Settings of the source database or the connector.
- Changing Kafka retention ([disk-full](../../../docs/runbooks/disk-full.md), step 4).
- Pausing a DAG ([change process](../guides/change-process.md#what-writes-data-and-who-approves)), and unpausing the maintenance DAGs, `iceberg_orphans` included ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)).

## Sources

- [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)
- [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks)
- [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)
- [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)
- [Alerts reference](../reference/alerts.md)
- [Operations](index.md)
- [Change process](../guides/change-process.md)
- [Failure scenarios](../../../docs/failure-scenarios.md)
