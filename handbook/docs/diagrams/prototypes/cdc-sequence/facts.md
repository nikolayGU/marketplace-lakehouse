# cdc-sequence: facts

Purpose: one change of one `shop.orders` row, from the replayer's UPDATE to silver and the reconcile check. Level: data flow, end to end. Paths are relative to the repository root.

## Participants

| Diagram label | Evidence |
|---|---|
| replayer (make replay-*) | `Makefile:28,74,77` `replay-start` runs it locally, `replay-burst` plays on the host, `replay-live` starts the `oltp-replayer` container; `DECISIONS.md:214-224` ADR-016 "the container starts only through `make replay-live`"; `oltp/replayer/replay.py:1` "Walk the schedule in virtual time, writing real INSERT, UPDATE and DELETE into `shop`" |
| postgres-oltp, WAL, slot shop_slot | `connect/shop-connector.json:7` `"database.hostname": "postgres-oltp"`; `:14` `"slot.name": "shop_slot"`; `:12` `"plugin.name": "pgoutput"` |
| Debezium (Kafka Connect) | `connect/shop-connector.json:4` `io.debezium.connector.postgresql.PostgresConnector`; `ARCHITECTURE.md:75` "Debezium (Kafka Connect, PostgreSQL connector" |
| Kafka topic oltp.shop.orders | `connect/shop-connector.json:11` `"topic.prefix": "oltp"`; `connect/README.md:8` "Topics `oltp.shop.<table>` ... 3 partitions and 24 h retention" |
| spark-bronze, micro-batch 20 s | `streaming/spark_jobs/settings.py:25` `bronze_trigger_seconds: int = 20`; `streaming/spark_jobs/bronze_cdc_ingest.py:143` `.trigger(processingTime=...)` |
| Iceberg bronze | `streaming/spark_jobs/bronze_cdc_ingest.py:18` `TABLE = f"{CATALOG}.bronze.cdc_events"` |
| silver_upsert, Airflow, AvailableNow | `airflow/dags/silver_upsert.py:30` `schedule="*/5 * * * *"`; `:52-56` `DockerOperator(... command=["silver_upsert"]`; `streaming/spark_jobs/silver_upsert.py:325` `.trigger(availableNow=True)` |
| Iceberg silver.orders | `streaming/spark_jobs/silver_upsert.py:25` `SILVER = f"{CATALOG}.silver"`; `contracts/silver/orders.json` |
| make verify, make reconcile (on demand) | `scripts/verify.sh:69` `reconcile \|\| fail ...`, `:84` `echo "verify ok"`; `scripts/chaos/lib.sh:264` `reconcile() {`. Not a pipeline step. `dq_checks` is left out of the diagram: it runs every 15 min and compares source and silver only while nothing is in flight (`airflow/dags/dq_checks.py:4`, `airflow/dags/lakehouse/checks.py:19-31` `at_rest`) |

## Messages and notes

