# Facts behind the Data path with quality gates diagram (d18)

Scope: the data path from the PostgreSQL source to the Superset and Grafana consumers (green path), the checks along it, the red branches to six alerts and to the quarantine, and what the alerts do not do (nothing is delivered). Title, purpose and level are written on the diagram. Paths are relative to the repository root. The diagram has 28 nodes (14 steps and tools, 6 checks, 6 alerts, the quarantine table and one note), a legend of 4 swatches and 2 arrow rows, and in the site SVG only one more legend cell (click and trademark text). The `.d2` files carry no dates; dated measurements are in `_icons/LICENSES.md` and the evidence pages. `ARCHITECTURE.md` is abbreviated `AR`, `OPERATIONS.md` `OP`, `observability/prometheus/alerts.yml` `AL`, `docs/failure-scenarios.md` `FS`, `streaming/spark_jobs/silver_upsert.py` `SU`.

## Green path

| Node or label | file:line | Quote |
|---|---|---|
| oltp_replayer: INSERT, UPDATE, DELETE; edge DML | `AR:18`, `oltp/replayer/replay.py:1` | `RP["oltp_replayer<br/>(host, bursts)"] --> PG[("PostgreSQL<br/>schema shop")]`; "writing real INSERT, UPDATE and DELETE into `shop`" |
| PostgreSQL schema shop, 7 tables | `connect/shop-connector.json:16`, `AR:133` | `"table.include.list": "shop.customers,shop.sellers,shop.products,shop.orders,shop.order_items,shop.payments,shop.reviews"` |
| Debezium shop-connector (Kafka Connect); edge WAL, slot | `connect/shop-connector.json:11-14` | `"plugin.name": "pgoutput"`, `"slot.name": "shop_slot"` |
| Kafka oltp.shop.*; edge change events | `connect/shop-connector.json:11`, `SU:1`, `streaming/spark_jobs/bronze_cdc_ingest.py:1` | `"topic.prefix": "oltp"`; "Kafka `oltp.shop.*` -> `lake.bronze.cdc_events`" |
| spark-bronze, micro-batch | `bronze_cdc_ingest.py:143` | `.trigger(processingTime=f"{settings.bronze_trigger_seconds} seconds")` |
| bronze.cdc_events, Iceberg table; edge append | `bronze_cdc_ingest.py:1`, `:18` | "append-only (ADR-007, ADR-008)"; `TABLE = f"{CATALOG}.bronze.cdc_events"` |
| Lakekeeper catalog, MinIO files (one node); edge catalog, files | `AR:27-28` | `LK["Lakekeeper<br/>(REST catalog)"]`, `MO[("MinIO<br/>warehouse/")]` |
| silver_upsert, Airflow, every 5 min; edge new snapshot | `airflow/dags/silver_upsert.py:30`, `:4`, `AR:82` | `schedule="*/5 * * * *"`; "without a new bronze snapshot skips the merge and publishes no Asset event" |
| silver.*, 7 tables; edge MERGE | `contracts/silver/` (7 files), `SU:8` | customers, order_items, orders, payments, products, reviews, sellers; "Events silver cannot type go to `silver.quarantine`" |
| dbt_build, dbt on Trino; edge Asset event | `airflow/dags/dbt_build.py:1`, `:15`, `dbt/profiles.yml:6`, `AR:38` | "dbt build of lake.gold after every silver merge (Asset lake.silver, ADR-011)"; `schedule=[Asset(SILVER_ASSET_NAME)]`; `type: trino` |
| lake.gold, fct, dim, mart | `AR:97`, `OP:318` | "`select` on the `lake_ro.gold` tables `fct_*`, `dim_*` and `mart_*` only" |
| Superset, Trino user superset, catalog lake_ro; edge read lake_ro.gold | `AR:118-119`, `OP:310`, `OP:318`, `README.md:28` | "It reads `lake_ro.gold` as the Trino user `superset`"; "`lake_ro` (`docker/trino/etc/catalog/lake_ro.properties`)" |
| Grafana: Marketplace reads gold, Pipeline health reads Prometheus; edge Marketplace | `observability/grafana/dashboards/marketplace.json:3`, `:28`, `observability/grafana/dashboards/pipeline-health.json:3`, `:20-22`, `AR:111-114` | `"title": "Marketplace"`, "GMV from lake_ro.gold.mart_daily_sales"; `"title": "Pipeline health"`, datasource `"type": "prometheus"` |

