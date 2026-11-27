# Facts behind the C4 Container diagram (d02)

Scope: level 2 (C4 Container) of marketplace-lakehouse. Every node, edge label and legend entry
maps to a file in this repository. Paths are relative to the repository root.

## Nodes

| Node on the diagram | Source (file:line) | Quote |
|---|---|---|
| Data analyst | `ARCHITECTURE.md:116` | "Superset is the main BI layer ... a dashboard `Marketplace`" (the person is a role, not a service) |
| Data / platform engineer | `README.md:168`, `docker/compose.yaml:541`, `:648` | "New engineer, 1 h" at `README.md:168` (weak source: the person is a role; Airflow UI is published on `:8090`, Grafana on `:3000`) |
| oltp-replayer (side component, host process or container, started on request) | `docker/compose.yaml:425`, `Makefile:36`, `:74`, `:77`, `DECISIONS.md:214` | "`make start` brings up `core` without the replayer container"; `make replay-burst` "on the host"; `make replay-live` "the oltp-replayer container" (ADR-016) |
| postgres-oltp | `docker/compose.yaml:57`, `:62` | `postgres-oltp:`, `postgres -c wal_level=logical` |
| schema shop, 7 tables | `connect/shop-connector.json:16`, `README.md:6` | `"table.include.list": "shop.customers,shop.sellers,...,shop.reviews"` |
| kafka-connect (Debezium PostgreSQL connector) | `docker/compose.yaml:122`, `connect/shop-connector.json:4` | `kafka-connect:`, `io.debezium.connector.postgresql.PostgresConnector` |
| kafka, topics oltp.shop.* | `docker/compose.yaml:85`, `streaming/spark_jobs/settings.py:24` | `kafka:` image `apache/kafka:4.3.1`, `bronze_topic_pattern: str = r"oltp\.shop\..*"` |
| spark-bronze (bronze_cdc_ingest, 20 s micro-batch) | `docker/compose.yaml:302`, `streaming/spark_jobs/settings.py:25` | `spark-bronze:`, `bronze_trigger_seconds: int = 20` |
| spark-orders-per-minute (profile stateful) | `docker/compose.yaml:351`, `:355`, `ARCHITECTURE.md:91` | `profiles: [stateful]`, "keeps a 1-minute window" |
| lakekeeper (Iceberg REST catalog, used by Spark and Trino) | `docker/compose.yaml:222`, `:247` | "ADR-005: Lakekeeper, the Iceberg REST catalog of Spark and Trino." |
| postgres-meta (Lakekeeper, Airflow, Superset databases) | `docker/compose.yaml:499` | "postgres-meta belongs to core: the databases of Lakekeeper, Airflow and Superset." |
| Iceberg tables, catalog lake: bronze.cdc_events | `ARCHITECTURE.md:79` | "appends raw envelopes to `bronze.cdc_events` (Iceberg)" |
| silver.* (typed, soft deletes, quarantine) | `ARCHITECTURE.md:85` | "unparsable rows to `silver.quarantine`, and runs `MERGE INTO silver.<table>`" |
| gold (marts, dbt) | `ARCHITECTURE.md:95` | "dbt on Trino builds `stg_*` views, `int_*` models and marts" |
| minio (bucket lakehouse: warehouse/ and checkpoints/) | `.env.example:36`, `docker/minio/create-bucket.sh:4-6`, `docker/compose.yaml:27` | `S3_BUCKET=lakehouse`, `mc mb ... "lake/$S3_BUCKET/warehouse"`, `.../checkpoints`, `CHECKPOINT_ROOT: s3a://${S3_BUCKET}/checkpoints` |
| airflow (api-server, scheduler, dag-processor) | `docker/compose.yaml:524`, `:557`, `:586` | `airflow-api-server:`, `airflow-scheduler:`, `airflow-dag-processor:` |
| airflow DAGs silver_upsert, dbt_build, dq_checks, iceberg_maintenance, iceberg_orphans (paused) | `airflow/dags/*.py` (5 files), `airflow/dags/iceberg_orphans.py:1`, `docker/airflow/airflow.env:9`, `ARCHITECTURE.md:100-108` | "weekly search for orphan files ... (ADR-025)", "The DAG is created paused", DAGs start paused |
| spark-silver (Trigger.AvailableNow, MERGE INTO silver) | `docker/compose.yaml:397`, `streaming/spark_jobs/silver_upsert.py:325`, `:160` | `.trigger(availableNow=True)`, `merge into {target} t` |
| dbt (inside the airflow node text, not a container) | `docker/compose.yaml:527`, `:572`, `docker/airflow/airflow.env:3`, `airflow/dags/dbt_build.py:24-31` | "apache/airflow:3.3.2 + dbt-trino", `AIRFLOW__CORE__EXECUTOR=LocalExecutor`, `BashOperator(`; tasks "run as processes inside the scheduler container" |
| trino (Iceberg connector) | `docker/compose.yaml:458`, `docker/trino/etc/catalog/lake.properties:4` | `trino:`, `connector.name=iceberg` |
| superset (profile bi, Marketplace dashboard) | `docker/compose.yaml:755`, `:762`, `ARCHITECTURE.md:116` | `superset:`, `profiles: [bi]`, "a dashboard `Marketplace`" |
| superset-mcp (MCP endpoint, profile bi) | `docker/compose.yaml:834`, `:824` | `superset-mcp:`, "MCP endpoint of Superset for agents" |
| exporters (JMX, postgres, kafka, StatsD, container-exporter, Spark metrics :4041) | `docker/compose.yaml:664`, `:686`, `:710`, `:730`, `docker/connect/Dockerfile:3` | `kafka-exporter:`, `postgres-exporter:`, `statsd-exporter:`, `container-exporter:`, "-javaagent:<jar>=9404", `targets: ["spark-bronze:4041"]` (`observability/prometheus/prometheus.yml:13-18`) |
| "scraped from every zone" | `ARCHITECTURE.md:111` | "Prometheus scrapes Kafka, Connect, PostgreSQL ..., the Spark driver ..., Airflow (StatsD) and a small `container-exporter`" |
| prometheus (16 alert rules) | `docker/compose.yaml:610`, `ARCHITECTURE.md:54` | `prometheus:`, "Prometheus<br/>16 alert rules" (16 `- alert:` keys counted in `observability/prometheus/alerts.yml`) |
| grafana (Pipeline health, Infra, Marketplace dashboard) | `docker/compose.yaml:632`, `ARCHITECTURE.md:113`, `dbt/models/marts/_exposures.yml:39-50` | `grafana:`, "Grafana shows \"Pipeline health\" and \"Infra\"" |

