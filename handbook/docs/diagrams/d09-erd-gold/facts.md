# D09 ERD gold: facts

Purpose: logical data model of the gold layer built by dbt (3 dimensions, 2 facts, 3 marts, plus the `category_translation` seed that feeds `dim_products`), with keys and relations. Level: logical model, not physical (no partitioning or file layout). Staging and intermediate views are not drawn (lineage is D05). Paths are relative to the repository root.

Totals on the diagram: 9 tables (8 gold models and 1 seed), 83 columns, 5 relations.

## Tables and columns

Columns are the final `select` of each model. A type is written only when the SQL or yml states it; all other columns have no type (see Gaps). Marts are `materialized: table` (`dbt/dbt_project.yml:25-26`), `mart_daily_sales` is `incremental` with `delete+insert` (`dbt/models/marts/mart_daily_sales.sql:5-9`).

| Node or label | file:line | Quote |
|---|---|---|
| dim_customers (8 columns: customer_unique_id, customer_zip_code_prefix, customer_city, customer_state, orders_count, first_order_ts, last_order_ts, is_repeat) | `dbt/models/marts/dim_customers.sql:51-60` | `s.orders_count > 1 as is_repeat` (boolean, a comparison) |
| dim_customers grain and key | `dbt/models/marts/dim_customers.sql:1`, `dbt/models/marts/_core.yml:139-141` | `-- Grain: customer_unique_id, the person.`; `data_tests: [unique, not_null]` |
| dim_products (10 columns: product_id, product_category_name, product_name_length, product_description_length, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm, product_category) | `dbt/models/marts/dim_products.sql:2-13` | `coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as product_category` |
| dim_products key | `dbt/models/marts/_core.yml:165-167` | `name: product_id` with `data_tests: [unique, not_null]` |
| dim_sellers (4 columns: seller_id, seller_zip_code_prefix, seller_city, seller_state) | `dbt/models/marts/dim_sellers.sql:1-5` | `select seller_id, seller_zip_code_prefix, seller_city, seller_state` |
| dim_sellers key | `dbt/models/marts/_core.yml:196-198` | `name: seller_id` with `data_tests: [unique, not_null]` |
| category_translation (seed, 2 columns, both `varchar`; `product_category_name` PK) | `dbt/seeds/_seeds.yml:1-12` | `product_category_name: varchar`, `product_category_name_english: varchar`, `data_tests: [unique, not_null]` on `product_category_name` |
| fct_orders (22 columns: order_id, customer_id, customer_unique_id, customer_city, customer_state, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date, items_count, items_value, freight_value, payment_value, payment_installments_max, purchase_date, is_delivered, is_canceled, delivery_days, is_late, updated_at) | `dbt/models/marts/fct_orders.sql:3-40` | `cast(order_purchase_timestamp as date) as purchase_date` (date); `order_status = 'delivered' as is_delivered`, `order_status = 'canceled' as is_canceled` (boolean); `is_late` at `:29-34` is `case when order_status = 'delivered' then cast(...) > cast(...) end` (boolean) |
| fct_orders grain and key | `dbt/models/marts/fct_orders.sql:1`, `dbt/models/marts/_core.yml:7-9` | `-- Grain: order_id, live orders of silver.`; `data_tests: [unique, not_null]` on `order_id` |
| fct_order_items (14 columns: order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value, is_deleted, order_status, purchase_date, customer_state, product_category, seller_state, updated_at) | `dbt/models/marts/fct_order_items.sql:4-18` | `i.is_deleted, o.order_status, o.purchase_date, o.customer_state, p.product_category, s.seller_state` |
| fct_order_items grain and key (PK is the pair order_id, order_item_id) | `dbt/models/marts/fct_order_items.sql:1`, `dbt/models/marts/_core.yml:72-75,89` | `-- Grain: order_id, order_item_id.`; `unique_combination ... columns: [order_id, order_item_id]`; `order_item_id ... data_tests: [not_null]` |
| mart_daily_sales (9 columns: purchase_date, seller_state, orders_count, canceled_orders, source_updated_at, items_count, gmv, freight_value, canceled_gmv) | `dbt/models/marts/mart_daily_sales.sql:12-21` | `d.purchase_date, d.seller_state, d.orders_count, ...` |
| mart_daily_sales key | `dbt/models/marts/_marts.yml:18-20` | `unique_combination ... columns: [purchase_date, seller_state]` |
| mart_delivery_sla (7 columns: purchase_month, customer_state, delivered_orders, on_time_orders, on_time_rate, avg_delivery_days, p90_delivery_days) | `dbt/models/marts/mart_delivery_sla.sql:3-11` | `date_trunc('month', purchase_date) as purchase_month` |
| mart_delivery_sla key | `dbt/models/marts/_marts.yml:49-51` | `unique_combination ... columns: [purchase_month, customer_state]` |
| mart_seller_performance (7 columns: seller_id, purchase_month, orders_count, avg_review_score, gmv, late_rate, cancellation_rate) | `dbt/models/marts/mart_seller_performance.sql:81-88` | `s.seller_id, s.purchase_month, s.orders_count, r.avg_review_score, coalesce(g.gmv, 0) as gmv, ...` |
| mart_seller_performance key | `dbt/models/marts/_marts.yml:74-76` | `unique_combination ... columns: [seller_id, purchase_month]` |
| "Marts are built from facts" note: mart_daily_sales | `dbt/models/intermediate/int_daily_sales.sql:15,25`, `dbt/models/marts/mart_daily_sales.sql:22` | `from {{ ref('fct_orders') }}`, `from {{ ref('fct_order_items') }}` in `int_daily_sales`; the mart selects `from {{ ref('int_daily_sales') }}` |
| note: mart_delivery_sla | `dbt/models/marts/mart_delivery_sla.sql:12` | `from {{ ref('fct_orders') }}` |
| note: mart_seller_performance | `dbt/models/marts/mart_seller_performance.sql:12,21,28` | `ref('fct_orders')`, `ref('fct_order_items')`, `ref('stg_reviews')` |
| "No foreign key is tested on marts" | `dbt/models/marts/_marts.yml` (whole file) | the only `data_tests` are `not_null` and `unique_combination`; no `relationships` entry |

