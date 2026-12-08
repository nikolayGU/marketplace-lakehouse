# Solution strategy

Chapter 4 of arc42: seven key decisions in one short page, each with a link to its ADR. Audience: interviewers and engineers who want the reasoning before the details.

Each line is the decision and the reason in one sentence. The context, the alternatives and the consequences are in the ADR, and the measurements behind the decisions are in [evidence, Decision measurements](../../../docs/evidence.md#decision-measurements).

1. **Replay real data as real transactions.** Synthetic generators give meaningless dashboards, so the Olist history is loaded into PostgreSQL (80% in bulk) and the last 20% is replayed as INSERT, UPDATE and DELETE statements. [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)
2. **Change data capture from the WAL.** Polling by `updated_at` misses deletes, and Kafka keeps a durable, replayable buffer ([README, Stack](../../../README.md#stack)). Log-based CDC has no ADR of its own; the reasoning is in [interview notes, question 4](../../../docs/interview-notes.md#kafka-and-cdc). `REPLICA IDENTITY FULL` makes one UPDATE envelope show what changed. [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables), [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker)
3. **Raw append-only bronze, typed silver.** Bronze keeps the payload as JSON text so an upstream schema change never stops ingestion. Types are applied in silver from contracts. [ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text), [ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)
4. **Streaming into bronze, batch MERGE into silver.** MERGE driven directly from a streaming query is unreliable on Iceberg, so a separate short job (`AvailableNow`, every 5 minutes) merges. The no-duplicates guarantee lives in silver, not in bronze. Label: **Implemented**, a 5 minute schedule in [`airflow/dags/silver_upsert.py`](../../../airflow/dags/silver_upsert.py) and `Trigger.AvailableNow` in [`streaming/spark_jobs/silver_upsert.py`](../../../streaming/spark_jobs/silver_upsert.py); silver equal to Postgres is **Measured**, 2026-10-29 ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
5. **At-least-once delivery plus idempotent sinks.** The end state is checked, not the path: repeats are expected and absorbed by a key and an LSN guard. Label: **Verified** for the replay of a batch by [`tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing`](../../../tests/unit/test_silver_upsert.py); **Measured**, 2026-10-07, for duplicates after a `docker kill` of the Connect container: 253 events arrived twice and all were absorbed ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)). [ADR-007, On duplicates](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
6. **Gold is derived and rebuildable.** dbt on Trino builds tables per run after every silver merge; recovery of gold is a rebuild from silver. [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)
7. **Compose profiles as the memory strategy.** On a 16 GB laptop the services run in groups started on purpose (the rule of ADR-016: never all at once), and what is left out is stated, not hidden. [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)

The same story told as an interview answer: [interview notes, System design](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state). The full list of ADRs: [Decisions](decisions.md).

## Sources

- [DECISIONS](../../../DECISIONS.md)
- [README, Stack](../../../README.md#stack)
- [evidence, Decision measurements](../../../docs/evidence.md#decision-measurements)
- [interview notes, System design](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
