# Facts behind the purchase date and on-time rate lineage diagram (d07)

Every hop, transformation text and label in `model.d2` maps to a file and line of the repository
(paths relative to the repository root). The facts come from reading the repository only; dbt and
the stack were not run for this diagram.

The metric lives in `mart_delivery_sla.on_time_rate` (`dbt/models/marts/_marts.yml:65-66`),
computed from `fct_orders`.

| Hop and label | Source | Quote |
|---|---|---|
| 1. All five order timestamps are shifted by one constant interval | `oltp/replayer/load.py:31-39,165-169`; `ARCHITECTURE.md:70-71` | `"orders": ("order_purchase_timestamp", "order_approved_at", ... "order_estimated_delivery_date")`; `assignments = ", ".join(f"{c} = {c} + %s" ...)`; `with all timestamps shifted so the last day of the dataset is "today"` |
| 1. The shift is `now (UTC)` minus the last purchase timestamp, one value | `oltp/replayer/load.py:221-229` | `"select (now() at time zone 'utc') - max(order_purchase_timestamp) "` `"from replay.orders"`; `shift_staging(conn, shift)` |
| 1. Business time, not processing time | `dbt/models/docs.md:1-6` | `The date of order_purchase_timestamp: business time, shifted by one constant so that the last purchase of the full Olist history fell on the day of the initial load` |
| 2. Postgres type `timestamp not null`, estimate too | `oltp/migrations/001_schema.sql:38,42` | `order_purchase_timestamp timestamp not null,` `order_estimated_delivery_date timestamp not null,` |
| 2. Status is one of eight values | `oltp/migrations/001_schema.sql:43-47` | `'created', 'approved', 'invoiced', 'processing', 'shipped', 'delivered', 'canceled', 'unavailable'` |
| 2. Initial share inserted from staging; the rest inserted on `order_insert` with status `created` | `oltp/replayer/load.py:177-180`; `oltp/replayer/replay.py:42-47`; `oltp/replayer/load.py:76` | `insert into shop.orders select * from replay.orders where order_purchase_timestamp <= %s`; `select order_id, customer_id, 'created', order_purchase_timestamp, ...`; `select t0, 'order_insert', order_id, null from tl` |
| 3. Debezium sends a naive timestamp as epoch milliseconds | `connect/shop-connector.json:22,26`; `streaming/spark_jobs/contracts.py:61` | `"time.precision.mode": "connect"`; `"value.converter.schemas.enable": "false"`; `# time.precision.mode=connect: epoch milliseconds of a naive timestamp.` |
| 3. Wire type of the column is `integer` in the silver contract | `contracts/silver/orders.json:13` | `"order_purchase_timestamp": {"type": "integer", "x-silver-type": "timestamp_ntz"},` |
| 4. Bronze keeps the row as JSON text, no typing | `streaming/spark_jobs/bronze_cdc_ingest.py:3-5,31,59` | `keeps `before` and `after` as JSON text. Typing happens in silver`; `StructField("after", StringType())`; `after string,` |
| 5. Silver type `timestamp_ntz` | `contracts/silver/orders.json:13` | `"x-silver-type": "timestamp_ntz"` |
| 5. Epoch milliseconds converted to a naive timestamp, out-of-range becomes null | `streaming/spark_jobs/contracts.py:55-56,59-69` | `case when {field} between {MIN_EPOCH_MS} and {MAX_EPOCH_MS} then timestampadd(DAY, {field} div 86400000, timestampadd(MILLISECOND, {field} % 86400000, {epoch})) end` |
| 5. Soft delete flag | `streaming/spark_jobs/silver_upsert.py:95` | `(F.col("op") == "d").alias("_is_deleted"),` |
| 5. `_updated_at` is processing time, a separate column | `streaming/spark_jobs/silver_upsert.py:29,149`; `dbt/models/marts/fct_orders.sql:1-2` | `("_updated_at", "timestamp")`; `.withColumn("_updated_at", F.current_timestamp())`; `updated_at is processing time and serves only as the watermark of mart_daily_sales.` |
| 6. stg_orders passes the column through, renames the metadata | `dbt/models/staging/stg_orders.sql:5,10-12` | `order_purchase_timestamp,` `_is_deleted as is_deleted,` `_updated_at as updated_at` `from {{ source('silver', 'orders') }}` |
| 7. Deleted-order filter | `dbt/models/intermediate/int_orders_enriched.sql:16-17`; `dbt/models/marts/fct_orders.sql:1` | `from {{ ref('stg_orders') }}` `where not is_deleted`; `Grain: order_id, live orders of silver.` |
| 8. `purchase_date` is a cast to date | `dbt/models/marts/fct_orders.sql:20` | `cast(order_purchase_timestamp as date) as purchase_date,` |
| 8. `is_delivered` | `dbt/models/marts/fct_orders.sql:21` | `order_status = 'delivered' as is_delivered,` |
| 8. `delivery_days` | `dbt/models/marts/fct_orders.sql:23-27` | `date_diff('day', cast(order_purchase_timestamp as date), cast(order_delivered_customer_date as date)) as delivery_days,` |
| 8. `is_late`, null unless delivered | `dbt/models/marts/fct_orders.sql:28-34` | `-- Null unless delivered: lateness is defined only for a delivered order.` `case when order_status = 'delivered' then cast(order_delivered_customer_date as date) > cast(order_estimated_delivery_date as date) end as is_late` |
| 8. `fct_orders` reads `int_orders_enriched` | `dbt/models/marts/fct_orders.sql:41` | `from {{ ref('int_orders_enriched') }}` |
| 9. `purchase_month` | `dbt/models/marts/mart_delivery_sla.sql:4,13` | `date_trunc('month', purchase_date) as purchase_month,` ... `group by date_trunc('month', purchase_date), customer_state` |
| 9. Counts and ratio, delivered orders only | `dbt/models/marts/mart_delivery_sla.sql:6-9` | `count_if(is_delivered) as delivered_orders,` `count_if(is_delivered and not is_late) as on_time_orders,` `{{ safe_divide('count_if(is_delivered and not is_late)', 'count_if(is_delivered)') }} as on_time_rate,` |
| 9. Grain and calendar-date rule, delivered without a date is not on time | `dbt/models/marts/mart_delivery_sla.sql:1-2` | `Grain: purchase_month, customer_state. On time: delivered no later than the estimated date, by calendar date. A delivered order without a delivery date is delivered, not on time.` |
| 9. mart reads `fct_orders` | `dbt/models/marts/mart_delivery_sla.sql:12` | `from {{ ref('fct_orders') }}` |
| 10. Definition of `purchase_date` | `dbt/models/docs.md:1-6` | `Every date in the marts is a purchase date, never a processing time.` |
| 10. Definition of on-time rate | `dbt/models/docs.md:23-28` | `On-time rate: the share of delivered orders with date(order_delivered_customer_date) <= date(order_estimated_delivery_date). A delivered order without a delivery date counts as delivered and not on time. The denominator is delivered orders only` |
| Reader: Superset `on_time_by_month` reads `mart_delivery_sla`, x axis `purchase_month`, metric `on_time_rate` | `docker/superset/dashboards/charts/on_time_by_month.yaml:9,13,98`; `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/mart_delivery_sla.yaml:1,16` | `x_axis: purchase_month`; `- on_time_rate`; `dataset_uuid: c0822663-9010-5fb9-aa39-8d903267a354`; `table_name: mart_delivery_sla` |
| Reader: Superset `kpi_on_time` reads `fct_orders`, filter on `purchase_date` ("Last quarter"), metric `on_time_rate` | `docker/superset/dashboards/charts/kpi_on_time.yaml:9,12,14,59`; `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:1,16` | `metric: on_time_rate`; `subject: purchase_date`; `comparator: Last quarter`; `dataset_uuid: ab73c7d5-dce3-5791-a95e-6fbb48d0a084`; `table_name: fct_orders` |
| Reader: Grafana "Delivery SLA by state" reads `fct_orders`, grouped by `customer_state` | `observability/grafana/dashboards/marketplace.json:161,210` | `"title": "Delivery SLA by state"`; `... count_if(is_delivered AND NOT is_late) ... FROM lake_ro.gold.fct_orders GROUP BY customer_state` |
| Arrow label "oltp_replayer (load, then events)" | `oltp/replayer/load.py:221-229`; `oltp/replayer/replay.py:163-168` | `shift_staging(conn, shift)`; `sql = STATUS_SQL.get(status)` (the load shifts and promotes, the events replay the rest) |
| Arrow label "Debezium shop-connector (WAL, pgoutput)" | `connect/shop-connector.json:2,12` | `"name": "shop-connector"`; `"plugin.name": "pgoutput"` |
| Arrow label "spark-bronze stream (bronze_cdc_ingest)" | `docker/compose.yaml:302`; `streaming/spark_jobs/bronze_cdc_ingest.py:19` | `spark-bronze:`; `QUERY_NAME = "bronze_cdc_ingest"` |
| Arrow label "silver_upsert (Spark MERGE)" | `streaming/spark_jobs/silver_upsert.py:271`; `ARCHITECTURE.md:35` | `events.sparkSession.sql(merge_sql(f"{SILVER}.{contract.table}", view, contract))`; `Airflow silver_upsert, every 5 min<br/>Spark AvailableNow, MERGE` |
| Arrow label "dbt on Trino" (hops 5 to 9) | `dbt/profiles.yml:6` | `type: trino` |
| Arrow label "definition of the metric" | `dbt/models/docs.md:23-28` | `{% docs on_time_rate %}` |
| Silver `orders` partition (named in "Skipped") | `streaming/spark_jobs/silver_upsert.py:41` | `{"orders": ("months(order_purchase_timestamp)",)}` |

