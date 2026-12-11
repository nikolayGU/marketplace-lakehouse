# Facts behind the medallion data flow diagram (d05)

Every node, edge label and legend entry in `model.d2` maps to a file and line of the repository
(paths relative to the repository root). The facts come from reading the repository only.

## Table level flow

| Diagram element | Source | Quote |
|---|---|---|
| 7 source tables: customers, sellers, products, orders, order_items, payments, reviews | `oltp/migrations/001_schema.sql:7,15,22,34,51,62,76` | `create table shop.customers (` ... `shop.reviews (` |
| Zone "postgres-oltp, schema shop" | `connect/shop-connector.json:6,15` | `"database.hostname": "postgres-oltp"`, `"schema.include.list": "shop"` |
| Edge source to topic, label "Debezium shop-connector (WAL, pgoutput)" | `connect/shop-connector.json:2,4,12` | `"name": "shop-connector"`, `io.debezium.connector.postgresql.PostgresConnector`, `"plugin.name": "pgoutput"` |
| Which tables are captured | `connect/shop-connector.json:16` | `"table.include.list": "shop.customers,shop.sellers,...,shop.reviews"` |
| Topic names `oltp.shop.<table>` | `connect/shop-connector.json:11` plus `streaming/spark_jobs/settings.py:24`, `streaming/spark_jobs/bronze_cdc_ingest.py:1` | `"topic.prefix": "oltp"`; `bronze_topic_pattern: str = r"oltp\.shop\..*"`; `Kafka `oltp.shop.*``. The pattern is prefix + schema + table. Per-table names are derived, not read from a broker (see Gaps). |
| Edge topic to bronze, label "spark-bronze stream, bronze_cdc_ingest, subscribePattern oltp.shop.*" | `streaming/spark_jobs/bronze_cdc_ingest.py:19,129` | `QUERY_NAME = "bronze_cdc_ingest"`, `.option("subscribePattern", settings.bronze_topic_pattern)` |
| Bronze node `cdc_events`, one append-only table, partitioned by source_table, days(ingest_ts) | `streaming/spark_jobs/bronze_cdc_ingest.py:1,18,64` | `Kafka ... -> lake.bronze.cdc_events, append-only`; `partitioned by (source_table, days(ingest_ts))` |
| Bronze zone "catalog lake, schema bronze" | `streaming/spark_jobs/bronze_cdc_ingest.py:18,123` | `TABLE = f"{CATALOG}.bronze.cdc_events"`; `create namespace if not exists {CATALOG}.bronze` (catalog name `lake` per `dbt/profiles.yml:11` `database: lake` and `streaming/spark_jobs/silver_upsert.py:1`) |
| Edge bronze to silver, label "silver_upsert, MERGE per table (AvailableNow)" | `streaming/spark_jobs/silver_upsert.py:1,3` | ``one MERGE per table per micro-batch``; ``Runs with `Trigger.AvailableNow` `` |
| 7 silver tables | `contracts/silver/{customers,sellers,products,orders,order_items,payments,reviews}.json`; `dbt/models/staging/_sources.yml:13-25` | `x-source-table`; sources `orders`, `order_items`, `payments`, `reviews`, `customers`, `sellers`, `products` |
| Silver zone "catalog lake, schema silver" | `dbt/models/staging/_sources.yml:7-8`; `streaming/spark_jobs/silver_upsert.py:1` | `database: lake`, `schema: silver` |
| Node `silver.quarantine`, edge "rejected events" | `streaming/spark_jobs/silver_upsert.py:8,26,58` | ``Events silver cannot type go to `silver.quarantine` with a reason``; `QUARANTINE = f"{SILVER}.quarantine"` |
| Edge silver to staging, label "dbt on Trino, source('silver', ...)" | `dbt/models/staging/stg_orders.sql:12`; `ARCHITECTURE.md:96` | `from {{ source('silver', 'orders') }}`; `dbt on Trino builds stg_* views, int_* models and marts` |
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
| Consumer `marketplace_superset` (Superset dashboard), reads fct_order_items, fct_orders, mart_daily_sales, mart_delivery_sla | `dbt/models/marts/_exposures.yml:4,34-38` | `name: marketplace_superset`; `depends_on:` with `ref('fct_order_items')`, `ref('fct_orders')`, `ref('mart_daily_sales')`, `ref('mart_delivery_sla')` |
| Consumer `marketplace_grafana` (Grafana dashboard), reads fct_order_items, fct_orders, mart_daily_sales | `dbt/models/marts/_exposures.yml:39,47-50` | `name: marketplace_grafana`; `depends_on:` with `ref('fct_order_items')`, `ref('fct_orders')`, `ref('mart_daily_sales')` |
| Edge label "Trino, lake_ro" (shown once, applies to every edge into the consumers) | `dbt/models/marts/_exposures.yml:12`; `ARCHITECTURE.md:43` | `read through the lake_ro catalog`; `Trino user superset, lake_ro (profile bi)` |

Layer colors, the dashed and thick borders and the legend are drawing conventions. The legend entry
"arrow label = who moves the data (shown once per hop)" describes the layout: one label per hop sits
on one edge and applies to every edge of that hop.

## Gaps

- Topic names are derived from `topic.prefix` plus schema plus table and from the bronze pattern.
  The exact live topic list (heartbeat and signal topics) is not shown.
- The second Kafka reader `orders_per_minute` (`silver.orders_per_minute`, `ARCHITECTURE.md:92-95`)
  is left out: it is a side job, not on the path to gold. It is drawn in d02.
- Edges from gold models to the two dashboards follow the `depends_on` lists of the exposures; the
  dashboards read through the `lake_ro` catalog, not through dbt.
- The quarantine edge shows the rejection path only; the quarantine reasons are not listed.

## Layout

Top to bottom, one zone per layer. Zone labels sit outside the zone border (top left) so that edges
entering a zone do not cross them; the Gold label sits below the zone, at the right, where no edge
passes. Node text is enlarged to 26 px so the table names read at 2400 px width. The Bronze, Silver
and Consumers labels are still touched by one or two edges because the edges enter at the zone
border near the label.

## Render

Run from this directory with `d2` v0.9.0 on PATH.

```bash
d2 enterprise.d2 enterprise.svg
d2 --scale 0.3 enterprise.d2 enterprise.png   # preview, about 1700 x 3100 px
d2 --scale 0.3 dark.d2 dark.png               # Telegram variant
```