| Item on the diagram | Evidence |
|---|---|
| UPDATE shop.orders | `oltp/replayer/replay.py:74` `"shipped": "update shop.orders o set order_status = 'shipped', "` |
| Note: WAL record holds old and new row (REPLICA IDENTITY FULL), lsn = its start, decoded after the transaction commits | `DECISIONS.md:232-241` ADR-018 "`REPLICA IDENTITY FULL` on all seven `shop` tables"; `oltp/migrations/001_schema.sql:101` `alter table shop.orders replica identity full;` |
| Note: lsn = start of the record | `DECISIONS.md:324` "LSN is the start of the change's WAL record, not its commit position"; `DECISIONS.md:333-336` `source.sequence` carries the commit position. "Decoded after commit" is PostgreSQL logical decoding behaviour (general knowledge), not stated in the repo |
| pgoutput change (via slot) | `connect/shop-connector.json:12,14`; `ARCHITECTURE.md:75-76` "reads the WAL through a logical replication slot" |
| produce key=order_id, op=u, source.lsn | `ARCHITECTURE.md:76-77` "keyed by primary key, 3 partitions"; `streaming/spark_jobs/bronze_cdc_ingest.py:104` `env["source"]["lsn"].alias("lsn")`; `:103` `env["op"]` |
| Note: partition p, offset n | `streaming/spark_jobs/bronze_cdc_ingest.py:99-100` `F.col("partition").alias("kafka_partition")`, `F.col("offset").alias("kafka_offset")` |
| Note (amber): Hard stop of Connect, same event re-sent, same lsn, new offset | `DECISIONS.md:117-119` "Debezium re-sends events after a hard stop of Connect ... those land in bronze as new Kafka records"; `streaming/spark_jobs/silver_upsert.py:136-138` "Kafka offset only breaks ties between exact duplicates, which Debezium re-sends after a restart" |
| poll oltp.shop.* | `streaming/spark_jobs/bronze_cdc_ingest.py:129` `.option("subscribePattern", settings.bronze_topic_pattern)`; `ARCHITECTURE.md:78` "subscribes to `oltp.shop.*`" |
| append: offset, lsn, before, after | `streaming/spark_jobs/bronze_cdc_ingest.py:45-62` DDL (`kafka_offset`, `lsn`, `source_sequence`, `before`, `after`); `:140-141` `.writeStream.format("iceberg")`, `.outputMode("append")` |
| Note (amber): Checkpoint holds offsets; snapshot records queryId and epochId; a restart skips a committed epoch | `streaming/spark_jobs/bronze_cdc_ingest.py:144` `.option("checkpointLocation", ...)`; `streaming/spark_jobs/bronze_cdc_ingest.py:130` "afterwards offsets come from the checkpoint"; `DECISIONS.md:119-121` "the Iceberg sink skips an already committed epoch (it records `spark.sql.streaming.queryId` and `epochId` in the snapshot summary)"; `ARCHITECTURE.md:155` skip reproduced by `tests/unit/test_iceberg_sink.py`, not by a live run |
| Note (amber): Journal, a repeat of an event is allowed | `ARCHITECTURE.md:88-90` "Bronze itself is an at-least-once journal: duplicates there are allowed and measured"; `streaming/spark_jobs/bronze_cdc_ingest.py:3` "Bronze is an at-least-once journal" |
| every 5 min, if bronze has a new snapshot: read it | `airflow/dags/silver_upsert.py:42-50` `bronze_has_new_snapshot` short-circuit; `streaming/spark_jobs/silver_upsert.py:317-321` `spark.readStream.format("iceberg")...load(BRONZE)` |
| Note (amber): one row per key, lsn desc nulls last, ts_ms desc, kafka_offset desc | `streaming/spark_jobs/silver_upsert.py:140-144` `orderBy(F.col("_last_lsn").desc_nulls_last(), F.col("ts_ms").desc_nulls_last(), F.col("kafka_offset").desc())`; `:146-147` `row_number() ... where("_rank = 1")` |
| MERGE WHEN MATCHED AND (t._last_lsn IS NULL OR s._last_lsn > t._last_lsn) | `streaming/spark_jobs/silver_upsert.py:158` `newer = "(t._last_lsn is null or s._last_lsn > t._last_lsn)"`; `:163,165` the two `when matched and ... {newer}` branches; `DECISIONS.md:308-310` ADR-021 |
| Note (amber): same lsn (re-sent event) or lower (late event) leaves the row untouched | `streaming/spark_jobs/silver_upsert.py:154-155` "An equal LSN is a replay and changes nothing"; `ARCHITECTURE.md:87-88` "Late events never overwrite newer state"; `DECISIONS.md:314-316` "a replayed batch is a no-op, verified by a test that merges the same batch twice" |
| Note (amber): replayer duplicate UPDATE has a new WAL record and a higher lsn, so the guard does not drop it; the row is rewritten with the same values and a new `_last_lsn`, `_updated_at` | `oltp/replayer/replay.py:168-175` "A byte-identical repeat still writes a new tuple version, so Debezium emits a second event"; `streaming/spark_jobs/silver_upsert.py:149` `_updated_at` = `current_timestamp()`; `ARCHITECTURE.md:146-147` "a repeated snapshot read rewrites its row with the same values". `oltp/replayer/sql.py`, named in the fact check, does not exist; the SQL is in `replay.py` |
| Note: op=d updates only _is_deleted, _last_lsn, _updated_at | `streaming/spark_jobs/silver_upsert.py:163-164`; `DECISIONS.md:310-311` "A delete updates only `_is_deleted`, `_last_lsn`, `_updated_at`" |
| reconcile: fingerprint of the source | `scripts/reconcile_sql.py:73-75` Postgres query (`count(*)`, md5 of sorted keys, decimal sums); `:46` `fingerprint_sql_postgres` (row hash); `scripts/chaos/lib.sh:270` `pg=$(psql_value "$pg_sql")` |
| reconcile: same on rows with NOT _is_deleted | `scripts/reconcile_sql.py:86-87` `from silver.{table} where not _is_deleted`; `scripts/chaos/lib.sh:271` `lake=$(trino_value "$lake_sql")` |
| Note (green): equal for 7 tables, verify ok | `scripts/verify.sh:69` `reconcile || fail "silver differs from Postgres..."`; `:84` `echo "verify ok"`; `scripts/reconcile_sql.py:103-114` exactly one contract per table or error; `AGENTS.md` "Сверка источника и silver по 7 таблицам" |

