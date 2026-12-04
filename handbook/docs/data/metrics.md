# Business metrics

Where GMV, AOV, on-time rate and the other metrics live and how each is computed, including filters for cancellations and soft deletes. Audience: analysts and business analysts.

The definitions are in one file, [`dbt/models/docs.md`](../../../dbt/models/docs.md), as dbt doc blocks (`{% docs <name> %}`). Doc blocks have no page anchors, so the table names the block. This page does not copy the wording: open the file and search for the block name.

| Metric | Model and column | Definition (block in `dbt/models/docs.md`) | Lineage |
|---|---|---|---|
| GMV | `mart_daily_sales.gmv` (read by Grafana); also `mart_seller_performance.gmv`; Superset computes it on `fct_orders` and, for the category chart, on `fct_order_items` | [`gmv`](../../../dbt/models/docs.md) | [GMV path](lineage.md#gmv-step-by-step), [who reads it](lineage.md#who-reads-it) |
| Canceled GMV | `mart_daily_sales.canceled_gmv` | [`canceled_gmv`](../../../dbt/models/docs.md) | [GMV path](lineage.md#gmv-step-by-step), same model `int_daily_sales` |
| Orders | `mart_daily_sales.orders_count`, `mart_seller_performance.orders_count`; Superset metric `orders`, `COUNT(*)` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), lines 34 to 40) | [`orders`](../../../dbt/models/docs.md), scope: [`name_scopes`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Purchase date | `purchase_date` in `fct_orders`, `mart_daily_sales` | [`purchase_date`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| On-time rate | `mart_delivery_sla.on_time_rate`; also a Superset metric `on_time_rate` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), line 70) | [`on_time_rate`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05), [purchase date and on-time rate](lineage.md#purchase-date-and-on-time-rate-d07) |
| Delivered orders | `mart_delivery_sla.delivered_orders` | [`delivered_orders`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Average delivery days | `mart_delivery_sla.avg_delivery_days` | [`avg_delivery_days`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Late orders, late rate | `mart_seller_performance.late_rate` (late orders counted in the model) | [`late_orders`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Cancellation rate | `mart_seller_performance.cancellation_rate` | [`cancellation_rate`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Review score | `mart_seller_performance.avg_review_score` | [`review_score`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| AOV | not a gold column: a Superset metric on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), line 50) | [`aov`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05), source `fct_orders` |
| Freight share | not a gold column: a Superset metric on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), line 60) | [`freight_share`](../../../dbt/models/docs.md) | same as AOV |

AOV and freight share are computed in Superset, as metrics of the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), lines 50 to 69). Their definitions are in `dbt/models/docs.md`, and the dbt exposure `marketplace_superset` lists the doc blocks in its description ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), but no gold model computes them, so there is no gold column to trace. Superset also computes its own GMV, on `fct_orders` and on `fct_order_items`, with the same status filter as the mart.

Several of these metrics depend on `order_status` (GMV, on-time rate, delivered orders); the eight statuses and the transitions observed in the replayed part of the history are in [Order states (D13)](../architecture/context.md#order-states-d13).

Same column name, different scope: `orders_count` and `items_count` mean different things in different marts. Read the `name_scopes` block before summing across rows.

## Filters

Cancellations and deleted items are cut off by one expression, `not i.is_deleted and o.order_status not in ('canceled', 'unavailable')`, in [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) and, for sellers, in [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql). Deleted orders, customers and payments are dropped earlier, in [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql) (`where not is_deleted`): `fct_orders` holds live orders only and has no `is_deleted` column. Deleted items stay in `fct_order_items` with `is_deleted`, so write `not is_deleted` in your own query on that table. Cut off cancellations in your own query yourself, in both tables: `order_status not in ('canceled', 'unavailable')`. In `fct_order_items` the status is carried from `fct_orders`, so write both filters there. In `fct_orders` the column `items_value` already leaves deleted items out, so only the status filter is needed, as in the Superset metric on that dataset ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), line 29). Canceled GMV counts every item of `canceled` orders, deleted ones included; `unavailable` orders are in neither GMV nor canceled GMV.

## Status

Implemented: every row above exists in code. Verified: dbt tests and `assert_mart_daily_sales_matches_full_recompute` ([`dbt/tests/`](../../../dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql)). Measured: `dbt build` of 2026-11-20, 0 errors, 4 warnings ([evidence, Status](../../../docs/evidence.md#status)). Not proven: the gold step is not covered by the clean-clone smoke run ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)).

The columns themselves are in the [column dictionary](../reference/columns.md). Next click: [lineage](lineage.md).

## Sources

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/README.md](../../../dbt/README.md)
- [README, Business layer](../../../README.md#business-layer)
