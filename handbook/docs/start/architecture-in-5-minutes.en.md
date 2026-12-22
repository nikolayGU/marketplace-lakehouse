# Architecture in 5 minutes { #архитектура-за-5-минут }

One picture and a few paragraphs: what parts the platform consists of and in what order the data passes through them. Audience: a newcomer, a student, a business analyst before the arc42 chapters.

## Diagrams { #схемы }

First the whole path in one picture: an order goes from PostgreSQL to a dashboard, and silver is checked against the source.

[![D22, the path of an order from PostgreSQL to a dashboard and the check of silver against the source](../diagrams/d22-overview/enterprise.svg)](../diagrams/d22-overview/enterprise.svg)

The next two diagrams are detailed and are easier to read full size, one click away. The first shows what is around the platform: who works with it and where the data comes from.

[![D01, system context](../diagrams/d01-context/enterprise.svg)](../diagrams/d01-context/enterprise.svg)

The second shows what is inside: the platform containers and the links between them.

[![D02, platform containers](../diagrams/d02-containers/enterprise.svg)](../diagrams/d02-containers/enterprise.svg)

Sources of the nodes and links: [handbook diagrams](../diagrams/index.md). The diagram of the repository itself with arrows and labels: [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram).

## The data path by layer { #путь-данных-по-слоям }

Read the paragraphs left to right: source, change stream, three lake layers, consumers. Details of each step are in [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), and the table of layers is in [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).

**Source.** The replayer loads the Olist dataset into PostgreSQL, schema `shop`, and shifts all dates by one constant: the last purchase of the full history falls on the day of the initial load. Only part of the history is loaded at once (`oltp/replayer/settings.py:30` (`replay_initial_share`), 0.8 by default), and it replays the rest on a virtual clock as real `INSERT`, `UPDATE` and `DELETE` statements: an order is created, approved, shipped, delivered, canceled. The replay has not played the whole history, so the data ends earlier: on this stack the last purchase is 2026-07-18 (`select max(order_purchase_timestamp) from gold.fct_orders` through `lake_ro`, 2026-12-11; while no replay is running the number stays). This gives a realistic stream of changes without a shop of our own. Who and what is around the platform: [chapter 3, context](../architecture/context.md).

**Change stream.** Debezium reads the WAL through a logical replication slot and puts every change into Kafka, one topic per table, keyed by the primary key. This puts no query load on the source and catches deletes that polling by `updated_at` would miss ([README, Stack](../../../README.md#stack), [interview notes](../../../docs/interview-notes.md#kafka-and-cdc)). Delivery here is at-least-once: after a failure an event can arrive again. The terms CDC, WAL, slot, offset are explained in the [Glossary](glossary.md).

**Bronze.** A continuously running Spark Structured Streaming job reads the topics in micro-batches and appends raw envelopes to the Iceberg table `bronze.cdc_events`. The payload stays a JSON string, so a schema change in the source does not break ingestion. Bronze is append-only and deliberately allows duplicates: it is a log, not the final state. How the job is built: [chapter 5, building blocks](../architecture/building-blocks.md).

**Silver.** A short Spark job is started by Airflow on a schedule, reads what is new from bronze, parses the events by contracts, sends the unparsable ones to `silver.quarantine`, keeps one row per key and runs `MERGE INTO` into the silver table. A row is updated only if the stored `_last_lsn` is empty (a snapshot row without an LSN) or smaller than the incoming one. So a batch replay and a late event change nothing. Deletes are soft: the row stays with `_is_deleted = true`, and the consumer filters. How this goes in time: [chapter 6, runtime](../architecture/runtime.md); why it is done this way: [chapter 8, cross-cutting concepts](../architecture/concepts.md).

**Gold.** After each merge into silver, dbt on Trino builds staging views, intermediate models and marts (`fct_*`, `dim_*`, `mart_*`). The run is triggered by the Asset `lake.silver`, which the task `merge` publishes after the merge. dbt tests run together with the build. Mart dates are computed from the order purchase time, not from the processing time. Metric definitions: [dbt/models/docs.md](../../../dbt/models/docs.md).

**Consumers.** Superset and Grafana read only the gold marts through a separate catalog `lake_ro`, not silver ([README, What is proven](../../../README.md#what-is-proven)).

**Around the flow.** The Iceberg table catalog is run by Lakekeeper (REST), the files are in MinIO. Prometheus and Grafana watch lag, freshness and failures. The DAG `dq_checks` compares the source, silver and gold every 15 minutes. Which containers live together and how much memory they need: [chapter 7, deployment](../architecture/deployment.md); how correctness is checked: [chapter 10, quality](../architecture/quality.md).

## What "effectively-once" means here { #что-такое-effectively-once-здесь }

Effectively-once in the project means a final state of silver equal to the source. The mechanism: at-least-once delivery plus idempotent sinks. It is not an end-to-end transactional guarantee. Silver matches the source under these conditions: Kafka and the replication slot outlive any downtime of the reader, each key has one writer, a restored Spark checkpoint matches its table. The conditions and the measured cases: [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once), [chapter 8](../architecture/concepts.md), [evidence](../../../docs/evidence.md#status).

Labels of the reliability claims (the source of the labels: [evidence, Status](../../../docs/evidence.md#status)):

| Claim | Label | Where to see it |
|---|---|---|
| The silver merge by LSN: a batch replay and a late event change nothing | Implemented, Verified by the tests `test_replaying_a_batch_changes_nothing` and `test_late_event_does_not_roll_a_row_back` | [`tests/unit/test_silver_upsert.py`](../../../tests/unit/test_silver_upsert.py) |
| Silver matches Postgres on 7 tables | Measured, 2026-10-29 (column values 2026-10-30) | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| Bronze allows duplicates after a hard stop of Connect | Measured, 2026-10-07 | [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios) |
| The gold build passes without errors | Measured, 2026-11-20 | [evidence, Status](../../../docs/evidence.md#status) |
| Loss of the silver checkpoint on a live stack | Not proven: a test only | [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

## Where next { #куда-дальше }

- All arc42 chapters: [Architecture (arc42)](../architecture/index.md).
- Limits and the gap to production: [chapter 11, risks](../architecture/risks.md).
- The first run: [A safe first run](first-run.md).

## Sources { #sources }

- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [README, Stack](../../../README.md#stack)
- [README, What is proven](../../../README.md#what-is-proven)
- [DECISIONS](../../../DECISIONS.md)
- [Architecture (arc42)](../architecture/index.md)
