# Building blocks

Chapter 5 of arc42: the containers of the platform and the internals of the streaming and silver jobs. Audience: data and platform engineers.

## Container view (D02)

[![D02, containers of the platform](../diagrams/d02-containers/enterprise.svg)](../diagrams/d02-containers/enterprise.svg)

[Facts behind the diagram](../diagrams/d02-containers/facts.md).

## Component view of the Spark jobs (D03)

[![D03, components of the bronze and silver jobs](../diagrams/d03-components/enterprise.svg)](../diagrams/d03-components/enterprise.svg)

[Facts behind the diagram](../diagrams/d03-components/facts.md).

D03 opens the two Spark containers of D02 down to modules and functions. Both jobs build their Iceberg session through the same catalog module, and the silver job also loads the JSON Schema contracts that type the columns. The Airflow task that starts the merge is drawn as the caller. Not drawn, and listed under [Gaps in the D03 facts](../diagrams/d03-components/facts.md#gaps): the silver job has no Prometheus endpoint (only the bronze job has a listener).

## How to read the containers

Every container has one job and one place in the flow ([README, Stack](../../../README.md#stack) lists the job of each component and the alternative that was rejected).

| Block | Responsibility | Written by | Decision |
|---|---|---|---|
| PostgreSQL `shop` | source of truth, seven tables | the replayer | [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay), [ADR-002](../../../DECISIONS.md) |
| Debezium on Kafka Connect, Kafka | turn the WAL into one keyed topic per table | Debezium | [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker), [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables) |
| Bronze (`bronze.cdc_events`) | raw, append-only journal of every event | Spark streaming job | [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text) |
| Silver | typed current state, one row per key, soft deletes, quarantine | `silver_upsert` | [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table), [ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write) |
| Gold | staging, intermediate and marts | dbt on Trino | [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart) |
| Lakekeeper and MinIO | Iceberg REST catalog and object storage under all three layers | n/a | [ADR-005](../../../DECISIONS.md#adr-005-catalog-jdbc-first-rest-as-should-have) |
| Airflow | batch schedule: silver merge, dbt, checks, maintenance; not the stream | n/a | [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator) |
| Prometheus and Grafana | lag, freshness, failures, alert rules | exporters | [ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources) |
| Superset and Grafana (BI) | read gold only | n/a | [ADR-027](../../../DECISIONS.md#adr-027-superset-as-the-bi-layer-with-an-mcp-endpoint), [ADR-028](../../../DECISIONS.md#adr-028-read-only-bi-access-catalog-lake_ro-and-trino-file-based-access-control) |

The layer table with the idempotency key of each layer stays in [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).

## Streaming bronze and silver, in words

The internals of the two Spark jobs in one paragraph each; the same jobs as modules are in D03 above. The steps are in [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), items 3 and 4.

**Bronze (`bronze_cdc_ingest`)** is one long-running streaming query (micro-batches of 20 s) that subscribes to all `oltp.shop.*` topics and appends the raw envelopes. It keeps no business logic, so it has no reason to fail on content. It resumes from its checkpoint after a crash ([OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)). Label: **Implemented**, the query in [`streaming/spark_jobs/bronze_cdc_ingest.py`](../../../streaming/spark_jobs/bronze_cdc_ingest.py) and the 20 s trigger in [`streaming/spark_jobs/settings.py:25`](../../../streaming/spark_jobs/settings.py); the resume from the checkpoint is **Measured**, 2026-10-07 ([evidence, Status](../../../docs/evidence.md#status)).

**Silver (`silver_upsert`)** is a short job started by Airflow. It reads the bronze snapshots committed since the last run, and for each table parses against the contract, sends what it cannot type to quarantine, keeps the newest event per key and merges guarded by the LSN. It then exits ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). The split into a streaming and a batch job, and why, is [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge).

Labels: bronze after a Spark kill is **Measured**, 2026-10-07, no repeated or missing offset ([evidence, Status](../../../docs/evidence.md#status), [scenario 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch)). Silver is **Measured**, 2026-10-29: `make reconcile` matches Postgres on rows, keys and decimal sums for all seven tables ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). BI reading gold only is **Measured**, 2026-10-29 ([evidence, Trino access control](../../../docs/evidence.md#trino-access-control)).

## Sources

- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [README, Stack](../../../README.md#stack)
- [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS](../../../DECISIONS.md)
- [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together)
