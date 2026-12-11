# Marketplace dashboard

What each chart of the Superset dashboard `Marketplace` shows, from which dataset and with which metric, which filters apply and how its periods are counted. Audience: data analysts, BI analysts and business analysts.

Every fact below links to the file in the repository that holds it. The dashboard is built from a bundle of YAML files, so the files are the source of truth (`docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))).

## How to open it

Address and login are in the [README quick start](../../../README.md#quick-start); the profile `bi` must be up ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). The dashboard is called `Marketplace` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:1` (`Marketplace`)). Memory: the profile `bi` adds about 1.8 GB of limits (`OPERATIONS.md:28` (`Demo dashboard`)) on top of `make start`, which is about 7 GB real (`OPERATIONS.md:25` (`~7 GB real`)). It replaces `orchestrate` (`OPERATIONS.md:28` (`swap orchestrate for bi`)).

## The Grafana dashboard with the same name

Grafana has its own dashboard called `Marketplace`. It is a different dashboard from the one on this page, with four panels: `Daily sales`, `GMV by category, top 10`, `Delivery SLA by state` and `Cancellations`. No query has a date condition and the dashboard time starts at 2024-08-01, so every panel counts the whole history, not a period or the anchor. The source of GMV depends on the panel. The Superset tiles take GMV from `fct_orders`. Do not compare the numbers of the two dashboards.

Where each fact is written:

