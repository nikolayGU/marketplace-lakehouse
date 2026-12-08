# Facts behind the data flow and lineage diagrams

Every node, edge and transformation label in `flow.d2` and `lineage.d2` maps to a file and line of
the repository (paths relative to the repository root). Facts come from reading the repo only;
no live stack was touched and dbt was not run.

## Diagram 1: `flow.d2` (medallion data flow, table level)

| Diagram element | Source | Quote |
|---|---|---|
| 7 source tables: customers, sellers, products, orders, order_items, payments, reviews | `oltp/migrations/001_schema.sql:7,15,22,34,51,62,76` | `create table shop.customers (` ... `shop.reviews (` |
| Zone "postgres-oltp, schema shop" | `connect/shop-connector.json:9,15` | `"database.hostname": "postgres-oltp"`, `"schema.include.list": "shop"` |
| Edge source to topic, label "Debezium shop-connector (WAL, pgoutput)" | `connect/shop-connector.json:3,4,12` | `"name": "shop-connector"`, `io.debezium.connector.postgresql.PostgresConnector`, `"plugin.name": "pgoutput"` |
| Which tables are captured | `connect/shop-connector.json:16` | `"table.include.list": "shop.customers,shop.sellers,...,shop.reviews"` |
| Topic names `oltp.shop.<table>` | `connect/shop-connector.json:11` plus `streaming/spark_jobs/settings.py:24`, `streaming/spark_jobs/bronze_cdc_ingest.py:1` | `"topic.prefix": "oltp"`; `bronze_topic_pattern: str = r"oltp\.shop\..*"`; `Kafka `oltp.shop.*``. The pattern is prefix + schema + table. Per-table names are derived, not read from a broker (see Gaps). |
| Edge topic to bronze, label "spark-bronze stream, bronze_cdc_ingest, subscribePattern oltp.shop.*" | `streaming/spark_jobs/bronze_cdc_ingest.py:19,129` | `QUERY_NAME = "bronze_cdc_ingest"`, `.option("subscribePattern", settings.bronze_topic_pattern)` |
| Bronze node `cdc_events`, one append-only table, partitioned by source_table, days(ingest_ts) | `streaming/spark_jobs/bronze_cdc_ingest.py:1,18,64` | `Kafka ... -> lake.bronze.cdc_events, append-only`; `partitioned by (source_table, days(ingest_ts))` |
| Bronze zone "catalog lake, schema bronze" | `streaming/spark_jobs/bronze_cdc_ingest.py:18,123` | `TABLE = f"{CATALOG}.bronze.cdc_events"`; `create namespace if not exists {CATALOG}.bronze` (catalog name `lake` per `dbt/profiles.yml:11` `database: lake` and `silver_upsert.py:1`) |
| Edge bronze to silver, label "silver_upsert, MERGE per table (AvailableNow)" | `streaming/spark_jobs/silver_upsert.py:1,3` | ``one MERGE per table per micro-batch``; ``Runs with `Trigger.AvailableNow` `` |
| 7 silver tables | `contracts/silver/{customers,sellers,products,orders,order_items,payments,reviews}.json`; `dbt/models/staging/_sources.yml:13-25` | `x-source-table`; sources `orders`, `order_items`, `payments`, `reviews`, `customers`, `sellers`, `products` |
| Silver zone "catalog lake, schema silver" | `dbt/models/staging/_sources.yml:7-8`; `silver_upsert.py:1` | `database: lake`, `schema: silver` |
| Node `silver.quarantine`, edge "rejected events" | `streaming/spark_jobs/silver_upsert.py:8,26,58` | ``Events silver cannot type go to `silver.quarantine` with a reason``; `QUARANTINE = f"{SILVER}.quarantine"` |
| Edge silver to staging, label "dbt on Trino, source('silver', ...)" | `dbt/models/staging/stg_orders.sql:12`; `ARCHITECTURE.md:95` | `from {{ source('silver', 'orders') }}`; `dbt on Trino builds stg_* views, int_* models and marts` |
| Gold zone "catalog lake, schema gold" | `dbt/profiles.yml:11-12` | `database: lake`, `schema: gold` |
| Staging layer = views; intermediate = views; marts = tables | `dbt/dbt_project.yml:21-26` | `staging: +materialized: view`, `intermediate: +materialized: view`, `marts: +materialized: table` |
| 7 staging models, one per silver table | `dbt/models/staging/stg_{customers,sellers,products,orders,order_items,payments,reviews}.sql` | `from {{ source('silver', '<table>') }}` (`stg_customers.sql:9`, `stg_sellers.sql:8`, `stg_products.sql:14`, `stg_orders.sql:12`, `stg_order_items.sql:11`, `stg_payments.sql:9`, `stg_reviews.sql:11`) |
| stg_orders, stg_customers, stg_order_items, stg_payments to int_orders_enriched | `dbt/models/intermediate/int_orders_enriched.sql:16,26,39,49` | `from {{ ref('stg_orders') }}` etc. |
| int_orders_enriched to fct_orders | `dbt/models/marts/fct_orders.sql:41` | `from {{ ref('int_orders_enriched') }}` |
| stg_orders, stg_customers to dim_customers | `dbt/models/marts/dim_customers.sql:10,21` | `from {{ ref('stg_orders') }}`, `from {{ ref('stg_customers') }}` |
| stg_products and seed category_translation to dim_products | `dbt/models/marts/dim_products.sql:14,15`; `dbt/seeds/category_translation.csv` | `from {{ ref('stg_products') }} as p`, `left join {{ ref('category_translation') }} as t` |
| stg_sellers to dim_sellers | `dbt/models/marts/dim_sellers.sql:6` | `from {{ ref('stg_sellers') }}` |
| stg_order_items, fct_orders, dim_products, dim_sellers to fct_order_items | `dbt/models/marts/fct_order_items.sql:19-22` | `from {{ ref('stg_order_items') }} as i left join {{ ref('fct_orders') }} ...` |
| fct_orders, fct_order_items to int_daily_sales | `dbt/models/intermediate/int_daily_sales.sql:15,25` | `from {{ ref('fct_orders') }}`, `from {{ ref('fct_order_items') }}` |
| int_daily_sales to mart_daily_sales | `dbt/models/marts/mart_daily_sales.sql:22` | `from {{ ref('int_daily_sales') }} as d` |
| Dashed edge fct_orders to mart_daily_sales, "incremental watermark" | `dbt/models/marts/mart_daily_sales.sql:2,29-33` | `-- depends_on: {{ ref('fct_orders') }}`; `where o.updated_at > (select coalesce(max(t.source_updated_at), ...` |
| mart_daily_sales holds GMV, incremental | `dbt/models/marts/_marts.yml:40-41`; `mart_daily_sales.sql:5` | `- name: gmv` / `description: "{{ doc('gmv') }}"`; `materialized='incremental'` |
| fct_orders to mart_delivery_sla | `dbt/models/marts/mart_delivery_sla.sql:12` | `from {{ ref('fct_orders') }}` |
| fct_orders, fct_order_items, stg_reviews to mart_seller_performance | `dbt/models/marts/mart_seller_performance.sql:12,21,28` | `from {{ ref('fct_orders') }}`, `ref('fct_order_items')`, `ref('stg_reviews')` |
| Consumers: Superset dashboard `marketplace_superset` and Grafana dashboard `marketplace_grafana` (`_exposures.yml:39-47`, depends on fct_order_items, fct_orders, mart_daily_sales). Superset depends on fct_order_items, fct_orders, mart_daily_sales, mart_delivery_sla | `dbt/models/marts/_exposures.yml:2,34-38` | `name: marketplace_superset`; `depends_on: - ref('fct_order_items') ...` |
| Edge label "Trino, lake_ro" | `dbt/models/marts/_exposures.yml:12`; `ARCHITECTURE.md:43` | `read through the lake_ro catalog`; `Trino user superset, lake_ro (profile bi)` |