## Relations (crow's foot)

Parent side is one, child side is many. Only relations with a `relationships` test or an explicit join in the model SQL are drawn.

| Relation | Evidence | Parent side drawn as |
|---|---|---|
| dim_customers 1 : N fct_orders (`customer_unique_id`) | test: `dbt/models/marts/_core.yml:10-17` `not_null` and `relationships to: ref('dim_customers') field: customer_unique_id`, no `where` | one, required |
| fct_orders 1 : N fct_order_items (`order_id`) | test: `dbt/models/marts/_core.yml:79-86` `relationships to: ref('fct_orders')` with `where: "not is_deleted"`; join: `dbt/models/marts/fct_order_items.sql:20` `left join ... fct_orders as o on i.order_id = o.order_id` | one, optional |
| dim_products 1 : N fct_order_items (`product_id`) | test: `_core.yml:91-98` with `where: "not is_deleted"`; join: `fct_order_items.sql:21` | one, optional |
| dim_sellers 1 : N fct_order_items (`seller_id`) | test: `_core.yml:100-107` with `where: "not is_deleted"`; join: `fct_order_items.sql:22` | one, optional |
| category_translation 1 : N dim_products (`product_category_name`) | join only, no relationships test: `dbt/models/marts/dim_products.sql:15-16` `left join {{ ref('category_translation') }} as t on p.product_category_name = t.product_category_name`; the seed key is unique (`_seeds.yml`) | one, optional |

Why "optional" for the three item relations: `fct_order_items.sql:2-3` says "The left join keeps an item whose order is missing; a live one fails the relationships test (the test skips deleted items ...)". For category_translation the join is a `left join` and no test exists, so "optional" there means only the left join.

Many side, as D2 `cf-many` draws it (checked on a probe render, d2 v0.9.0: crow's foot with a circle, "zero or many"):

- fct_orders to dim_customers uses `cf-many-required` (one or many): `dim_customers` holds only people with an order, "Only customers with an order in silver" (`dbt/models/marts/dim_customers.sql:1-2`, `inner join` at `:38`), so every row has at least one `fct_orders` row (both models read only live orders: `dim_customers.sql:11,22`, `dbt/models/intermediate/int_orders_enriched.sql:16-17`).
- fct_orders to fct_order_items has a circle: "793 orders have no live item: 751 never had one, 42 lost all of them" (`dbt/models/marts/_core.yml:4-5`).
- dim_products, dim_sellers and category_translation to their children also have a circle: the repo does not say that every product, seller or category has a child row, so the diagram does not claim it (legend: "circle: zero children not excluded").

## Are the keys and relations enforced?

- By dbt tests: yes, `unique`, `not_null`, `unique_combination` and `relationships` run in `dbt build` (they are the `data_tests` quoted above). The generic test `unique_combination` is in `dbt/tests/generic/unique_combination.sql:1`.
- By Iceberg: not stated in the repo. The diagram says the relations are checked by tests and joins and not declared as constraints (see Gaps).

## Gaps

- Types: the yml files and SQL give a type only for `purchase_date` (`cast ... as date`, `fct_orders.sql:20`), the boolean flags `is_delivered`, `is_canceled`, `is_repeat` and `is_late` (comparisons; `is_late` is a `case` whose only value is a comparison, `fct_orders.sql:29-34`, null otherwise) and the seed columns (`varchar`). Every other column is drawn without a type: the marts do not cast them and the types come from Trino at run time, which this file does not read (no stack access).
- No document states that gold tables carry no primary or foreign key constraint in Iceberg. The diagram says so as an inference from the dbt models (CTAS-style `table` materialization, tests as the only checks); no `constraint` appears in any model config.
- `PK` on the diagram means "tested unique (and not null where the yml says so)", not a database constraint. For `fct_order_items.order_id` the `not_null` is tested (`_core.yml:80`); for `fct_orders.customer_unique_id` the FK mark means a tested relationship.
- `dim_products.product_category_name` is marked FK from the join to the seed only; the seed key is tested unique but no `relationships` test exists on this pair.
- `mart_seller_performance` reads `stg_reviews` (silver reviews through a staging view); reviews are not a gold table and are only named in the note.
- `docs.md` definitions (grain of GMV, on-time rate, and so on) are not repeated on the diagram; columns carry names only.
- Table fill and header colors come from the D2 theme of each style, so layer colors are not applied; dimensions, facts and marts are told apart by their group boxes.
- The line labels of the three item relations share a trunk near `fct_order_items`; the layout is ELK's choice.

## Render

As in `handbook/build.sh`: plain `d2` from the cache, no `--scale`, style imported from `../_style/`. The build writes `enterprise.svg` next to the sources and renders the dark variant to PNG only, into `handbook/.cache/media`; `dark.svg` is not made.

```bash
"$HOME/.cache/lakehouse-handbook/bin/d2" enterprise.d2 enterprise.svg
```