- Name: `observability/grafana/dashboards/marketplace.json:3` (`Marketplace`).
- Panels: `observability/grafana/dashboards/marketplace.json:22` (`Daily sales`), `observability/grafana/dashboards/marketplace.json:96` (`GMV by category`), `observability/grafana/dashboards/marketplace.json:161` (`Delivery SLA`), `observability/grafana/dashboards/marketplace.json:217` (`Cancellations`).
- No date condition in the queries: `observability/grafana/dashboards/marketplace.json:75` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:133` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:210` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:270` (`rawSQL`). Dashboard time starts at 2024-08-01: `observability/grafana/dashboards/marketplace.json:9` (`from`).
- `Daily sales` and `Cancellations` take GMV from `lake_ro.gold.mart_daily_sales` summed over seller states: `observability/grafana/dashboards/marketplace.json:28` (`mart_daily_sales`), `observability/grafana/dashboards/marketplace.json:270` (`mart_daily_sales`).
- `GMV by category, top 10` sums `price` in `lake_ro.gold.fct_order_items`: `observability/grafana/dashboards/marketplace.json:133` (`fct_order_items`).
- `Delivery SLA by state` reads `fct_orders`: `observability/grafana/dashboards/marketplace.json:210` (`fct_orders`).

## Periods

Relative periods such as "Last quarter" and "Last year" are not counted from today. They are counted from `SUPERSET_DATA_ANCHOR` ([`superset_config.py`](../../../docker/superset/superset_config.py), `docker/superset/superset_config.py:99-101` (`SUPERSET_DATA_ANCHOR`)). The default is `2026-07-01` ([`compose.yaml`](../../../docker/compose.yaml), `docker/compose.yaml:775` (`2026-07-01`); also `.env.example`), the first day of the month of the latest order; the dashboard text says the month in progress is left out ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:63` (`month in progress`)). OPERATIONS describes the anchor and when to move it ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:474` (`SUPERSET_DATA_ANCHOR`)).

With the default anchor:

| Period | Dates (purchase date, both ends included) | Used by |
|---|---|---|
| Last quarter | 2026-04-01 to 2026-06-30 | the Period filter default and the charts that follow it |
| Last year | 2025-07-01 to 2026-06-30 | three monthly charts, fixed to this period |
| Previous period of the KPI tiles | 2025-12-31 to 2026-03-31, the 91 days before the quarter | the comparison value of the six KPI tiles ([`kpi_gmv.yaml`](../../../docker/superset/dashboards/charts/kpi_gmv.yaml), `time_compare: inherit`) |

Equivalent of the GMV tile in `lake_ro.gold` (read only, Trino user `superset`):

```sql
select sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2026-04-01' and purchase_date < date '2026-07-01'
```

Run on 2026-12-08 11:04 UTC, output `"2687103.87"`. The GMV tile showed the same value on 2026-11-12, read through the API ([evidence, Superset dashboard v2](../../../docs/evidence.md#superset-dashboard-v2)).

The same query for the previous period (`purchase_date >= date '2025-12-31' and purchase_date < date '2026-04-01'`) gives `"2863849.49"` (2026-12-08 11:05 UTC). The tile showed the same comparison value on 2026-11-12 ([evidence](../../../docs/evidence.md#superset-dashboard-v2)).

Last year, by month (2026-12-08 11:05 UTC), with the filter and the metric of the chart `GMV by month, R$`. The chart itself was not read here:

```sql
select date_trunc('month', purchase_date) as month,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2025-07-01' and purchase_date < date '2026-07-01'
group by 1 order by 1
```

```text
"2025-07-01","528943.65"
"2025-08-01","654884.88"
"2025-09-01","649736.93"
"2025-10-01","934515.06"
"2025-11-01","838984.92"
"2025-12-01","879574.24"
"2026-01-01","888609.63"
"2026-02-01","926139.47"
"2026-03-01","1015050.29"
"2026-04-01","1002834.93"
"2026-05-01","877779.80"
"2026-06-01","806489.14"
```

The line `1 year ago` of this chart on the months before 2025-01, orders per month, 2026-12-11 (the data does not move while the replay is not running):

```sql
select date_trunc('month', purchase_date) as month, count(*) as orders
from fct_orders
where purchase_date < date '2025-01-01'
group by 1 order by 1
```

```text
"2024-08-01","4"
"2024-09-01","324"
"2024-11-01","1"
"2024-12-01","551"
```

There are no orders in 2024-07 and 2024-10 (no row). Orders in 2025-01 to 2025-06: 1931, 2348, 2516, 3445, 3350, 3860 (same date and query shape, `purchase_date` from 2025-01-01 to 2025-07-01).

GMV by the customer state, Last year, the same metric as `gmv` of the dataset `fct_orders` (`docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:29` (`SUM(CASE WHEN`)), the top five, 2026-12-11 (read under `--user superset`, the data does not move while the replay is not running):

```sql
select customer_state,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2025-07-01' and purchase_date < date '2026-07-01'
group by 1 order by 2 desc limit 5
```

```text
"SP","3806778.33"
"RJ","1339767.97"
"MG","1184550.00"
"RS","546546.42"
"PR","499418.28"
```

The customer state is only in `fct_orders` (the filter Customer state reads it). `mart_daily_sales.seller_state` is the state of the seller, not of the buyer.

If the anchor changes, every date above moves with it. The dates in this section are for the default.

The default `2026-07-01` is right for this stand, not in general. The loader shifts all dates by the gap between the load day and the last purchase of the source (`oltp/replayer/load.py:221-229` (`shift`)), so the data end depends on the day of the load. After a new load, or when a replay moves the data end into a later month, set the anchor again: the first day of the month of `max(purchase_date)` in `fct_orders`. This changes the stand (`.env`, then `superset` and `superset-mcp` are recreated), so ask first ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:474-477` (`SUPERSET_DATA_ANCHOR`)).

## Dashboard filters

Two filters sit on the dashboard ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:380-427` (`native_filter_configuration`)).

| Filter | Default | Applies to |
|---|---|---|
| Period | `Last quarter` | the six KPI tiles, `Top 10 categories by GMV`, `States with the lowest on-time share`, `Orders by current status`. Not applied: `Data through`, `GMV by month, R$`, `On-time delivery by month`, `Cancellation rate by month` (listed as excluded, `docker/superset/dashboards/dashboards/Marketplace.yaml:398-402` (`excluded`)) |
| Customer state | none (all states), multiple choice | every chart except `Data through`, as the bundle declares it (`docker/superset/dashboards/dashboards/Marketplace.yaml:426-427` (`excluded`)); the filter reads the column `customer_state` of `fct_orders` (`docker/superset/dashboards/dashboards/Marketplace.yaml:410` (`customer_state`)) |

Picking `No filter` in Period breaks the KPI tiles; pick a period ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:485` (`No filter`)).

## Charts

13 charts, counted in `docker/superset/dashboards/charts/`. Chart titles are as on the dashboard. "Chart filter" is the chart's own filter, on top of the two dashboard filters. The paid-order status filter lives inside the metric expression: `NOT IN ('canceled', 'unavailable')`.

