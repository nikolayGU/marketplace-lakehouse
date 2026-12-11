# D10 CDC sequence: facts

Purpose: one change of one `shop.orders` row, from the replayer's UPDATE to silver and the reconcile check. Level: data flow, end to end. Paths are relative to the repository root.

## Participants

| Diagram label | Evidence |
|---|---|
| replayer (make replay-*) | `Makefile:28,74,77` (`replay-start` runs it locally, `replay-burst` plays on the host, `replay-live` starts the `oltp-replayer` container); `DECISIONS.md:218` ADR-016 "the replayer container only on request"; `oltp/replayer/replay.py:1` "Walk the schedule in virtual time, writing real INSERT, UPDATE and DELETE into `shop`" |
| postgres-oltp, WAL, slot shop_slot | `connect/shop-connector.json:6` `"database.hostname": "postgres-oltp"`; `:14` `"slot.name": "shop_slot"`; `:12` `"plugin.name": "pgoutput"` |
| Debezium (Kafka Connect) | `connect/shop-connector.json:4` `io.debezium.connector.postgresql.PostgresConnector`; `ARCHITECTURE.md:76` "Debezium (Kafka Connect, PostgreSQL connector" |
| Kafka topic oltp.shop.orders | `connect/shop-connector.json:11` `"topic.prefix": "oltp"`; `connect/README.md:8` "Topics `oltp.shop.<table>` ... 3 partitions and 24 h retention" |
| spark-bronze, micro-batch 20 s | `streaming/spark_jobs/settings.py:25` `bronze_trigger_seconds: int = 20`; `streaming/spark_jobs/bronze_cdc_ingest.py:143` `.trigger(processingTime=...)` |
| Iceberg bronze | `streaming/spark_jobs/bronze_cdc_ingest.py:18` `TABLE = f"{CATALOG}.bronze.cdc_events"` |
| silver_upsert, Airflow, AvailableNow | `airflow/dags/silver_upsert.py:30` `schedule="*/5 * * * *"`; `:52-56` `DockerOperator(... command=["silver_upsert"]`; `streaming/spark_jobs/silver_upsert.py:325` `.trigger(availableNow=True)` |
| Iceberg silver.orders | `streaming/spark_jobs/silver_upsert.py:25` `SILVER = f"{CATALOG}.silver"`; `contracts/silver/orders.json` |
| make verify, make reconcile (on demand) | `scripts/verify.sh:69` `reconcile \|\| fail ...`, `:84` `echo "verify ok"`; `scripts/chaos/lib.sh:264` `reconcile() {`. Not a pipeline step. `dq_checks` is left out: it runs every 15 min (`airflow/dags/dq_checks.py:71`) and compares source and silver only while nothing is in flight (`airflow/dags/dq_checks.py:3-4`) |

## Messages and notes