## Edge labels

| Edge label | Source (file:line) | Quote |
|---|---|---|
| oltp-replayer to postgres-oltp: SQL INSERT / UPDATE / DELETE | `oltp/replayer/replay.py:1` | "writing real INSERT, UPDATE and DELETE into `shop`" |
| postgres-oltp to kafka-connect: logical replication (pgoutput) | `connect/shop-connector.json:12`, `docker/compose.yaml:62` | `"plugin.name": "pgoutput"`, `wal_level=logical` |
| kafka-connect to kafka: Kafka, JSON | `connect/shop-connector.json:24` | `"value.converter": "org.apache.kafka.connect.json.JsonConverter"` |
| kafka to spark-bronze: subscribe oltp.shop.* | `streaming/spark_jobs/bronze_cdc_ingest.py:129` | `.option("subscribePattern", settings.bronze_topic_pattern)` |
| kafka to spark-orders-per-minute: subscribe | `ARCHITECTURE.md:91` | "Spark job `orders_per_minute` ... reads Kafka" |
| spark-orders-per-minute to silver: upsert | `ARCHITECTURE.md:91` | "upserts into `silver.orders_per_minute`" (continuation of the item) |
| spark-bronze to bronze: Iceberg append | `ARCHITECTURE.md:79` | "appends raw envelopes to `bronze.cdc_events` (Iceberg)" |
| spark-silver to tables: reads bronze incrementally, MERGE INTO silver | `ARCHITECTURE.md:82-85` | "reads bronze incrementally (Iceberg streaming source) ... `MERGE INTO silver.<table>`" |
| trino to tables: reads bronze and silver, writes gold marts | `ARCHITECTURE.md:95`, `:118`, `airflow/dags/lakehouse/sql.py:5-10`, `:52`, `:62`, `:88` | "dbt on Trino builds ... marts"; Superset "reads `lake_ro.gold`"; `from lake.bronze."cdc_events$snapshots"` (snapshot check of silver_upsert), `from lake.bronze.cdc_events` (dq_checks queries) |
| Iceberg tables to minio: S3 API | `docker/trino/etc/catalog/lake.properties:11`, `docker/compose.yaml:27` | `s3.endpoint=${ENV:S3_ENDPOINT}`, `CHECKPOINT_ROOT: s3a://${S3_BUCKET}/checkpoints` |
| trino to lakekeeper: Iceberg REST | `docker/trino/etc/catalog/lake.properties:5-6` | `iceberg.catalog.type=rest`, `iceberg.rest-catalog.uri=${ENV:LAKEKEEPER_URI}` |
| lakekeeper to postgres-meta: catalog DB | `docker/compose.yaml:234` | `LAKEKEEPER__PG_DATABASE_URL_WRITE: postgresql://...@postgres-meta:5432/...` |
| airflow to spark-silver: DockerOperator, every 5 min | `airflow/dags/silver_upsert.py:30`, `:52` | `schedule="*/5 * * * *"`, `merge = DockerOperator(` |
| airflow to trino: Trino SQL: dbt build, dq_checks, bronze snapshot check (silver_upsert) | `dbt/profiles.yml:6`, `airflow/dags/dq_checks.py:30`, `airflow/dags/silver_upsert.py:43-50` | `type: trino`; `from lakehouse.clients import postgres_rows, postgres_value, trino_rows, trino_value`; `rows = trino_rows(settings, sql.LATEST_BRONZE_SNAPSHOT)` inside `bronze_has_new_snapshot` (the `@task.short_circuit` that decides whether `merge` runs) |
| superset to trino: Trino SQL (lake_ro) | `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:2` | `sqlalchemy_uri: trino://superset@trino:8080/lake_ro` |
| grafana to trino: Trino SQL (lake_ro) | `observability/grafana/provisioning/datasources/trino.yml:5-11`, `dbt/models/marts/_exposures.yml:39-50` | `url: http://trino:8080`; "panel queries name lake_ro.gold.<table>"; "read through the lake_ro catalog" |
| grafana queries prometheus: queries | `observability/grafana/provisioning/datasources/prometheus.yml:8` | `url: http://prometheus:9090` |
| exporters to prometheus: scrape /metrics | `observability/prometheus/prometheus.yml:2`, `:21-33` | `scrape_interval: 15s`, `targets: ["kafka-connect:9404"]` and the other jobs |
| superset to superset-mcp (plain link) | `docker/compose.yaml:824` | "MCP endpoint of Superset for agents" |
| analyst views dashboards | `ARCHITECTURE.md:116`, `dbt/models/marts/_exposures.yml:4` | "a dashboard `Marketplace` of 13 charts"; exposure `marketplace_superset` |
| engineer operates airflow, watches grafana | `docker/compose.yaml:541`, `:648` | `"${BIND_IP...}:8090:8080"` (Airflow), `"${BIND_IP...}:3000:3000"` (Grafana); role link, no protocol label |