| Chart (file) | Shows | Metric | Chart filter |
|---|---|---|---|
| [Data through](../../../docker/superset/dashboards/charts/data_through.yaml) | The latest purchase date in gold (2026-07-18 on 2026-12-08, [Query 1](caveats.md#query-1-history-range)). The periods are not counted from it but from the anchor, see [Periods](dashboard.md#periods) | `data_through` | `No filter` |
| [GMV](../../../docker/superset/dashboards/charts/kpi_gmv.yaml) | GMV of the period against the previous period | `gmv` | `Last quarter` |
| [Orders](../../../docker/superset/dashboards/charts/kpi_orders.yaml) | Orders placed in every status | `orders` | `Last quarter` |
| [Average order value](../../../docker/superset/dashboards/charts/kpi_aov.yaml) | GMV per paid order | `aov` | `Last quarter` |
| [Freight share](../../../docker/superset/dashboards/charts/kpi_freight_share.yaml) | Freight of paid orders as a share of GMV | `freight_share` | `Last quarter` |
| [On-time delivery](../../../docker/superset/dashboards/charts/kpi_on_time.yaml) | Share of delivered orders that arrived by the estimated date | `on_time_rate` | `Last quarter` |
| [Cancellation rate](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml) | Canceled orders as a share of orders placed. `unavailable` is not a cancellation, see the notes under the table | `cancellation_rate` | `Last quarter` |
| [GMV by month, R$](../../../docker/superset/dashboards/charts/daily_sales.yaml) | GMV per purchase month for the last year, with the same months one year earlier | `gmv`, same expression as the GMV tile | `Last year`, monthly, compared with `1 year ago`; see the notes under the table |
| [Top 10 categories by GMV](../../../docker/superset/dashboards/charts/gmv_by_category.yaml) | The ten largest product categories by GMV, bar chart | `gmv`, by `category_label` | `Last quarter`, top 10 |
| [On-time delivery by month](../../../docker/superset/dashboards/charts/on_time_by_month.yaml) | On-time share per purchase month, with a dashed 95% target line | `on_time_rate` | `Last year`, on `purchase_month` |
| [States with the lowest on-time share](../../../docker/superset/dashboards/charts/delivery_sla.yaml) | Customer states, lowest on-time share first; share under 95% is highlighted | `delivered_orders`, `late_orders`, `on_time_rate`, `avg_delivery_days`, by `customer_state` | `Last quarter`; only states with `COUNT_IF(is_delivered) >= 50`; 8 rows. `late_orders` (column `Late orders`): [glossary](../start/glossary.md) |
| [Cancellation rate by month](../../../docker/superset/dashboards/charts/cancellations.yaml) | Canceled share of orders per purchase month | `cancellation_rate`, same expression as the tile | `Last year`, monthly |
| [Orders by current status](../../../docker/superset/dashboards/charts/orders_by_status.yaml) | Orders placed in the period, by their status today | `orders`, by `order_status` | `Last quarter`, up to 10 bars |

Notes on two charts.

- `Cancellation rate`: `unavailable` is not a cancellation. It is not in the numerator, but it is in the denominator (`docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:78-81` (`cancellation_rate`)).
- `GMV by month, R$`: the axis shows the months 2025-07 to 2026-06 (`docker/superset/dashboards/charts/daily_sales.yaml:26` (`Last year`), `docker/superset/dashboards/charts/daily_sales.yaml:10` (`P1M`)). On the points 2025-07 to 2025-12 the line `1 year ago` (`docker/superset/dashboards/charts/daily_sales.yaml:49` (`1 year ago`)) shows the almost empty months of 2024, see the orders by month under [Periods](dashboard.md#periods). Compare with it only from 2026-01 ([caveats](caveats.md#data-boundaries)).

Dataset of each chart: `fct_orders`, except `Top 10 categories by GMV` (`fct_order_items`) and `On-time delivery by month` (`mart_delivery_sla`).

### Metric expressions { #metric-expressions }

The paid-order filter is part of the expression. The same expression serves every chart that names the metric, except where a line says otherwise.

```text
-- Data through
data_through: to_unixtime(with_timezone(CAST(MAX(purchase_date) AS TIMESTAMP), 'UTC')) * 1000

-- GMV
gmv: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)

-- Orders
orders: COUNT(*)

-- Average order value
aov: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END) / NULLIF(COUNT_IF(order_status NOT IN ('canceled', 'unavailable') AND items_count > 0), 0)

-- Freight share
freight_share: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN freight_value END) / NULLIF(SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END), 0)

-- On-time delivery
on_time_rate: 1.0 * COUNT_IF(is_delivered AND NOT is_late) / NULLIF(COUNT_IF(is_delivered), 0)

-- Cancellation rate
cancellation_rate: 1.0 * COUNT_IF(order_status = 'canceled') / NULLIF(COUNT(*), 0)

-- Top 10 categories by GMV
gmv: SUM(CASE WHEN NOT is_deleted AND order_status NOT IN ('canceled', 'unavailable') THEN price END)

-- On-time delivery by month
on_time_rate: 1.0 * SUM(on_time_orders) / NULLIF(SUM(delivered_orders), 0)
```

The charts read `fct_orders`, `fct_order_items` and `mart_delivery_sla`. `mart_daily_sales` is a dataset of the bundle but no chart uses it. Metric definitions are on [Business metrics](metrics.md) (the three cancellation rates are explained under its table) and in [`dbt/models/docs.md`](../../../dbt/models/docs.md); this page does not repeat them.

## Dataset metrics not on the Business metrics page

Metrics of the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml)) that the page [Business metrics](metrics.md) does not describe, and that you can pick when you build your own chart. No chart of the dashboard uses them.

| Metric | Expression | Where |
|---|---|---|
| `paid_orders` | `COUNT_IF(order_status NOT IN ('canceled', 'unavailable'))` | `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:42` (`paid_orders`) |
| `in_transit_orders` | `COUNT_IF(NOT is_delivered AND order_status NOT IN ('canceled', 'unavailable'))` | `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:110` (`in_transit_orders`) |

`cancellation_rate`, `delivered_orders`, `late_orders` and `avg_delivery_days` are in the table of [Business metrics](metrics.md), next to the mart columns of the same name.

## If the dashboard is empty or a tile shows an error

Check in this order. Only the commands marked "ask first" change the stand.

1. Is there gold? Without gold the tables the charts read do not exist (`OPERATIONS.md:451` (`Without gold`)). Read: `select count(*) from lake_ro.gold.fct_orders` through Trino as `--user superset`. If it fails, build gold: `make dbt-build` (`OPERATIONS.md:448` (`make dbt-build`)), ask first.
2. Did the bundle import run? `superset-init` skips the import with a warning when Trino is not reachable (`docker/superset/init.sh:30` (`WARNING`)), and an import error fails `superset-init` (`OPERATIONS.md:467` (`overwrite=True`)). Read: the logs of `superset-init`. To import again, recreate the one-shot with Trino up (`OPERATIONS.md:471` (`--force-recreate`)), ask first.
3. Is Period `No filter`? That breaks the KPI tiles; pick a period (`OPERATIONS.md:485` (`No filter`)). If the tiles are empty with a period set, the anchor may lie outside the data, see [Periods](dashboard.md#periods).
4. Do the charts answer? `docker exec lakehouse-superset-1 python /app/check.py` logs in and runs every chart; it exits 1 for a failing or empty chart (`OPERATIONS.md:492` (`check.py`), `OPERATIONS.md:495` (`exits 1`)). It reads only.
5. Is it the cache? Chart data is cached for 300 s (`docker/superset/superset_config.py:20` (`CACHE_DEFAULT_TIMEOUT`)), so a chart can lag by that much (`OPERATIONS.md:499` (`CACHE_DEFAULT_TIMEOUT`)). Wait and reload.

## Editing the dashboard

Superset has one login, `admin`, and a UI edit of a bundled chart is lost at the next import ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:467` (`overwrite=True`); [`import_bundle.py`](../../../docker/superset/import_bundle.py), `docker/superset/import_bundle.py:56-58` (`overwrite=True`)). What to do about it and what is not proven: [Connect and query gold, Accounts and edits in Superset](../guides/query-gold.md).

The data tables behind the charts are described in [Business metrics](metrics.md) and the [column dictionary](../reference/columns.md).

## Sources

- `docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))
- [docker/superset/superset_config.py](../../../docker/superset/superset_config.py)
- [OPERATIONS.md](../../../OPERATIONS.md)