| Item on the diagram | Evidence |
|---|---|
| UPDATE shop.orders | `oltp/replayer/replay.py:74` `"shipped": "update shop.orders o set order_status = 'shipped', "` |
| Yellow note: WAL record holds old and new row (REPLICA IDENTITY FULL), lsn = its start | `DECISIONS.md:236,239` ADR-018 "`REPLICA IDENTITY FULL` on all seven `shop` tables"; `oltp/migrations/001_schema.sql:101` `alter table shop.orders replica identity full;`; `DECISIONS.md:328` "LSN is the start of the change's WAL record, not its commit position". "Decoded after the transaction commits" is PostgreSQL logical decoding behaviour (general knowledge), not stated in the repo |
| pgoutput change (via slot) | `connect/shop-connector.json:12,14`; `ARCHITECTURE.md:76-77` "reads the WAL through a logical replication slot" |
| produce key=order_id, op=u, source.lsn | `ARCHITECTURE.md:77-78` "keyed by primary key, 3 partitions"; `streaming/spark_jobs/bronze_cdc_ingest.py:103-104` `env["op"]`, `env["source"]["lsn"]` |
| Yellow note: partition p, offset n | `streaming/spark_jobs/bronze_cdc_ingest.py:99-100` `kafka_partition`, `kafka_offset` |
| Pink note: Hard stop of Connect, same event re-sent, same lsn, new offset | `DECISIONS.md:121-123` "Debezium re-sends events after a hard stop of Connect ... those land in bronze as new Kafka records"; `streaming/spark_jobs/silver_upsert.py:136-138` "Kafka offset only breaks ties between exact duplicates, which Debezium re-sends after a restart". This is where a duplicate arises, nothing is absorbed here |
| poll oltp.shop.* | `streaming/spark_jobs/bronze_cdc_ingest.py:129` `.option("subscribePattern", ...)`; `ARCHITECTURE.md:79` "subscribes to `oltp.shop.*`" |
| append: offset, lsn, before, after | `streaming/spark_jobs/bronze_cdc_ingest.py:45-62` DDL (`kafka_offset`, `lsn`, `before`, `after`); `:140,142` `.writeStream.format("iceberg")`, `.outputMode("append")` |
| Orange note: Checkpoint holds offsets; snapshot records queryId and epochId; a restart skips a committed epoch | `streaming/spark_jobs/bronze_cdc_ingest.py:130,144` (offsets come from the checkpoint, `checkpointLocation`); `DECISIONS.md:123-125` "the Iceberg sink skips an already committed epoch (it records `spark.sql.streaming.queryId` and `epochId` in the snapshot summary)"; `ARCHITECTURE.md:155-156`: the skip is reproduced by `tests/unit/test_iceberg_sink.py`, not by a live run |
| Pink note: Journal, a repeat of an event is allowed | `ARCHITECTURE.md:89-91` "Bronze itself is an at-least-once journal: duplicates there are allowed and measured"; `streaming/spark_jobs/bronze_cdc_ingest.py:3` "Bronze is an at-least-once journal". A repeat is kept, not removed |
| Yellow note: a DAG task asks Trino for the latest bronze snapshot, none new means the run is skipped | `airflow/dags/silver_upsert.py:43-50` `bronze_has_new_snapshot` (`@task.short_circuit`, `trino_rows(settings, sql.LATEST_BRONZE_SNAPSHOT)`, compares with the remembered id); `airflow/dags/lakehouse/sql.py:5-10` `select snapshot_id, committed_at from lake.bronze."cdc_events$snapshots" ... limit 1`; `airflow/dags/lakehouse/checks.py:12-16` `new_bronze_snapshot`; `airflow/dags/silver_upsert.py:4` "without a new bronze snapshot skips the merge" |
| read all snapshots after the checkpoint | The Spark job does not use the snapshot id from the DAG: `streaming/spark_jobs/silver_upsert.py:304` docstring "Process everything bronze has committed since the checkpoint", `:317-320` `spark.readStream.format("iceberg")...load(BRONZE)`, `:325-326` `availableNow`, `checkpointLocation`; `DECISIONS.md:310` ADR-021 "one job reads all of bronze". The DAG check is only a gate for starting the job |
| Orange note: one row per key, lsn desc nulls last, ts_ms desc, kafka_offset desc | `streaming/spark_jobs/silver_upsert.py:140-144` `orderBy(F.col("_last_lsn").desc_nulls_last(), F.col("ts_ms").desc_nulls_last(), F.col("kafka_offset").desc())`; `:146-147` `row_number() ... where("_rank = 1")`. Duplicates inside one batch collapse here |
| MERGE WHEN MATCHED AND (t._last_lsn IS NULL OR s._last_lsn > t._last_lsn) | `streaming/spark_jobs/silver_upsert.py:158` `newer = "(t._last_lsn is null or s._last_lsn > t._last_lsn)"`; `:163,165` the two `when matched and ...` branches; `DECISIONS.md:312-314` ADR-021 |
| Pink note: replayer duplicate UPDATE, new WAL record, higher lsn, not dropped, row rewritten with the same values | `oltp/replayer/replay.py:169-170` "A byte-identical repeat still writes a new tuple version, so Debezium emits a second event"; `streaming/spark_jobs/silver_upsert.py:149` `_updated_at` = `current_timestamp()`; `ARCHITECTURE.md:147-148` "a repeated snapshot read rewrites its row with the same values". The SQL of the replayer is in `replay.py` |
| Orange note: same lsn (re-sent event) or lower (late event) leaves the row untouched; op=d updates only _is_deleted, _last_lsn, _updated_at | `streaming/spark_jobs/silver_upsert.py:154-155` "An equal LSN is a replay and changes nothing"; `:163-164`; `ARCHITECTURE.md:89` "Late events never overwrite newer state"; `DECISIONS.md:314-315` "A delete updates only `_is_deleted`, `_last_lsn`, `_updated_at`"; `DECISIONS.md:318-319` "a replayed batch is a no-op, verified by a test that merges the same batch twice" |
| reconcile: fingerprint of the source | `scripts/reconcile_sql.py:41-46` `value_queries`, `by_value.fingerprint_sql_postgres`; `scripts/chaos/lib.sh:270` `pg=$(psql_value "$pg_sql")` |
| reconcile: same on rows with NOT _is_deleted | `scripts/reconcile_sql.py:87` `where not _is_deleted`; `scripts/chaos/lib.sh:271` `lake=$(trino_value "$lake_sql")` |
| Green note: equal for 7 tables, verify ok | `scripts/verify.sh:69` `reconcile || fail "silver differs from Postgres..."`; `:84` `echo "verify ok"`; `scripts/reconcile_sql.py:58` "Every contract in the directory, only if they are exactly one per table reconcile.py knows" |