## Checks (green dashed edges)

| Check node | file:line | Quote |
|---|---|---|
| verify: no offset hole or duplicate in bronze | `scripts/verify.sh:68`, `Makefile:62`, `Makefile:65` | `bronze_offsets_ok` failing gives `fail "bronze holds a Kafka offset twice or misses one"`; the `verify` target is described as "bronze holds every Kafka record once, silver matches Postgres on rows, keys, decimal sums and column values: prints verify ok" |
| Silver contract, contracts/silver/*.json | `SU:117-121`, `SU:8` | the contract decides `unparsed_envelope`, `unknown_op`, `null_key`, `type_mismatch`, `null_required`; "Events silver cannot type go to `silver.quarantine`" |
| MERGE by key, newest LSN wins | `SU:133-135` | "One row per primary key, the newest event. Newest is the highest LSN." |
| reconcile, 7 tables; dq_checks every 15 min | `scripts/verify.sh:69`, `airflow/dags/dq_checks.py:71`, `dq_checks.py:3`, `OP:566` | `reconcile` failing gives `fail "silver differs from Postgres ..."`; `schedule="*/15 * * * *"`; "Fails the run: a primary key twice in a silver table; live row counts that differ from Postgres" |
| dbt tests, warn or error | `dbt/tests/_tests.yml:5-21`, `dbt/README.md:40-47` | "warn above 0, error above var payments_mismatch_error_if"; "Error on any row" for the mart and soft-delete tests |
| Gold freshness, gold rebuilt after silver | `dq_checks.py:13-16`, `AL:172-178` | "runs in a row at rest in which gold was not rebuilt after the last data commit of silver ... `lakehouse.dq.gold_stale_runs` (alert GoldStaleAtRest)" |

## Red branches (red edges)

| Edge label and alert node | file:line | Quote |
|---|---|---|
| Debezium to ConnectorNotRunning: task not running, 1m | `AL:10-17` | `absent(kafka_connect_connector_task_status{connector="shop-connector",status="running"} == 1)`, `for: 1m`, `runbook_url: docs/runbooks/connector-failed.md` |
| PostgreSQL to SlotWalRetainedHigh: inactive slot over 64 MiB or any over 512 MiB, 5m | `AL:22-26`, `AL:30` | "(lakehouse_slot_retained_bytes > 64 MiB and lakehouse_slot_active == 0) or ... > 512 MiB", `for: 5m`; summary "with no reader, or over 512 MiB", `runbook_url: docs/runbooks/slot-wal-growth.md` |
| spark-bronze to SparkNoBatch5m: no batch 300 s, 1m; no metric, 5m | `AL:51-69` | `time() - spark_streaming_last_batch_timestamp{query="bronze_cdc_ingest"} > 300`; `absent(...)`, `for: 5m`; `runbook_url: docs/runbooks/spark-stalled.md` |
| silver_upsert to FreshnessAbove15m: silver lag over 900 s | `AL:90-99`, `OP:651` | `last_over_time(lakehouse_silver_lag_seconds[1h]) > 900`; runbook `docs/runbooks/freshness.md` |
| Silver contract to silver.quarantine: cannot be typed; the table has no alert | `SU:249-252`, `dq_checks.py:18`, `OP:566`, `FS:371-375` | "Not exported: new quarantine rows"; "deliberately not exported to Prometheus and has no alert"; check `select reason, count(*) from silver.quarantine group by 1` |
| reconcile to AirflowDagFailed: dq_checks run failed | `dq_checks.py:3`, `docs/runbooks/dq-checks.md:5`, `AL:198-208` | "A red run also fires `AirflowDagFailed`"; `increase(airflow_dagrun_failed_seconds_count[30m]) > 0`, runbook `docs/runbooks/airflow-dag-failed.md` |
| dbt tests to AirflowDagFailed: test error | `dbt_build.py:3`, `AL:198-208` | "No retries: a failed test stays failed."; the same rule, summary "DAG {{ $labels.dag_id }} has a failed run in the last 30 minutes" |
| Gold freshness to GoldStaleAtRest: gold stale, 2 runs | `AL:172-178`, `OP:687` | `last_over_time(lakehouse_dq_gold_stale_runs[1h]) >= 2`, runbook `docs/runbooks/dq-checks.md` |
| The six alerts to Prometheus (no label) | `AL:1-9`, `OP:660-662` | "13 alerts in 16 rules in `observability/prometheus/alerts.yml`" (the diagram draws 6 of the 13) |
| Prometheus to Grafana: Pipeline health, Firing alerts | `OP:663-665`, `observability/grafana/dashboards/pipeline-health.json:18` | `the "Firing alerts" panel`; `"title": "Firing alerts"` |
| Note: No Alertmanager (ADR-023), nothing is delivered | `OP:663-669`, `AR:115` | "No Alertmanager (ADR-023): read them in the Prometheus UI (`/alerts`) ... or the "Firing alerts" panel"; "Grafana has no alerting set up (`provisioning/alerting` is empty) and nothing is delivered anywhere" |