Layer colours and the dashed or thick borders are drawing conventions, listed in the legend.

## Diagram 2: `lineage.d2` (column lineage, GMV from `order_items.price`)

The metric lives in `mart_daily_sales.gmv` (`dbt/models/marts/_marts.yml:40-41`), computed in
`int_daily_sales`.

| Hop and label | Source | Quote |
|---|---|---|
| 1. Postgres type `numeric(10, 2) not null` | `oltp/migrations/001_schema.sql:57` | `price numeric(10, 2) not null,` |
| 2. Debezium serializes it as a JSON number (double) | `connect/shop-connector.json:21,25,26`; `DECISIONS.md:281,288-289` | `"decimal.handling.mode": "double"`; `"value.converter.schemas.enable": "false"`; ``Alternatives for decimals on the wire: `precise` (base64 bytes ...) or `string`; `double` stays`` |
| 2. Wire type of price is "number" in the silver contract | `contracts/silver/order_items.json:15` | `"price": {"type": "number", "x-silver-type": "decimal(10,2)"}` |
| 3. Bronze keeps the row as JSON text, no typing | `streaming/spark_jobs/bronze_cdc_ingest.py:3-5,31,59` | `keeps `before` and `after` as JSON text. Typing happens in silver`; `StructField("after", StringType())`; `after string,` |
| 4. Silver picks the image: delete reads `before` | `streaming/spark_jobs/silver_upsert.py:84` | `payload = F.when(F.col("op") == "d", F.col("before")).otherwise(F.col("after"))` |
| 4. Parse with wire schema, "number" is Double | `streaming/spark_jobs/silver_upsert.py:86`; `streaming/spark_jobs/contracts.py:19-23,43-44` | `F.from_json(payload, contract.wire_schema)`; `"number": DoubleType()` |
| 4. Cast to decimal(10,2), overflow becomes null | `streaming/spark_jobs/contracts.py:70-71` | `# try_cast: an out-of-range number becomes null ...` `F.expr(f"try_cast({field} as {silver_type})")` |
| 4. Null after typing means quarantine `type_mismatch`, only when op is not 'd' (the lineage text says so) | `streaming/spark_jobs/silver_upsert.py:120`; `silver_upsert.py:8` | `.when((F.col("op") != "d") & mismatch, "type_mismatch")` |
| 4. Soft delete flag | `streaming/spark_jobs/silver_upsert.py:7,95,163-164` | `(F.col("op") == "d").alias("_is_deleted")`; `when matched and s._is_deleted and {newer} then update set t._is_deleted = true, ...` |
| 4. Silver column type | `contracts/silver/order_items.json:15` | `"x-silver-type": "decimal(10,2)"` |
| 5. stg_order_items | `dbt/models/staging/stg_order_items.sql:7,9,11` | `price,` `_is_deleted as is_deleted` `from {{ source('silver', 'order_items') }}` |
| 6. fct_order_items passes price through, joins order status | `dbt/models/marts/fct_order_items.sql:10,12,13,14,19-20` | `i.price,` `i.is_deleted,` `o.order_status,` `left join {{ ref('fct_orders') }} as o on i.order_id = o.order_id` |
| 6. fct_orders holds live orders only | `dbt/models/marts/fct_orders.sql:1`; `dbt/models/intermediate/int_orders_enriched.sql:16-17` | `Grain: order_id, live orders of silver`; `from {{ ref('stg_orders') }} where not is_deleted` |
| 6. Deleted items stay in fct_order_items (ADR-009) | `dbt/models/marts/fct_order_items.sql:1` | `Deleted items stay with is_deleted: canceled GMV counts them (ADR-009)` |
| 7. GMV expression | `dbt/models/intermediate/int_daily_sales.sql:59-64` | `sum(case when not i.is_deleted and o.order_status not in ('canceled', 'unavailable') then i.price end) as gmv` |
| 7. Grain and zero fill | `dbt/models/intermediate/int_daily_sales.sql:1,74,84` | `Grain: purchase_date, seller_state`; `group by o.purchase_date, i.seller_state`; `coalesce(i.gmv, 0) as gmv` |
| 7. Comment on the rule | `dbt/models/intermediate/int_daily_sales.sql:50-51` | `GMV: live items of orders that are neither canceled nor unavailable.` |
| 8. mart_daily_sales passes gmv through, incremental | `dbt/models/marts/mart_daily_sales.sql:5-8,19,22` | `incremental_strategy='delete+insert'`, `unique_key='purchase_date'`; `d.gmv,` |
| 9. Final definition | `dbt/models/docs.md:8-11` | ``GMV: the sum of `price` over live (not deleted) items of orders whose status is neither `canceled` nor `unavailable`. Freight is a separate metric`` |
| 9. Column doc points to the same block | `dbt/models/marts/_marts.yml:40-41` | `description: "{{ doc('gmv') }}"` |
| Note: gmv also in mart_seller_performance | `dbt/models/marts/mart_seller_performance.sql:44,53,86` | `seller_gmv as (` ... `coalesce(g.gmv, 0) as gmv,` |
| 9. Consumer | `dbt/models/marts/_exposures.yml:34-38` | `depends_on: ... ref('mart_daily_sales')` |
| Arrow labels in diagram 2 | same as the diagram 1 rows for Debezium, bronze stream, silver_upsert and dbt on Trino | |

