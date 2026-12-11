# Lineage

Where a number comes from: the table flow through bronze, silver and gold, and the column path of GMV from `order_items.price`. Audience: analysts and data engineers.

## Data flow (D05)

[![D05, data flow by layer](../diagrams/d05-data-flow/enterprise.svg)](../diagrams/d05-data-flow/enterprise.svg)

Evidence for every node and edge: [facts of D05](../diagrams/d05-data-flow/facts.md).

Read it top to bottom, one zone per layer: Postgres tables, Kafka topics, bronze (`cdc_events`, one append-only table), the seven silver tables, dbt staging views, intermediate views and marts, then the two dashboards. The label on an arrow names who moves the data and is shown once per hop. A dashed edge is the incremental watermark of `mart_daily_sales` (Incremental watermark in the [glossary](../start/glossary.md#оркестрация-и-аналитика)): the mart rebuilds only the dates that hold an order of `fct_orders` updated after `max(source_updated_at)` (`dbt/models/marts/mart_daily_sales.sql:31` (`max`)). It is not the Spark watermark of the [glossary](../start/glossary.md). Dashboard edges follow the `depends_on` of the dbt exposures ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)). Background: [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow).

## GMV column lineage (D06)

[![D06, column lineage of GMV](../diagrams/d06-lineage-gmv/enterprise.svg)](../diagrams/d06-lineage-gmv/enterprise.svg)

Evidence for every hop: [facts of D06](../diagrams/d06-lineage-gmv/facts.md).

Nine hops in one chain. Each hop shows the column type and the exact text applied. The type changes twice: `numeric(10,2)` becomes a JSON number on the wire, and silver casts it back to `decimal(10,2)`.

### GMV step by step

1. Source: `price` in `shop.order_items`, [`oltp/migrations/001_schema.sql`](../../../oltp/migrations/001_schema.sql).
2. Debezium serializes it as a JSON number: [`connect/shop-connector.json`](../../../connect/shop-connector.json).
3. Bronze keeps the row as JSON text: [`bronze_cdc_ingest.py`](../../../streaming/spark_jobs/bronze_cdc_ingest.py).
4. Silver types it as `decimal(10,2)`, reading `before` for a delete: [`silver_upsert.py`](../../../streaming/spark_jobs/silver_upsert.py), contract [`order_items.json`](../../../contracts/silver/order_items.json).
5. Staging view: [`stg_order_items.sql`](../../../dbt/models/staging/stg_order_items.sql).
6. Gold fact: [`fct_order_items.sql`](../../../dbt/models/marts/fct_order_items.sql) passes `price` and `is_deleted` through and joins `order_status` from [`fct_orders.sql`](../../../dbt/models/marts/fct_orders.sql), which holds live orders only. The carried status is read by the Grafana panel "GMV by category, top 10" ([`marketplace.json`](../../../observability/grafana/dashboards/marketplace.json)) and by the metric `gmv` of the Superset dataset `fct_order_items` ([`fct_order_items.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:26` (`gmv`)), not by step 7. Deleted items stay in `fct_order_items`.
7. Aggregation: [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) sums `price` over live items of orders that are neither canceled nor unavailable, per purchase date and seller state. The status for the filter comes straight from `fct_orders`, joined to `fct_order_items` by `order_id`.
8. Mart: [`mart_daily_sales.sql`](../../../dbt/models/marts/mart_daily_sales.sql), column `gmv`.
9. Definition: block `gmv` in [`dbt/models/docs.md`](../../../dbt/models/docs.md); `mart_seller_performance.gmv` is a separate computation with the same filter ([`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql)).

### Who reads it

Grafana reads `mart_daily_sales.gmv` for the per-day panels, and its panel "GMV by category, top 10" sums `price` over `fct_order_items` with `NOT is_deleted` and the same status filter (both in [`marketplace.json`](../../../observability/grafana/dashboards/marketplace.json), the category panel, `observability/grafana/dashboards/marketplace.json:133` (`is_deleted`)). Superset does not: its 13 charts use the datasets `fct_orders`, `fct_order_items` and `mart_delivery_sla`, and it has two GMV metrics: on `fct_orders`, as `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:26-33` (`gmv`)), for the KPI and the chart by month, and on `fct_order_items` for the chart "Top 10 categories by GMV" (step 6). The dbt exposure `marketplace_superset` still lists `mart_daily_sales` in `depends_on` ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), but no Superset chart uses that dataset. So the exposure over-declares, and the Superset GMV metrics follow the same rule, one of them from a different model.

## Purchase date and on-time rate (D07)

[![D07, column lineage of the purchase date and the on-time rate](../diagrams/d07-lineage-date/enterprise.svg)](../diagrams/d07-lineage-date/enterprise.svg)

[Facts behind the diagram](../diagrams/d07-lineage-date/facts.md).

D07 follows `order_purchase_timestamp` from the shifted source column to `purchase_date` in `fct_orders`, and from there to `mart_delivery_sla.on_time_rate`. The readers differ: the Superset chart `on_time_by_month` reads `mart_delivery_sla`, while `kpi_on_time` and the Grafana panel "Delivery SLA by state" read `fct_orders`. The date is business time; `_updated_at` is processing time and is a separate column. On this path `is_delivered` is the only order status filter, so a non-delivered order is in neither part of the ratio; the statuses are in [Order states (D13)](../architecture/context.md#order-states-d13). The Superset metric `on_time_rate` has two definitions, one per dataset (see [Gaps in the D07 facts](../diagrams/d07-lineage-date/facts.md#gaps)).

## Full graph

The complete dbt graph and the full column lineage are built by the manual `./build.sh dbt` against Trino; the regular build only copies the ready files: [dbt docs and column lineage](../reference/dbt-docs.md). Column names and descriptions per table: [column dictionary](../reference/columns.md); it has no gold types. Read them in Trino: connect as in [Connect and query gold](../guides/query-gold.md), then run `describe fct_orders`; it lists each column with its type (read on 2026-12-08, the first row is `"order_id","varchar"`).

## Status

Implemented: every hop is code. Measured: `dbt build` of 2026-11-20, 0 errors, 4 warnings ([evidence, Status](../../../docs/evidence.md#status)); silver equals the source on 7 of 7 tables, `make reconcile`, 2026-10-29 (same table). Silver equality is the effectively-once claim of this project, a final state of silver, not an end-to-end transaction ([ARCHITECTURE](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Sources

- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/README.md](../../../dbt/README.md)
- [Facts of D05](../diagrams/d05-data-flow/facts.md) and [facts of D06](../diagrams/d06-lineage-gmv/facts.md): every node and hop with file and line