## Gaps

- The dbt exposures list `fct_orders` and `mart_delivery_sla` for the Superset dashboard (`dbt/models/marts/_exposures.yml:34-38`) and `fct_orders` for Grafana (`:47-50`). The diagram follows the chart and panel files, not the exposures.
- The dataset metric `on_time_rate` in Superset has two definitions: `1.0 * SUM(on_time_orders) / NULLIF(SUM(delivered_orders), 0)` on `mart_delivery_sla` (`mart_delivery_sla.yaml:26-29`) and `1.0 * COUNT_IF(is_delivered AND NOT is_late) / NULLIF(COUNT_IF(is_delivered), 0)` on `fct_orders` (`fct_orders.yaml:70-73`). The diagram shows which dataset each chart uses, not that the two agree on data; no query was run.
- Skipped on the lineage path, as stated on the diagram: quarantine of rows that fail typing (`streaming/spark_jobs/silver_upsert.py:120`), the silver partition by month, the join to customers for `customer_state` in `int_orders_enriched`, the other Superset charts that use these datasets.
- Status values in the filter: the diagram shows `is_delivered` as the only order status filter on this path. `canceled` is not tested in `is_late` or the mart; a non-delivered order is in neither part of the ratio (`dbt/models/docs.md:26-27`). The states of an order are in D13.
- The date shift constant is computed once at load; its value and the last purchase date of the data are not in a source and are not stated (`dbt/models/docs.md:3-4` says the data ends earlier than the full history).
- The Postgres staging column type in `replay.orders` is not read; the diagram says only that the values are shifted.
- Other Superset charts on `mart_delivery_sla` (for example `delivery_sla.yaml`) and the Grafana panels are not traced.

## Layout

One vertical chain of ten hops. Each hop is a zone with the type of the column (colored by layer, red where the type changes) next to the exact text applied. Readers sit at the end of the chain: the two Superset charts and the Grafana panel, each joined to the model it reads. Zone labels sit outside the border (top left); the "Read by" label is short so that no edge crosses it.

Counts: 10 hop zones, 9 type boxes, 10 text boxes, 3 reader boxes in the "Read by" zone, 12 edges (9 chain hops with a label, 3 to readers) and 8 legend items. All labels, the edges and the legend are in the tables above; the legend colours are the layer classes of `../_style/enterprise.d2`.

## Render

Run from this directory with `d2` v0.9.0 on PATH.

```bash
d2 enterprise.d2 enterprise.svg
d2 --scale 0.3 enterprise.d2 enterprise.png   # preview
d2 --scale 0.3 dark.d2 dark.png               # Telegram variant
```
