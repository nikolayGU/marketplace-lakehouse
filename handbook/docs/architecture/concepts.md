# Cross-cutting concepts

Chapter 8 of arc42: delivery guarantees, soft deletes, contracts and quarantine, business time against processing time, idempotency. Audience: data engineers.

Each section explains one idea and points to the place where the facts live. Terms such as LSN, bronze or quarantine are in the [glossary](../start/glossary.md).

## Delivery guarantees

The pipeline is at-least-once delivery plus idempotent sinks. "Effectively-once" in this handbook means only one thing: the final state of silver equals the source. It is not a transactional exactly-once guarantee from end to end ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

- Debezium and Kafka may deliver an event twice, and Spark may re-run a micro-batch after a crash. Bronze is a journal where such repeats are allowed and counted ([ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)).
- Silver is where the no-duplicates guarantee lives: one row per key, newest change wins.
- The guarantee has preconditions: Kafka retention and the replication slot must outlive any consumer outage, the source has one writer per key, and a restored checkpoint must match its table. The full conditions are in [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once).
- Silver commits table by table, so a reader can see `order_items` merged before `orders`. Gold marts agree with each other per dbt run, not per query ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)).

Label: bronze without a repeated or missing offset after a Spark kill is **Measured**, 2026-10-07 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 1 write-up](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch)). Silver equal to Postgres on rows, keys and decimal sums is **Measured**, 2026-10-29 ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). Loss of the silver checkpoint on the live tables is **Not proven**: only a unit test covers it ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).

## Soft deletes

A delete in the source does not remove the row in silver. Silver sets `_is_deleted = true`, keeps the last values and updates only `_is_deleted`, `_last_lsn` and `_updated_at` ([ADR-009](../../../DECISIONS.md), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)). The column is not called `_deleted` because Iceberg reserves that name.

The consumer filters. Staging models keep deleted rows with an `is_deleted` flag and each downstream model decides ([dbt/README.md](../../../dbt/README.md)). A live row in silver is `where not _is_deleted` ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).

Label: **Verified**, by the dbt test `dbt/tests/assert_gold_has_no_deleted_entities.sql` and the unit test `tests/unit/test_dbt_soft_delete.py`.

## Contracts and quarantine

Bronze keeps the payload as JSON text, so a schema change in the source never stops ingestion ([ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text)). Types are applied in silver from one JSON Schema per table, which states the type on the wire and the type in silver ([contracts/README.md](../../../contracts/README.md), [ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)).

An event that cannot become a row goes to `silver.quarantine` with a reason, one row per Kafka record, and is not retried. The reasons and the recovery after a contract fix are in [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert). A field the contract does not know is ignored, not an error. The generated contract pages are in [Data contracts](../reference/contracts.md).

A detail that looks like a contradiction: money is `decimal` in silver, yet the connector sends it as `double` on the wire. The order is parse the wire type, then cast to the silver type ([ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)).

Label: quarantine **Measured**, one poison record gave one quarantine row and the rest of the batch merged, 2026-10-23 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 7 write-up](../../../docs/failure-scenarios.md#7-corrupted-event-in-topic)). A live schema change (a new source column) is **Not proven** live ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)); Spark unit tests cover it ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).

## Business time and processing time

Two clocks exist in the data and they must not be mixed.

- **Business time** is `order_purchase_timestamp`. Every date in the marts is a purchase date. The replay shifts all dates by one constant, so that the last purchase of the full history falls on the day of the initial load; the data ends earlier because the replay has not played all of it ([dbt metric definitions](../../../dbt/models/docs.md), `purchase_date`; [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)).
- **Processing time** is `_updated_at` in silver (`updated_at` in staging): when silver merged the row, not when anything happened in the shop ([dbt/README.md](../../../dbt/README.md)).

Naive source timestamps keep their local meaning: silver stores them as `timestamp_ntz` and invents no time zone ([ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)). `mart_daily_sales` is incremental by purchase date and uses the processing-time watermark only to find which dates to recompute ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)). The definitions of GMV, AOV and the other metrics are in [Business metrics](../data/metrics.md).

## Idempotency

Repeating a step must not change the result. Where it holds in the platform:

| Step | Why a repeat is safe | Where |
|---|---|---|
| Bronze micro-batch | a committed epoch is skipped on restart; repeats that arrive as new Kafka records are kept and counted | [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge) |
| Silver merge | keyed by primary key, guarded by `_last_lsn`; an equal or lower LSN changes nothing | [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table) |
| Quarantine | one row per `(topic, partition, offset)`, so a replayed batch adds nothing | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert) |
| dbt build | tables are replaced per run; `mart_daily_sales` replaces whole purchase dates | [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart) |

Labels: the silver merge is **Verified** by `tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing` and **Measured** by scenario 10b, where a retried merge left silver level with Postgres, 2026-11-06 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 10b write-up](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables)). Quarantine is **Measured**, 2026-10-23: one poison record stayed one quarantine row after a second merge ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), scenario 7). The dbt build is **Verified** for the incremental mart by the dbt test `dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql`.

Two cases look like exceptions and are not:

- The replayer can repeat an identical UPDATE on purpose. Postgres still writes a new tuple version, so Debezium emits a second event, a new WAL record with its own LSN ([`oltp/replayer/replay.py`](../../../oltp/replayer/replay.py), comment at the duplicate branch). That LSN is newer than the stored one, so the guard of the merge lets it through and silver rewrites the row with the same values and a new `_updated_at` ([`merge_sql`](../../../streaming/spark_jobs/silver_upsert.py)). The result is equal, the row is touched. A repeat of the same event (same LSN, for example re-sent by Debezium after a hard stop) is the no-op case ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).
- A row read by an incremental snapshot has no LSN. The guard (`s._last_lsn > t._last_lsn`) is false for it, so a snapshot changes no row that already holds an LSN, newer or older, and it fills only keys silver does not hold or holds without an LSN. A repeated snapshot read of such a row rewrites it with the same values ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once), [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)).

## Sources

- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [contracts/README.md](../../../contracts/README.md)
- [DECISIONS, ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)
- [dbt metric definitions](../../../dbt/models/docs.md)
- [dbt/README.md](../../../dbt/README.md)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS, ADR-009](../../../DECISIONS.md)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [failure scenarios](../../../docs/failure-scenarios.md)