## Subtitle: conditions of effectively-once

`ARCHITECTURE.md:143-146`: Kafka retention and the replication slot outlive any consumer outage, the source has one writer per key (ADR-021), a restored Spark checkpoint matches its table.

## Why the end state is effectively-once (only what the code proves)

- At-least-once delivery: `ARCHITECTURE.md:141-143` "at-least-once delivery plus idempotent sinks, not a transactional exactly-once".
- Silver sink is idempotent per key: dedup inside a batch (`silver_upsert.py:132-150`) and the LSN guard across batches (`:158-165`).
- `foreachBatch` can be re-run, the MERGE is not covered by Iceberg's epoch dedup, hence the guard: `DECISIONS.md:301-303`.
- Preconditions, as the doc states them: `ARCHITECTURE.md:143-146` Kafka retention and slot outlive an outage, one writer per key (ADR-021), a restored checkpoint matches its table.
- Limit shown honestly: with concurrent writers the guard can keep a re-inserted row deleted, `DECISIONS.md:324-328`. The sound order is `source.sequence`, stored in bronze (ADR-022, `DECISIONS.md:339-341`), not used by silver.

## Gaps

- The order "Iceberg commit, then checkpoint commit" inside a micro-batch is Spark internals. The repo only says "Iceberg commits are atomic per batch" (`ARCHITECTURE.md:80-81`) and that a committed epoch is skipped on restart (`DECISIONS.md:119-121`). The diagram therefore shows no arrow for the checkpoint commit, only a note.
- The Kafka ack to Debezium and Debezium's offset flush are not drawn: the repo shows only "offset.flush.interval.ms (60 s)" in a comment (`scripts/chaos/lib.sh:295`) and the slot-flush detail in ADR-022 (`DECISIONS.md:344-346`).
- `reconcile` is not part of the `silver_upsert` DAG: it runs only in `make verify` and `make reconcile`, so the diagram draws it in a separate "on demand" section and does not mention `dq_checks`.
- Quarantine, Asset event to dbt and the `orders_per_minute` job are left out on purpose.
- The late-event demo path: `replay.py:197-206` postpones a "delivered" update, but it "still commits later, so it reaches Kafka in order with a higher LSN" (`oltp/replayer/settings.py:31-34`). A truly out-of-order arrival is chaos 4 (`scripts/chaos/late.sh`, not read here). The diagram claims only the guard's behaviour for a lower LSN.

## Docs and code: places that do not match exactly

- `ARCHITECTURE.md:146-147` says a repeated streamed event is a no-op. That holds for a re-sent event, not for a replayer duplicate: `oltp/replayer/replay.py:168-169` "A byte-identical repeat still writes a new tuple version, so Debezium emits a second event", so it has a new, higher LSN and silver rewrites the row with the same values. Only a re-sent event (same LSN, Debezium restart) or a replayed batch is a no-op.
- `ARCHITECTURE.md:88` "Late events never overwrite newer state" holds for a single writer; ADR-021 states the exception (`DECISIONS.md:324-328`).

## Render

From this folder, plain `d2` v0.9.0. Sketch mode and the theme are set in the `d2-config` block of the file, so `--sketch` is not needed on the command line.

```bash
d2 cdc-sequence.d2 cdc-sequence.svg
d2 --scale 0.3198 cdc-sequence.d2 cdc-sequence.png
```

The PNG is 2002 x 2610 px. Measured with `/usr/bin/time -f "%e s, %M KB"`: SVG 0.06 s, 40620 KB (first version); PNG 0.77 s, 62440 KB.