Where the type changes: numeric(10,2) to double on the wire (hop 2), double back to decimal(10,2)
in silver (hop 4). The repo states the reason: row fingerprints match at two decimals
(`DECISIONS.md:292-293`).

## Gaps

- Topic names are derived from `topic.prefix` + schema + table, plus the bronze pattern. No broker
  was queried, so the exact live topic list (heartbeat topic, signal topics) is not shown.
- The second Kafka reader `orders_per_minute` (`silver.orders_per_minute`, `ARCHITECTURE.md:91-94`)
  is left out: it is a side job, not on the path to gold.
- Skipped on the lineage path, as noted on the diagram: join to `dim_sellers` for `seller_state`
  (`fct_order_items.sql:22`), `purchase_date` cast (`fct_orders.sql:20`), the incremental date filter
  of `mart_daily_sales` (`mart_daily_sales.sql:23-35`), the int_daily_sales order-state CTEs.
- Result types after `sum` in Trino (precision of the sum) are not stated in the repo; the diagram
  says "sum over decimal(10,2) values" and does not name a precision.
- Silver contract parsing at `contracts.py:80` (wire type check) and the quarantine reasons other
  than `type_mismatch` are not drawn.
- The flow diagram shows one label per hop on one edge; the label applies to every edge of that hop.

## Render

Run from this folder. D2 v0.9.0 with the bundled ELK layout.

```
d2 --layout=elk flow.d2 flow.svg
d2 --layout=elk lineage.d2 lineage.svg
d2 --layout=elk --scale 0.362 flow.d2 flow.png
d2 --layout=elk --scale 0.374 lineage.d2 lineage.png
```

The natural size is about 5300 to 5500 px wide; the scales bring the PNGs to about 2000 px wide
(flow 2000 x 3910, lineage 2000 x 2904). The layout engine is also set in each `.d2` file.

Measured with `/usr/bin/time -f "%e s, %M KB"` on the author's machine (WSL2):

| Command | Time | Peak memory |
|---|---|---|
| flow SVG | 0.12 s | 41448 KB |
| lineage SVG | 0.10 s | 40108 KB |
| flow PNG | 0.19 s | 54632 KB |
| lineage PNG | 0.19 s | 51304 KB |
