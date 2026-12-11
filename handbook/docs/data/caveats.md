# Data caveats and why a number does not match

Known quirks of the gold data and the order of checks when your number differs from a dashboard or from the source. Audience: analysts, BI analysts and business analysts. Every count below comes from a query on the stand, listed with its output at the end of the page. Two figures come from the repository instead, and the text says so.

## Data boundaries

| Boundary | What it means for a number | Source |
|---|---|---|
| History range | Purchases run from 2024-08-09 to 2026-07-18, 96358 live orders ([Query 1](caveats.md#query-1-history-range)). The dates are shifted by a constant so that the last purchase of the full source history falls on the day of the initial load. The replay has not played all of it, so the data ends at 2026-07-18. The first months are nearly empty: 4 orders in 2024-08, none in 2024-10, 1 in 2024-11 ([Query 7](caveats.md#query-7-first-months)). The chart `GMV by month, R$` shows the months 2025-07 to 2026-06, and its line `1 year ago` shows the same months one year earlier (`docker/superset/dashboards/charts/daily_sales.yaml:49` (`1 year ago`)). For the points 2025-07 to 2025-12 that line shows the nearly empty months of 2024, so it is not a baseline there. For the points 2026-01 to 2026-06 it shows 2025: compare from 2026-01. See [Dashboard](dashboard.md#charts). | [`purchase_date` block](../../../dbt/models/docs.md) |
| Date shift | The dates are moved by one constant interval: `now()` at the load minus the last purchase of the source history (`oltp/replayer/load.py:225` (`max(order_purchase_timestamp)`)). It is constant for one load and different for each load. On this stand it is 2896 whole days, the field `shift_days` of the output of `make replay-status` (`oltp/replayer/__main__.py:40` (`shift_days`), read on 2026-12-11). Another stand has its own value; the same command shows it. | [Order process](../architecture/context.md#order-process-d12) |
| Bulk part and replayed part | 80% of the history was loaded at once with the final status of each order. The other 20% was replayed as real changes. Only the replayed part has status transitions. | [Order process](../architecture/context.md#order-process-d12), [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow) |
| Time without a time zone | Source timestamps are naive: Debezium sends epoch milliseconds of the naive value and no time zone is invented. In gold, `order_purchase_timestamp` has the type `timestamp(6)`. A zone is only on the processing-time columns, `updated_at` and `mart_daily_sales.source_updated_at` ([Query 6](caveats.md#query-6-column-types)). | [`contracts/README.md`](../../../contracts/README.md) |
| Dates of the marts | A date in a mart is a purchase date, never the time the row was processed. | [`purchase_date` block](../../../dbt/models/docs.md) |

## Known quirks

| What | How many | Why | What to do |
|---|---|---|---|
| `payment_value` is not items plus freight | 297 orders (neither canceled nor unavailable), more than 1000 fails the build | A quirk of the source data; the check only warns | Take revenue from items (GMV). Use `payment_value` for what was paid and expect these orders to differ. Test: [assert_payments_match_order_value](../../../dbt/tests/assert_payments_match_order_value.sql) |
| Delivered before the carrier got the order | 23 orders, more than 100 fails the build | A quirk of the source data | Drop them from any carrier-to-customer interval. Test: [assert_delivered_not_before_carrier](../../../dbt/tests/assert_delivered_not_before_carrier.sql) |
| Order without a live item | 793 orders: 751 never had an item, 42 lost all of them when canceled (42 is 793 minus 751) | Orders exist before and without items | All 793 count in `fct_orders` and in `dim_customers.orders_count` and add no GMV. The 751 without any item sit in the state `unknown` of `mart_daily_sales` ([Query 2](caveats.md#query-2-the-quirks)), are absent from `mart_seller_performance` and drop out of any join to `fct_order_items`. The 42 keep the states and sellers of their deleted items. See [`_core.yml`](../../../dbt/models/marts/_core.yml) |
| Order stuck in `shipped` | 2693 orders are in `shipped` now: 1522 bought from 2026-07-01, 280 bought from 2026-04-01 to 2026-06-30, 891 bought before 2026-04-01 ([Query 9](caveats.md#query-9-shipped-orders-by-purchase-date)) | The history of some orders ends on `shipped`: 154 orders on the path created, approved, shipped were measured on the replay schedule of the source on 2026-11-27 ([D13 facts](../diagrams/d13-order-states/facts.md)). Whether they are among the 2693 is not known. The month after the anchor is still in progress at the end of the data | They have no delivery date, so they are in neither the on-time nor the late part. In the latest month expect many orders not delivered yet, and compare months before the anchor. See [Order states](../architecture/context.md#order-states-d13) |
| Soft-deleted item | 53 items, all in `canceled` orders | A delete is a flag, not a removed row | `fct_order_items` keeps them with `is_deleted`: write `not is_deleted`. `fct_orders` has no such column, it holds live orders only. See [Filters](metrics.md#filters) |
| Delivered without a delivery date | 8 of 90856 `delivered` orders ([Query 2](caveats.md#query-2-the-quirks)) | A quirk of the source data | Counted as delivered and not on time, left out of the average delivery days, not counted as late. See [`on_time_rate`](../../../dbt/models/docs.md) |

## Counters with different scope

All four count orders, and their sums differ ([Query 3](caveats.md#query-3-orders-counted-four-ways)). The eight statuses are in [Query 8](caveats.md#query-8-orders-by-status). Read the [`name_scopes` block](../../../dbt/models/docs.md) before you add rows up.

| Column | Statuses counted | Counted per | Sum over the table |
|---|---|---|---|
| `fct_orders` rows | all eight, deleted orders left out | order | 96358 |
| `mart_daily_sales.orders_count` | all eight, `canceled` and `unavailable` too | purchase date and seller state, so an order with sellers in two states counts twice | 96849 |
| `mart_seller_performance.orders_count` | all eight, `canceled` and `unavailable` too; an order with no item is absent | seller and purchase month, deleted items included | 96894 |
| `dim_customers.orders_count` | all eight, `canceled` and `unavailable` too | person (`customer_unique_id`) | 96358 |
| `dim_customers.is_repeat` | `orders_count > 1`, so a canceled order makes a person repeat | person | 2883 repeat; 2802 if canceled and unavailable orders are left out ([Query 4](caveats.md#query-4-repeat-customers)) |

Where each counter is computed:

- [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql): `fct_orders` rows
- [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql): `mart_daily_sales.orders_count`
- [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql): `mart_seller_performance.orders_count`
- [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql): `dim_customers.orders_count`, `dim_customers.is_repeat`

None of these order counts leaves `canceled` and `unavailable` out. GMV does, and so do the measures with the same filter: `items_count` and `freight_value` of `mart_daily_sales` (in `fct_orders` they cover every status, see the [`name_scopes` block](../../../dbt/models/docs.md)) and the Superset metrics `paid_orders`, `aov`, `freight_share` and `in_transit_orders`, see [Filters](metrics.md#filters). `mart_seller_performance.orders_count` is also the denominator of `cancellation_rate`, so canceled orders sit on both sides of that ratio.

## When a number does not match

Check in this order. Stop at the first step that explains the gap.

1. Which dashboard: Superset or Grafana. Grafana has a dashboard `Marketplace` with the same name, and its panels count the whole history, with no Period filter, and take GMV from different tables. See [the Grafana dashboard with the same name](dashboard.md#the-grafana-dashboard-with-the-same-name). Then the period. Compare the same dates. A dashboard has its own period filter, see the [dashboard page](dashboard.md#periods). A mart date is a purchase date, and data ends at 2026-07-18.
2. Filters. A GMV filter is `not is_deleted and order_status not in ('canceled', 'unavailable')`, see [Filters](metrics.md#filters) and [Connect and query gold](../guides/query-gold.md). `fct_orders` has no `is_deleted` column; for a count of orders add only the status filter, if you want one.
3. Grain. A mart row is a group (seller state and date, seller and month, customer state and month), not an order. Sums of `orders_count` over states or sellers exceed the orders, see the table above. Count orders with `count(*)` on `fct_orders`. A rate in a mart row is the rate of that row: the mean of `cancellation_rate` over seller-month rows is not the rate of the company, see the three cancellation rates on [Business metrics](metrics.md).
4. Freshness. A chart can lag 300 s behind gold ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). The time of the last gold build is [Query 5](caveats.md#query-5-last-gold-build). How to run these reads: [Connect and query gold, How fresh is the data](../guides/query-gold.md).
5. Source against silver. If gold is right but the number from the source differs, an engineer runs `make reconcile` on the stand. An analyst passes the case to an engineer or to the owner of the data platform with the report below. The command compares the source with silver on seven tables, see [Reconciliation: source against silver](../../../docs/evidence.md#reconciliation-source-against-silver) and [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands).
6. A known quirk. Look the order up in [Known quirks](caveats.md#known-quirks).
7. Nothing above explains it. Ask the owner of the data when the question is what a metric means, and the owner of the data platform when the data differs. Who approves what: [Change process](../guides/change-process.md#what-writes-data-and-who-approves).

### What to write in a discrepancy report

Send these points to the owner of the data platform. Each one saves a question back.

- The dashboard and the chart or tile by name, and which tool: Superset or Grafana.
- The values of the filters Period and Customer state, or "none".
- The number you see and the time you looked at it.
- The number you expected and where it comes from: a report, a query, the source.
- The time of the last gold build, from [Query 5](caveats.md#query-5-last-gold-build).
- Which steps above you passed and what each gave.
- For a month from the cutoff on, say so: it can change, see [Can past months change](caveats.md#can-past-months-change).

## Can past months change

Only the months from the cutoff on, and only while the replay runs. The initial load inserted every order bought on or before the cutoff with its final status (`oltp/replayer/load.py:5` (`initial load`), `oltp/replayer/load.py:179` (`order_purchase_timestamp <= %s`)), and those orders are not in the replay schedule. So the months before the month of the cutoff do not change from the replay, and their open orders carry the final status of the source, they are not orders still on the way.

On this stand the cutoff is `2026-04-28 18:08:52.898404` (the field `cutoff` of `make replay-status`, `oltp/replayer/__main__.py:37` (`cutoff`), read on 2026-12-11; the date shift gives every time a fraction of a second, and the last of the 79553 orders of the initial load was bought at `2026-04-28 18:08:52.898`, so write the cutoff whole in a query), so the months from 2026-04 can move; 2026-04 holds both parts.

A new initial load of the stand changes all of this: the dates are shifted again and the cutoff moves with them. The replay writes status changes to orders bought after the cutoff, so a month that looked final can move. Three things move:

- GMV of a month falls when one of its orders is canceled, because GMV leaves out `canceled`.
- The on-time share of a month changes when a delivery arrives for an order that was `shipped`.
- The status counts change as orders move on.

Every gold build recreates `fct_orders` whole, because the marts are tables (`dbt/dbt_project.yml:26` (`+materialized: table`)). `mart_daily_sales` is incremental: it recomputes every purchase date that has an order changed since its last run, all seller states of that date at once (`dbt/models/marts/mart_daily_sales.sql:30` (`updated_at`)).

Two kinds of order can still move. The open orders after the cutoff, those in `created`, `approved`, `invoiced`, `processing` or `shipped` ([Query 10](caveats.md#query-10-open-orders-by-purchase-month), by month, and the split at the cutoff under it), can change status. The orders the replay has not inserted yet are not in the lake at all and will add to GMV and counts ([Query 11](caveats.md#query-11-orders-the-replay-has-not-inserted-yet)). On 2026-12-11 there are 4337 open orders: 2802 bought after the cutoff, which can still move, and 1535 bought on or before it, which keep the status of the source. 2555 of the 4337 were bought in 2026-07. 3083 customers have no order in silver yet: their orders are still to come, all bought after the clock of the replay (2026-07-18 06:02:03 on 2026-12-11), so 2026-07 will grow and the months after it will appear. The replay is not running now, so the data stands until it starts again.

## What gold does not have

Gold has eight tables ([Column dictionary](../reference/columns.md)). These are not in them.

| Missing | Where it is | Source |
|---|---|---|
| Payment type | silver `payments`, column `payment_type` (`credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined`); gold has only `payment_value` and `payment_installments_max` in `fct_orders` | [`payments.json`](../../../contracts/silver/payments.json) |
| Review text | silver `reviews`, columns `review_comment_title` and `review_comment_message`; gold has only the score, as `avg_review_score` per seller and month | [`reviews.json`](../../../contracts/silver/reviews.json) |
| Cohorts | no model; `dim_customers` has `first_order_ts` and `last_order_ts` to build one | [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql) |
| Product attributes in the marts | no `mart_*` table carries them; `dim_products` and `fct_order_items.product_category` do | [Column dictionary](../reference/columns.md) |

The user `superset` reads only `fct_*`, `dim_*` and `mart_*` of `lake_ro.gold`, and silver answers `Access Denied` ([evidence, Superset and local access](../../../docs/evidence.md#superset-and-local-access)). A new column or metric is a dbt change: [Add a dbt model, metric or gold column](../guides/add-dbt-model.md).

## Queries behind the numbers

Run on 2026-12-08, between 11:06 and 11:28 UTC (Query 10: 2026-12-11, 11:09 UTC; its split at the cutoff: 12:32 UTC; Query 11: 2026-12-11, 12:06 UTC, without `--user`, schema `silver`), as the Trino user `superset`, catalog `lake_ro`, schema `gold`, read only. Last gold build: Query 5.

### Query 1, history range

```
select min(purchase_date) as first_purchase, max(purchase_date) as last_purchase, count(*) as orders from fct_orders
```

```
"first_purchase","last_purchase","orders"
"2024-08-09","2026-07-18","96358"
```

### Query 2, the quirks

```
select
  (select count(*) from fct_orders where order_status not in ('canceled', 'unavailable') and abs(payment_value - (items_value + freight_value)) > 0.01) as payments_differ,
  (select count(*) from fct_orders where order_delivered_customer_date < order_delivered_carrier_date) as before_carrier,
  (select count(*) from fct_orders o where not exists (select 1 from fct_order_items i where i.order_id = o.order_id and not i.is_deleted)) as no_live_items,
  (select count(*) from fct_orders o where not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as never_had_item,
  (select sum(orders_count) from mart_daily_sales where seller_state = 'unknown') as unknown_state_orders,
  (select count(*) from fct_order_items where is_deleted) as deleted_items,
  (select count(*) from fct_order_items i join fct_orders o on o.order_id = i.order_id where i.is_deleted and o.order_status <> 'canceled') as deleted_not_canceled,
  (select count(*) from fct_orders where order_status = 'delivered') as delivered,
  (select count(*) from fct_orders where order_status = 'delivered' and order_delivered_customer_date is null) as delivered_no_date
```

```
"payments_differ","before_carrier","no_live_items","never_had_item","unknown_state_orders","deleted_items","deleted_not_canceled","delivered","delivered_no_date"
"297","23","793","751","751","53","0","90856","8"
```

The 42 orders with items that are all deleted are `no_live_items` minus `never_had_item`, 793 minus 751. Run on 2026-12-08, 11:28 UTC.

### Query 3, orders counted four ways

```
select 'fct_orders' as source, count(*) as orders from fct_orders
union all select 'mart_daily_sales', sum(orders_count) from mart_daily_sales
union all select 'mart_seller_performance', sum(orders_count) from mart_seller_performance
union all select 'dim_customers', sum(orders_count) from dim_customers
order by 1
```

```
"source","orders"
"dim_customers","96358"
"fct_orders","96358"
"mart_daily_sales","96849"
"mart_seller_performance","96894"
```

### Query 4, repeat customers

```
select
  (select count(*) from dim_customers where is_repeat) as repeat_all_statuses,
  (select count(*) from (select customer_unique_id from fct_orders where order_status not in ('canceled', 'unavailable') group by 1 having count(*) > 1)) as repeat_without_canceled
```

```
"repeat_all_statuses","repeat_without_canceled"
"2883","2802"
```

### Query 5, last gold build

```
select max(committed_at) as gold_built from "fct_orders$snapshots"
```

```
"gold_built"
"2026-11-20 20:28:20.248 UTC"
```

### Query 6, column types

```
select typeof(order_purchase_timestamp) as purchase_ts, typeof(order_delivered_carrier_date) as carrier_ts, typeof(updated_at) as updated_at_type from fct_orders limit 1
```

```
"purchase_ts","carrier_ts","updated_at_type"
"timestamp(6)","timestamp(6)","timestamp(6) with time zone"
```

```
select table_name, column_name, data_type from information_schema.columns where table_schema = 'gold' and data_type like '%with time zone' order by 1, 2
```

```
"fct_order_items","updated_at","timestamp(6) with time zone"
"fct_orders","updated_at","timestamp(6) with time zone"
"mart_daily_sales","source_updated_at","timestamp(6) with time zone"
```

### Query 7, first months

```
select date_trunc('month', purchase_date) as month, count(*) as orders,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date < date '2025-07-01'
group by 1 order by 1
```

```
"month","orders","gmv"
"2024-08-01","4","207.86"
"2024-09-01","324","44507.30"
"2024-11-01","1","10.90"
"2024-12-01","551","75079.39"
"2025-01-01","1931","273083.25"
"2025-02-01","2348","326558.02"
"2025-03-01","2516","366875.27"
"2025-04-01","3445","473076.14"
"2025-05-01","3350","449401.80"
"2025-06-01","3860","466888.83"
```

There is no row for 2024-10. Run on 2026-12-08, 11:28 UTC.

### Query 8, orders by status

```
select order_status, count(*) as orders from fct_orders group by 1 order by 2 desc
```

```
"order_status","orders"
"delivered","90856"
"shipped","2693"
"approved","916"
"unavailable","608"
"canceled","557"
"invoiced","313"
"processing","301"
"created","114"
```

Run on 2026-12-08, 11:27 UTC. The eight rows are the eight statuses.

### Query 9, shipped orders by purchase date

```
select count_if(purchase_date < date '2026-04-01') as before_2026_04,
       count_if(purchase_date >= date '2026-04-01' and purchase_date < date '2026-07-01') as from_2026_04_to_06,
       count_if(purchase_date >= date '2026-07-01') as from_2026_07,
       count(*) as shipped
from fct_orders where order_status = 'shipped'
```

```
"before_2026_04","from_2026_04_to_06","from_2026_07","shipped"
"891","280","1522","2693"
```

Run on 2026-12-08, 11:28 UTC.

Not covered here: the figure of 154 orders on the path created, approved, shipped comes from the [D13 facts](../diagrams/d13-order-states/facts.md), measured on 2026-11-27 on the replay schedule of the source database. That table is outside gold, so the figure was not repeated.

### Query 10, open orders by purchase month

```
select date_trunc('month', purchase_date) as month, count(*) as open_orders
from fct_orders
where order_status in ('created', 'approved', 'invoiced', 'processing', 'shipped')
group by 1 order by 1
```

```
"month","open_orders"
"2024-08-01","1"
"2024-09-01","28"
"2024-12-01","25"
"2025-01-01","75"
"2025-02-01","63"
"2025-03-01","73"
"2025-04-01","90"
"2025-05-01","82"
"2025-06-01","63"
"2025-07-01","75"
"2025-08-01","82"
"2025-09-01","74"
"2025-10-01","125"
"2025-11-01","116"
"2025-12-01","119"
"2026-01-01","66"
"2026-02-01","153"
"2026-03-01","131"
"2026-04-01","94"
"2026-05-01","49"
"2026-06-01","198"
"2026-07-01","2555"
```

Run on 2026-12-11, 11:09 UTC, as the user `superset`. The replay was not running, so the data stands. The sum is 4337: 114 `created`, 916 `approved`, 313 `invoiced`, 301 `processing`, 2693 `shipped` ([Query 8](caveats.md#query-8-orders-by-status)).

The same open orders split at the cutoff of this stand, `2026-04-28 18:08:52.898404` (the field `cutoff` of `make replay-status`), compared with `<=` as the initial load does (`oltp/replayer/load.py:179` (`order_purchase_timestamp <= %s`)). Run on 2026-12-11, 12:32 UTC, as the user `superset`, the replay was not running.

```
select order_purchase_timestamp <= timestamp '2026-04-28 18:08:52.898404' as before_cutoff, count(*) as open_orders
from fct_orders
where order_status in ('created', 'approved', 'invoiced', 'processing', 'shipped')
group by 1 order by 1
```

```
"before_cutoff","open_orders"
"false","2802"
"true","1535"
```

### Query 11, orders the replay has not inserted yet

Every order of the data set has its own `customer_id` and the customers are loaded whole, so a customer without an order is an order the replay has not inserted yet.

```
select
  (select count(*) from silver.customers where not _is_deleted) as customers,
  (select count(*) from silver.orders where not _is_deleted) as orders,
  (select count(*) from silver.customers c
   where not c._is_deleted
     and not exists (select 1 from silver.orders o
                     where o.customer_id = c.customer_id and not o._is_deleted)) as customers_without_order
```

```
"customers","orders","customers_without_order"
"99441","96358","3083"
```

Run on 2026-12-11, 12:06 UTC, through `lake_ro` without `--user` (this one reads silver, as at level 1 of [First run](../start/first-run.md)). The replay was not running, so the data stands. The 3083 orders are bought after the clock of the replay, so they will add orders to 2026-07 and create the months after it.

## Status

Measured: every count on this page, 2026-12-08 UTC, on the stand, except Query 10 with its split at the cutoff, Query 11, the cutoff itself and the shift of 2896 days (all read on 2026-12-11 UTC, the last two with `make replay-status`) and the 154 orders, which were measured on 2026-11-27 in the source. Not proven: whether those 154 orders are among the 2693 in `shipped` and the 300 s lag of a chart, which comes from [`OPERATIONS.md`](../../../OPERATIONS.md#superset-profile-bi) and was not timed.

Next click: [Business metrics](metrics.md).

## Sources

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_core.yml](../../../dbt/models/marts/_core.yml)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/tests/_tests.yml](../../../dbt/tests/_tests.yml)
- [README, Business layer](../../../README.md#business-layer)