## Profiles and the dashed style

The dashed (side component) style marks components outside the main data path: the replayer (started
on request), the one-minute window job (profile stateful) and the MCP endpoint (profile bi, started together
with the dashboard). Other services gated by a
compose profile are part of the main path and are drawn solid; their profile is written in the node
text.

| Diagram element | Source (file:line) | Quote |
|---|---|---|
| Legend "Side component, outside the main data path" (oltp-replayer, started on request) | `Makefile:36-37`, `Makefile:74-77` | `start: ## core without the replayer container, plus trino (ADR-016)`, `replay-live: ## spends the replay budget: the oltp-replayer container plays at REPLAY_SPEED until stopped` |
| Legend: spark-orders-per-minute (started with `make up PROFILE=stateful`) | `docker/compose.yaml:355`, `ARCHITECTURE.md:91` | `profiles: [stateful]`, "Spark job `orders_per_minute` (profile `stateful`, ADR-024)" |
| Legend: superset-mcp (started together with superset by `make up PROFILE=bi`) | `docker/compose.yaml:834`, `:838`, `OPERATIONS.md:28` | `superset-mcp:`, `profiles: [bi]`; `OPERATIONS.md:28` "swap orchestrate for bi", "superset 1280M, superset-mcp 512M" |
| spark-silver text "profile jobs" | `docker/compose.yaml:397`, `:401` | `spark-silver:`, `profiles: [jobs]` |
| airflow text "profile orchestrate" | `docker/compose.yaml:524`, `:530` | `airflow-api-server:`, `profiles: [orchestrate]` |
| prometheus and grafana text "profile obs" | `docker/compose.yaml:610`, `:613`, `:632`, `:635` | `prometheus:`, `profiles: [obs]`, `grafana:`, `profiles: [obs]` |
| Legend "Flow of a side component" (replayer to postgres, kafka to window job, window job to silver, superset to MCP) | same rows as the edges below | |

