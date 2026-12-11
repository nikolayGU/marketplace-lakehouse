# Business metrics

Where GMV, AOV, on-time rate and the other metrics live and how each is computed, including filters for cancellations and soft deletes. Audience: analysts and business analysts.

The definitions are in one file, [`dbt/models/docs.md`](../../../dbt/models/docs.md), as dbt doc blocks (`{% docs <name> %}`). Doc blocks have no page anchors, so the table names the block. This page does not copy the wording: open the file and search for the block name.

| Metric | Model and column | Definition (block in `dbt/models/docs.md`) | Lineage |
|---|---|---|---|
| GMV | `mart_daily_sales.gmv` (read by Grafana); the state in this mart is the seller state (`dbt/models/marts/mart_daily_sales.sql:14` (`seller_state`)), and GMV by buyer state is counted on `fct_orders` (`dbt/models/marts/fct_orders.sql:8` (`customer_state`), the column of the dashboard filter Customer state, see [Dashboard, Periods](dashboard.md#periods)); also `mart_seller_performance.gmv`; Superset computes it on `fct_orders` and, for the category chart, on `fct_order_items` | [`gmv`](../../../dbt/models/docs.md) | [GMV path](lineage.md#gmv-step-by-step), [who reads it](lineage.md#who-reads-it) |
| Canceled GMV | `mart_daily_sales.canceled_gmv` | [`canceled_gmv`](../../../dbt/models/docs.md) | [GMV path](lineage.md#gmv-step-by-step), same model `int_daily_sales` |
| Orders | `mart_daily_sales.orders_count`, `mart_seller_performance.orders_count`; Superset metric `orders`, `COUNT(*)` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:34-40` (`orders`)) | [`orders`](../../../dbt/models/docs.md), scope: [`name_scopes`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Purchase date | `purchase_date` in `fct_orders`, `mart_daily_sales` | [`purchase_date`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| On-time rate | `mart_delivery_sla.on_time_rate`; also a Superset metric `on_time_rate` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:70` (`on_time_rate`)) | [`on_time_rate`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05), [purchase date and on-time rate](lineage.md#purchase-date-and-on-time-rate-d07) |
| Delivered orders | `mart_delivery_sla.delivered_orders`; also a Superset metric `delivered_orders` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:86` (`delivered_orders`)); the chart [`delivery_sla.yaml`](../../../docker/superset/dashboards/charts/delivery_sla.yaml) (`docker/superset/dashboards/charts/delivery_sla.yaml:12-16` (`delivered_orders`)) reads the metrics of this row and the next two | [`delivered_orders`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Average delivery days | `mart_delivery_sla.avg_delivery_days`; also a Superset metric `avg_delivery_days` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:102` (`avg_delivery_days`)) | [`avg_delivery_days`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Late orders, late rate | `mart_seller_performance.late_rate` (late orders counted in the model); also a Superset metric `late_orders` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:94` (`late_orders`)) | [`late_orders`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Cancellation rate | `mart_seller_performance.cancellation_rate`; also a Superset metric `cancellation_rate` on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:78` (`cancellation_rate`)); the dashboard tile and the monthly chart read it ([`kpi_cancellation_rate.yaml`](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml), `docker/superset/dashboards/charts/kpi_cancellation_rate.yaml:9` (`cancellation_rate`)) | [`cancellation_rate`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| Review score | `mart_seller_performance.avg_review_score` | [`review_score`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05) |
| AOV | not a gold column: a Superset metric on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:50` (`aov`)) | [`aov`](../../../dbt/models/docs.md) | [data flow](lineage.md#data-flow-d05), source `fct_orders` |
| Freight share | not a gold column: a Superset metric on the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:60` (`freight_share`)) | [`freight_share`](../../../dbt/models/docs.md) | same as AOV |

`mart_seller_performance` has one row per seller and month (`seller_id`, `purchase_month`; [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql)), so the mean of its rates is not the rate of the company. For the rate of the company count over `fct_orders`, the table the Superset metrics above use. The query below gives three different cancellation rates for the same period, 2026-04-01 to 2026-06-30. Run on 2026-12-08 at 11:04 UTC, read only, as the user `superset` in `lake_ro.gold`; example output, 2026-12-08 UTC (`fct_orders_rate`, `mean_of_seller_months`, `weighted_by_orders`):

```
select
  cast(1.0 * count_if(order_status = 'canceled') / nullif(count(*), 0) as decimal(8, 4)) as fct_orders_rate,
  (select cast(avg(cancellation_rate) as decimal(8, 4)) from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as mean_of_seller_months,
  (select cast(sum(cancellation_rate * orders_count) / sum(orders_count) as decimal(8, 4))
    from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as weighted_by_orders
from fct_orders
where purchase_date between date '2026-04-01' and date '2026-06-30'
```

```
"0.0039","0.0051","0.0016"
```

The first value, 0.39%, is the expression of the Superset metric `cancellation_rate` applied to `fct_orders`; the dashboard tile was not opened, so that it shows the same number is Not proven here. The second, 0.51%, is the plain mean over seller-month rows. The third, 0.16%, weights each row by `orders_count`. The weighted value is still below the first because the seller mart is built from items ([`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql), `dbt/models/marts/mart_seller_performance.sql:40-41` (`inner join`)): an order with no item row reaches no seller. In this quarter 43 of the 74 canceled orders have no item row, so the mart sees 31 of them, over 19243 seller-order rows instead of 18991 orders. Two more queries show it, run on 2026-12-08 at 11:27 UTC, read only, as the user `superset` in `lake_ro.gold`; the columns are the orders of the quarter, the canceled ones, the canceled ones without an item row, all orders without an item row, and the sum of `orders_count` of the mart; then the canceled orders the mart sees and its seller-order rows:

```
select count(*) as orders,
  count_if(o.order_status = 'canceled') as canceled,
  count_if(o.order_status = 'canceled' and not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as canceled_without_item_rows,
  count_if(not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as orders_without_item_rows,
  (select sum(orders_count) from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as sum_orders_count
from fct_orders o
where purchase_date between date '2026-04-01' and date '2026-06-30'
```

```
"18991","74","43","74","19243"
```

```
select sum(round(cancellation_rate * orders_count)) as canceled_in_mart, sum(orders_count) as seller_orders
from mart_seller_performance
where purchase_month between date '2026-04-01' and date '2026-06-30'
```

```
"31.0","19243"
```

More traps of this kind: [Caveats](caveats.md).

AOV and freight share are computed in Superset, as metrics of the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:50-69` (`freight_share`)). Their definitions are in `dbt/models/docs.md`, and the dbt exposure `marketplace_superset` lists the doc blocks in its description ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), but no gold model computes them, so there is no gold column to trace. Superset also computes its own GMV, on `fct_orders` and on `fct_order_items`, with the same status filter as the mart.

Several of these metrics depend on `order_status` (GMV, on-time rate, delivered orders); the eight statuses and the transitions observed in the replayed part of the history are in [Order states (D13)](../architecture/context.md#order-states-d13).

Same column name, different scope: `orders_count` and `items_count` mean different things in different marts. Read the `name_scopes` block before summing across rows.

## Filters

Cancellations and deleted items are cut off by one expression, `not i.is_deleted and o.order_status not in ('canceled', 'unavailable')`, in [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) and, for sellers, in [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql). Deleted orders, customers and payments are dropped earlier, in [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql) (`where not is_deleted`): `fct_orders` holds live orders only and has no `is_deleted` column. Deleted items stay in `fct_order_items` with `is_deleted`, so write `not is_deleted` in your own query on that table. Cut off cancellations in your own query yourself, in both tables: `order_status not in ('canceled', 'unavailable')`. In `fct_order_items` the status is carried from `fct_orders`, so write both filters there. In `fct_orders` the column `items_value` already leaves deleted items out, so only the status filter is needed, as in the Superset metric on that dataset ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:29` (`items_value`)). Canceled GMV counts every item of `canceled` orders, deleted ones included; `unavailable` orders are in neither GMV nor canceled GMV.

## Need a new metric or column

Write the request in words first, before any SQL. Say:

- the definition in one or two sentences; for a rate, the numerator and the denominator;
- the grain: per order, per item, per day, per seller and month;
- the filters: which `order_status` values count, and whether canceled, `unavailable` and soft-deleted rows stay in ([Filters](metrics.md#filters));
- the date the metric follows, by default the purchase date (`purchase_date`);
- the source columns, taken from the [column dictionary](../reference/columns.md); if a column is missing, say so;
- where it will be used: a dashboard chart, a report, a one-off question;
- how to check the finished metric: the expected value for a known period, or a sample of orders with the answer worked out by hand.

The channel for the request (a ticket, a mail, a form) is set by your company. Give the request to the owner of the data, who agrees what a metric means, and to the owner of the data platform, who approves anything written to the stand or to gold ([Change process](../guides/change-process.md#what-writes-data-and-who-approves)). These are roles, not names: your company puts its own people in them. The engineer then follows [Add a dbt model, metric or gold column](../guides/add-dbt-model.md): a doc block, the model, the YAML with tests and, if a dashboard needs it, a Superset metric.

## Status

Implemented: every row above exists in code. Verified: dbt tests and `assert_mart_daily_sales_matches_full_recompute` ([`dbt/tests/`](../../../dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql)). Measured: `dbt build` of 2026-11-20, 0 errors, 4 warnings ([evidence, Status](../../../docs/evidence.md#status)). Not proven: the gold step is not covered by the clean-clone smoke run ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)).

The columns themselves are in the [column dictionary](../reference/columns.md). Next click: [lineage](lineage.md).

## Sources

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/README.md](../../../dbt/README.md)
- [README, Business layer](../../../README.md#business-layer)