## Legend colors

Yellow: state or position. Orange: a duplicate or a late event is absorbed (dedup in a batch, checkpoint skip, LSN guard). Pink: a duplicate arises or passes on and nothing drops it. Green: a check passes.

## Subtitle: conditions of effectively-once

`ARCHITECTURE.md:142-147`: at-least-once delivery plus idempotent sinks; "Silver equals the source as long as" Kafka retention and the replication slot outlive any consumer outage, the source has one writer per key (ADR-021), a restored Spark checkpoint matches its table. The subtitle says the source has one writer per key, as the document does.

## Why the end state is effectively-once

- At-least-once delivery: `ARCHITECTURE.md:142-143` "at-least-once delivery plus idempotent sinks, not a transactional exactly-once".
- Silver sink is idempotent per key: dedup inside a batch (`silver_upsert.py:132-150`) and the LSN guard across batches (`:158-165`).
- `foreachBatch` can be re-run and Iceberg's epoch dedup does not cover the MERGE, hence the guard: `DECISIONS.md:305-307`.
- Limit: with concurrent writers the guard can keep a re-inserted row deleted, `DECISIONS.md:328-332`. The sound order is `source.sequence`, stored in bronze (ADR-022, `DECISIONS.md:334-343`), not used by silver.

## Gaps

- The order "Iceberg commit, then checkpoint commit" inside a micro-batch is Spark internals. The repo only says "Iceberg commits are atomic per batch" (`ARCHITECTURE.md:81-82`) and that a committed epoch is skipped on restart (`DECISIONS.md:123-125`). The diagram shows a note, not an arrow, for the checkpoint.
- The Kafka ack to Debezium and Debezium's offset flush are not drawn: the repo mentions only "offset.flush.interval.ms (60 s)" in a comment (`scripts/chaos/lib.sh:295`).
- `reconcile` is not part of the `silver_upsert` DAG: it runs in `make verify` and `make reconcile`, so it sits in a separate "on demand" section.
- Quarantine, the Asset event to dbt and the `orders_per_minute` job are left out.
- The late-event path: `oltp/replayer/replay.py:195-204` postpones a "delivered" update, which "still commits later, so it reaches Kafka in order with a higher LSN" (`oltp/replayer/settings.py:31-33`). Out-of-order arrival is a chaos scenario (`scripts/chaos/late.sh`, named in `settings.py:33`). The diagram claims only the guard's behaviour for a lower LSN.

## Docs and code: places that do not match exactly

- `ARCHITECTURE.md:147-148` says a repeated streamed event is a no-op. That holds for a re-sent event (same LSN), not for a replayer duplicate, which has a new, higher LSN and rewrites the row with the same values (`replay.py:169-170`).
- `ARCHITECTURE.md:89` "Late events never overwrite newer state" holds for a single writer; ADR-021 states the exception (`DECISIONS.md:328-332`).

## Render

From this folder, plain `d2` v0.9.0. Sketch mode is set by the style file.

```bash
d2 sketch.d2 sketch.svg
d2 dark.d2 dark.svg
```

`dark.d2` imports `../_style/dark` (shared dark palette) and turns on `sketch: true`; its four note classes are defined in that file because the shared dark style has no note classes for sequence notes.
