# Marketplace dashboard

What each chart of the Superset dashboard `Marketplace` shows, from which dataset and with which metric, which filters apply and how its periods are counted. Audience: data analysts, BI analysts and business analysts.

Every fact below links to the file in the repository that holds it. The dashboard is built from a bundle of YAML files, so the files are the source of truth (`docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))).

## How to open it

Address and login are in the [README quick start](../../../README.md#quick-start); the profile `bi` must be up ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). The dashboard is called `Marketplace` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), line 1).

## Periods

Relative periods such as "Last quarter" and "Last year" are not counted from today. They are counted from `SUPERSET_DATA_ANCHOR` ([`superset_config.py`](../../../docker/superset/superset_config.py), lines 97 to 101). The default is `2026-07-01` ([`compose.yaml`](../../../docker/compose.yaml), line 775), the first day of the month of the latest order; the dashboard text says the month in progress is left out ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), line 63). OPERATIONS describes the anchor and when to move it ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), line 470).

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

If the anchor changes, every date above moves with it. The dates in this section are for the default.

## Dashboard filters

Two filters sit on the dashboard ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), lines 380 to 427).

| Filter | Default | Applies to |
|---|---|---|
| Period | `Last quarter` | the six KPI tiles, `Top 10 categories by GMV`, `States with the lowest on-time share`, `Orders by current status`. Not applied: `Data through`, `GMV by month, R$`, `On-time delivery by month`, `Cancellation rate by month` (listed as excluded, lines 398 to 402) |
| Customer state | none (all states), multiple choice | every chart except `Data through`, as the bundle declares it (lines 426 and 427); the filter reads the column `customer_state` of `fct_orders` (line 410) |

Picking `No filter` in Period breaks the KPI tiles; pick a period ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), line 481).

## Charts

13 charts, counted in `docker/superset/dashboards/charts/`. Chart titles are as on the dashboard. "Chart filter" is the chart's own filter, on top of the two dashboard filters. The paid-order status filter lives inside the metric expression: `NOT IN ('canceled', 'unavailable')`.

| Chart | Shows | Dataset (gold) | Metric: name and expression | Chart filter | File |
|---|---|---|---|---|---|
| Data through | The latest purchase date in gold (2026-07-18 on 2026-12-08, [Query 1](caveats.md#query-1-history-range)). The periods are not counted from it but from the anchor, see [Periods](dashboard.md#periods) | `fct_orders` | `data_through`: `to_unixtime(with_timezone(CAST(MAX(purchase_date) AS TIMESTAMP), 'UTC')) * 1000` | `No filter` | [`data_through.yaml`](../../../docker/superset/dashboards/charts/data_through.yaml) |
| GMV | GMV of the period against the previous period | `fct_orders` | `gmv`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)` | `Last quarter` | [`kpi_gmv.yaml`](../../../docker/superset/dashboards/charts/kpi_gmv.yaml) |
| Orders | Orders placed in every status | `fct_orders` | `orders`: `COUNT(*)` | `Last quarter` | [`kpi_orders.yaml`](../../../docker/superset/dashboards/charts/kpi_orders.yaml) |
| Average order value | GMV per paid order | `fct_orders` | `aov`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END) / NULLIF(COUNT_IF(order_status NOT IN ('canceled', 'unavailable') AND items_count > 0), 0)` | `Last quarter` | [`kpi_aov.yaml`](../../../docker/superset/dashboards/charts/kpi_aov.yaml) |
| Freight share | Freight of paid orders as a share of GMV | `fct_orders` | `freight_share`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN freight_value END) / NULLIF(SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END), 0)` | `Last quarter` | [`kpi_freight_share.yaml`](../../../docker/superset/dashboards/charts/kpi_freight_share.yaml) |
| On-time delivery | Share of delivered orders that arrived by the estimated date | `fct_orders` | `on_time_rate`: `1.0 * COUNT_IF(is_delivered AND NOT is_late) / NULLIF(COUNT_IF(is_delivered), 0)` | `Last quarter` | [`kpi_on_time.yaml`](../../../docker/superset/dashboards/charts/kpi_on_time.yaml) |
| Cancellation rate | Canceled orders as a share of orders placed | `fct_orders` | `cancellation_rate`: `1.0 * COUNT_IF(order_status = 'canceled') / NULLIF(COUNT(*), 0)` | `Last quarter` | [`kpi_cancellation_rate.yaml`](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml) |
| GMV by month, R$ | GMV per purchase month for the last year, with the same months one year earlier | `fct_orders` | `gmv`, same expression as the GMV tile | `Last year`, monthly, compared with `1 year ago`. Before 2025-01 the earlier line is not a baseline: the first months are nearly empty ([caveats](caveats.md#data-boundaries)) | [`daily_sales.yaml`](../../../docker/superset/dashboards/charts/daily_sales.yaml) |
| Top 10 categories by GMV | The ten largest product categories by GMV, bar chart | `fct_order_items` | `gmv`: `SUM(CASE WHEN NOT is_deleted AND order_status NOT IN ('canceled', 'unavailable') THEN price END)`, by `category_label` | `Last quarter`, top 10 | [`gmv_by_category.yaml`](../../../docker/superset/dashboards/charts/gmv_by_category.yaml) |
| On-time delivery by month | On-time share per purchase month, with a dashed 95% target line | `mart_delivery_sla` | `on_time_rate`: `1.0 * SUM(on_time_orders) / NULLIF(SUM(delivered_orders), 0)` | `Last year`, on `purchase_month` | [`on_time_by_month.yaml`](../../../docker/superset/dashboards/charts/on_time_by_month.yaml) |
| States with the lowest on-time share | Customer states, lowest on-time share first; share under 95% is highlighted | `fct_orders` | `delivered_orders`, `late_orders`, `on_time_rate`, `avg_delivery_days`, by `customer_state` | `Last quarter`; only states with `COUNT_IF(is_delivered) >= 50`; 8 rows | [`delivery_sla.yaml`](../../../docker/superset/dashboards/charts/delivery_sla.yaml) |
| Cancellation rate by month | Canceled share of orders per purchase month | `fct_orders` | `cancellation_rate`, same expression as the tile | `Last year`, monthly | [`cancellations.yaml`](../../../docker/superset/dashboards/charts/cancellations.yaml) |
| Orders by current status | Orders placed in the period, by their status today | `fct_orders` | `orders`: `COUNT(*)`, by `order_status` | `Last quarter`, up to 10 bars | [`orders_by_status.yaml`](../../../docker/superset/dashboards/charts/orders_by_status.yaml) |

The charts read `fct_orders`, `fct_order_items` and `mart_delivery_sla`. `mart_daily_sales` is a dataset of the bundle but no chart uses it. Metric definitions are on [Business metrics](metrics.md) (the three cancellation rates are explained under its table) and in [`dbt/models/docs.md`](../../../dbt/models/docs.md); this page does not repeat them.

## Dataset metrics not on the Business metrics page

Metrics of the dataset `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml)) that the page [Business metrics](metrics.md) does not describe, and that you can pick when you build your own chart. No chart of the dashboard uses them.

| Metric | Expression | Line |
|---|---|---|
| `paid_orders` | `COUNT_IF(order_status NOT IN ('canceled', 'unavailable'))` | [line 42](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml) |
| `in_transit_orders` | `COUNT_IF(NOT is_delivered AND order_status NOT IN ('canceled', 'unavailable'))` | [line 110](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml) |

`cancellation_rate`, `delivered_orders`, `late_orders` and `avg_delivery_days` are in the table of [Business metrics](metrics.md), next to the mart columns of the same name.

## Editing the dashboard

Superset has one login, `admin`, and a UI edit of a bundled chart is lost at the next import ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), line 463; [`import_bundle.py`](../../../docker/superset/import_bundle.py), lines 56 to 58). What to do about it and what is not proven: [Connect and query gold, Accounts and edits in Superset](../guides/query-gold.md).

The data tables behind the charts are described in [Business metrics](metrics.md) and the [column dictionary](../reference/columns.md).

## Sources

- `docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))
- [docker/superset/superset_config.py](../../../docker/superset/superset_config.py)
- [OPERATIONS.md](../../../OPERATIONS.md)