## Gaps

- The Airflow to spark-silver edge says "DockerOperator" only. The socket mount is at
  `docker/compose.yaml:574`; no protocol name is claimed beyond that.
- Airflow, Spark and Connect telemetry paths (StatsD UDP, Spark listener on :4041, JMX on :9404) are
  folded into one node "exporters" and one edge. The sources are in
  `observability/prometheus/prometheus.yml` and `docker/airflow/airflow.env:22`.
- Airflow to postgres-meta (`docker/airflow/airflow.env:17`) and Superset to postgres-meta
  (`docker/compose.yaml:38`) are not drawn; the postgres-meta node text names Airflow and Superset.
- kafka-ui, `lakekeeper-bootstrap`, `lakekeeper-migrate`, `minio-init`, `superset-init` are one-shot or
  tool containers and are left out of level 2.
- All five DAGs, `iceberg_maintenance` and `iceberg_orphans` included, are named only in the Airflow
  node text; there are no separate DAG nodes.
- `dq_checks` reads Postgres (`airflow/dags/dq_checks.py:145`, `postgres_value`) and Trino. Only the
  Trino read is drawn; an edge to postgres-oltp is omitted because it would cross the Source zone.
- The Asset lake.silver link between silver_upsert and dbt_build is inside the airflow node text
  (both are DAGs of the same scheduler), so there is no separate dbt node or edge.
- The Lakekeeper to MinIO storage link is not drawn: the warehouse credentials are registered by
  `lakekeeper-bootstrap`, which this diagram does not follow.
- The Spark to Lakekeeper REST edge (`streaming/spark_jobs/catalog.py:33-35`) is not drawn as a line;
  it is stated in the Lakekeeper node text.
- Replayer: `ARCHITECTURE.md:18` says "host, bursts"; `make replay-burst` runs on the host and
  `make replay-live` starts the container (`Makefile:74`, `:77`, ADR-016 at `DECISIONS.md:214`).
- The Grafana to Trino edge is the one long line in the picture: Grafana sits in the Observability
  zone, Trino in the Batch zone, and both zones are fixed by the numbering.
- No ports or protocol versions are shown.

## Layout

`rowa`, `rowb`, `rowc` and the `*_w` boxes in `model.d2` are invisible grid wrappers (two rows of
zones, one row for the legend; the person shapes sit in their own wrapper so the grid does not
stretch them). The numbered zones read 1 to 5 as labels, not as a left to right order. Colors and
shapes come from `../_style/enterprise.d2` and `../_style/dark.d2`.

## Render

Run from this directory with `d2` v0.9.0 on PATH.

```bash
d2 enterprise.d2 enterprise.svg
d2 --scale 0.32 enterprise.d2 enterprise.png   # preview, about 2430 px wide
d2 --scale 0.32 dark.d2 dark.png               # Telegram variant
```
