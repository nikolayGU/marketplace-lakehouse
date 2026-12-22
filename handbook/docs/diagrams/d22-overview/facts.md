# D22 Platform overview: facts

Purpose: the whole path on one picture that reads without a click in a narrow column (site, README). Level: data flow by layer. Paths are relative to the repository root.

## Nodes

| Diagram label | Evidence |
|---|---|
| PostgreSQL, real orders, replayed | `ARCHITECTURE.md:70-75` the replayer loads the Olist dataset and replays it as real INSERT, UPDATE, DELETE statements |
| Debezium (CDC) | `ARCHITECTURE.md:76-78` PostgreSQL connector reads the WAL |
| Kafka | `ARCHITECTURE.md:77-78` one topic per table |
| Iceberg bronze, raw events, append only | `ARCHITECTURE.md:79-81` appends raw envelopes to `bronze.cdc_events` |
| Iceberg silver, current state | `README.md:57` "Silver is typed current state with soft deletes" |
| dbt on Trino | `ARCHITECTURE.md:96-98` |
| Gold, tested marts | `ARCHITECTURE.md:96-99` marts, tests run with the build |
| Superset and Grafana | `ARCHITECTURE.md:117-123` |

## Arrows

| Arrow | Evidence |
|---|---|
| PostgreSQL -> Debezium, WAL | `ARCHITECTURE.md:76-77` logical replication slot |
| Debezium -> Kafka, events | `ARCHITECTURE.md:77-78` |
| Kafka -> bronze, Spark Streaming | `ARCHITECTURE.md:79-80` `bronze_cdc_ingest` |
| bronze -> silver, Spark MERGE | `ARCHITECTURE.md:83-88` `silver_upsert`, `MERGE INTO silver.<table>` |
| silver -> dbt, read; dbt -> gold, build | `ARCHITECTURE.md:96-99` |
| gold -> Superset and Grafana, read | `ARCHITECTURE.md:42-43` |
| silver and PostgreSQL, reconcile: rows, keys, decimal sums, column values, 7 tables | `scripts/chaos/lib.sh:259-264`; `Makefile:68`; `README.md:57` for the layers. The 7 tables are the files of `contracts/silver/` |

## Caption

| Text | Evidence |
|---|---|
| Airflow runs the merge and dbt | `ARCHITECTURE.md:83` `silver_upsert` from Airflow; `airflow/dags/dbt_build.py:1` |
| Prometheus collects metrics and alerts | `ARCHITECTURE.md:112-116` |

## Social card

`handbook/tools/social_card.html` is the source of `handbook/docs/assets/img/social-card.png`; the render command is in its head comment. The line about the killed Kafka Connect is `docs/evidence.md:162` (run of 2026-10-07: 253 events arrived twice; rows, keys and sums matched for 7 tables).