## Links and tooltips (SVG only)

| Node | Target relative to `site/diagrams/d18-quality-flow/enterprise.svg` | Tooltip |
|---|---|---|
| verify | `../../architecture/quality.html` | make verify-fast: bronze_offsets_ok |
| Silver contract | `../../repo/contracts/index.html` | 7 contracts |
| MERGE by key | `../../architecture/runtime.html` | silver_upsert MERGE |
| reconcile, dq_checks; Gold freshness; GoldStaleAtRest | `../../repo/docs/runbooks/dq-checks.html` | make reconcile; lakehouse_dq_gold_stale_runs |
| dbt tests | `../../repo/dbt/index.html` | dbt/tests/_tests.yml |
| silver.quarantine | `../../repo/docs/failure-scenarios.html` | the quarantine query above |
| Alerts | `../../repo/docs/runbooks/{connector-failed,slot-wal-growth,spark-stalled,freshness,airflow-dag-failed}.html` | runbook name |
| Seven tool nodes with a logo (Kafka, Spark, Iceberg, Lakekeeper, Airflow, Superset, Prometheus) | project sites from `handbook/docs/diagrams/_icons/LICENSES.md` | tool name |

The step and check pages are chosen by topic, not quoted from code; each target was checked with `ls handbook/site/...` (see Gaps).

## Legend

| Text | Source |
|---|---|
| Step of the green path, Check, Failed condition, Alert, Green path, Red branch | classes of this diagram; no fact |
| Click text and trademark text (site SVG only, `icons.d2`) | `handbook/docs/diagrams/_icons/LICENSES.md` (marks column and trademark paragraph); no fact |

## Gaps

- Six of the 13 alerts are drawn. `ContainerRestarting`, `SparkRestartLoop`, `SlotWalHeldIdle`, `DqChecksStale`, `CdcStalledSourceWrites`, `ScrapeTargetDown` and `SilverGoldNotCompared` are not on this diagram.
- `AirflowDagFailed` is drawn from the failed `dq_checks` run and from a `dbt_build` test error. It fires on any failed DAG run (`AL:198-208`); `silver_upsert` has one retry, so a run that ends `success` after the retry does not fire it (`docs/runbooks/airflow-dag-failed.md:28-29`).
- A dbt test at `warn` does not fail the build; only `error` does (`dbt/README.md:40-47`). The red edge is the error case.
- Lakekeeper and MinIO share one node, linked to bronze with a dashed line; silver and gold use them the same way and are not drawn again. MinIO and Trino are named in text only (no logo).
- The silver lag alert measures the age of the oldest bronze snapshot silver has not merged (`OP:678`), so its edge starts at `silver_upsert`.
- The quarantine node is a failed condition without an alert and without a runbook; the diagram does not draw an alert for it.
- The link targets for the checks `verify`, `MERGE by key` and `Silver contract` are overview pages, not runbooks: there is no runbook for them.
- No claim of exactly-once end to end is made; the diagram shows checks, not a delivery guarantee.

## Render

`cd handbook && ./build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0, `handbook/tools/versions.txt`) and runs `tools/svg_links.py` on it. It also draws two PNG files for posts into `handbook/.cache/media`: a dark one from `dark.d2`, and an enterprise one from the copy that `tools/png_source.py` writes to `.cache/png-src/d18-quality-flow/` without `icons` and `links`. Neither PNG has logos, links, tooltips, click text or trademark text. `enterprise.d2` imports `model`, `icons` and `links`; `icons.d2` and `links.d2` hold everything that is only for the site SVG; `dark.d2` imports `model` only. Without the build script, from this folder: `d2 enterprise.d2 enterprise.svg`, then `uv run --no-project python ../../../tools/svg_links.py enterprise.svg`.
