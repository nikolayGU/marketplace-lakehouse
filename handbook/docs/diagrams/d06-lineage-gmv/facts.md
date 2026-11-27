# Facts behind the GMV column lineage diagram (d06)

Every hop, transformation text and label in `model.d2` maps to a file and line of the repository
(paths relative to the repository root). The facts come from reading the repository only; dbt was
not run for this diagram.

The metric lives in `mart_daily_sales.gmv` (`dbt/models/marts/_marts.yml:40-41`), computed in
`int_daily_sales`.

| Hop and label | Source | Quote |
|---|---|---|
| 1. Postgres type `numeric(10, 2) not null` | `oltp/migrations/001_schema.sql:57` | `price numeric(10, 2) not null,` |
| 2. Debezium serializes it as a JSON number (double) | `connect/shop-connector.json:21,25,26`; `DECISIONS.md:277,288-289` | `"decimal.handling.mode": "double"`; `"value.converter.schemas.enable": "false"`; ``Alternatives for decimals on the wire: `precise` (base64 bytes ...) or `string`; `double` stays`` |
| 2. Wire type of price is "number" in the silver contract | `contracts/silver/order_items.json:15` | `"price": {"type": "number", "x-silver-type": "decimal(10,2)"}` |
| 3. Bronze keeps the row as JSON text, no typing | `streaming/spark_jobs/bronze_cdc_ingest.py:3-5,31,59` | `keeps `before` and `after` as JSON text. Typing happens in silver`; `StructField("after", StringType())`; `after string,` |
| 4. Silver picks the image: delete reads `before` | `streaming/spark_jobs/silver_upsert.py:84` | `payload = F.when(F.col("op") == "d", F.col("before")).otherwise(F.col("after"))` |
| 4. Parse with wire schema, "number" is Double | `streaming/spark_jobs/silver_upsert.py:86`; `streaming/spark_jobs/contracts.py:19-23,43-44` | `F.from_json(payload, contract.wire_schema)`; `"number": DoubleType()` |
| 4. Cast to decimal(10,2), overflow becomes null | `streaming/spark_jobs/contracts.py:70-71` | `# try_cast: an out-of-range number becomes null ...` `F.expr(f"try_cast({field} as {silver_type})")` |
| 4. Null after typing means quarantine `type_mismatch`, only when op is not 'd' | `streaming/spark_jobs/silver_upsert.py:120`; `streaming/spark_jobs/silver_upsert.py:8` | `.when((F.col("op") != "d") & mismatch, "type_mismatch")` |
| 4. Soft delete flag | `streaming/spark_jobs/silver_upsert.py:7,95,163-164` | `(F.col("op") == "d").alias("_is_deleted")`; `when matched and s._is_deleted and {newer} then update set t._is_deleted = true, ...` |
| 4. Silver column type | `contracts/silver/order_items.json:15` | `"x-silver-type": "decimal(10,2)"` |
| 5. stg_order_items | `dbt/models/staging/stg_order_items.sql:7,9,11` | `price,` `_is_deleted as is_deleted` `from {{ source('silver', 'order_items') }}` |
| 6. fct_order_items passes price through, joins order status | `dbt/models/marts/fct_order_items.sql:10,12,13,14,19-20` | `i.price,` `i.is_deleted,` `o.order_status,` `left join {{ ref('fct_orders') }} as o on i.order_id = o.order_id` |
| 6. fct_orders holds live orders only | `dbt/models/marts/fct_orders.sql:1`; `dbt/models/intermediate/int_orders_enriched.sql:16-17` | `Grain: order_id, live orders of silver`; `from {{ ref('stg_orders') }} where not is_deleted` |
| 6. Deleted items stay in fct_order_items (ADR-009) | `dbt/models/marts/fct_order_items.sql:1` | `Deleted items stay with is_deleted: canceled GMV counts them` |
| 7. `o` is fct_orders, `i` is fct_order_items, joined with an inner join; `order_status` comes from fct_orders, not through fct_order_items | `dbt/models/intermediate/int_daily_sales.sql:9-26`, `:72-73` | `from {{ ref('fct_orders') }}` (CTE `orders`, with `order_status`), `from {{ ref('fct_order_items') }}` (CTE `items`, without `order_status`), `from orders as o` / `inner join items as i on o.order_id = i.order_id` |
| 7. GMV expression | `dbt/models/intermediate/int_daily_sales.sql:59-64` | `sum(case when not i.is_deleted and o.order_status not in ('canceled', 'unavailable') then i.price end) as gmv` |
| 7. Grain and zero fill | `dbt/models/intermediate/int_daily_sales.sql:1,74,84` | `Grain: purchase_date, seller_state`; `group by o.purchase_date, i.seller_state`; `coalesce(i.gmv, 0) as gmv` |
| 7. Comment on the rule | `dbt/models/intermediate/int_daily_sales.sql:50-51` | `GMV: live items of orders that are neither canceled nor unavailable.` |
| 8. mart_daily_sales passes gmv through, incremental | `dbt/models/marts/mart_daily_sales.sql:5-8,19,22` | `incremental_strategy='delete+insert'`, `unique_key='purchase_date'`; `d.gmv,` |
| 9. Final definition | `dbt/models/docs.md:8-11` | ``GMV: the sum of `price` over live (not deleted) items of orders whose status is neither `canceled` nor `unavailable`. Freight is a separate metric`` |
| 9. Column doc points to the same block | `dbt/models/marts/_marts.yml:40-41` | `description: "{{ doc('gmv') }}"` |
| Note: gmv also in mart_seller_performance | `dbt/models/marts/mart_seller_performance.sql:44,53,86` | `seller_gmv as (` ... `coalesce(g.gmv, 0) as gmv,` |

| Arrow labels | same as the d05 rows for Debezium, bronze stream, silver_upsert and dbt on Trino (`../d05-data-flow/facts.md`) | |
| 9. Consumer `marketplace_superset` (exposure depends on mart_daily_sales) | `dbt/models/marts/_exposures.yml:4,34-37` | `name: marketplace_superset`; `depends_on:` ... `ref('mart_daily_sales')` at line 37 |
| 9. Consumer `marketplace_grafana` (exposure depends on mart_daily_sales) | `dbt/models/marts/_exposures.yml:39,47-50` | `name: marketplace_grafana`; `depends_on:` ... `ref('mart_daily_sales')` at line 50 |

Where the type changes: numeric(10,2) to double on the wire (hop 2), double back to decimal(10,2) in
silver (hop 4). The repository states the reason: row fingerprints match at two decimals
(`DECISIONS.md:288-289`).

Consumers: both dbt exposures list `mart_daily_sales` in `depends_on`, so both dashboards read GMV
from this column: `marketplace_superset` (`_exposures.yml:4`, `depends_on` at `:34-37`) and
`marketplace_grafana` (`_exposures.yml:39`, `depends_on` at `:47-50`).

## Gaps

- Skipped on the lineage path, as stated on the diagram: the join to `dim_sellers` for `seller_state`
  (`dbt/models/marts/fct_order_items.sql:22`), the `purchase_date` cast
  (`dbt/models/marts/fct_orders.sql:20`), the incremental date filter of `mart_daily_sales`
  (`dbt/models/marts/mart_daily_sales.sql:23-35`), the order-state CTEs of int_daily_sales.
- The result type of `sum` in Trino (precision of the sum) is not stated in the repository; the
  diagram says "sum over decimal(10,2) values" and does not name a precision.
- Silver contract parsing at `streaming/spark_jobs/contracts.py:80` (wire type check) and the
  quarantine reasons other than `type_mismatch` are not drawn.
- The mart's data refresh is the incremental `delete+insert` by `purchase_date`; the dashboards'
  own SQL over the mart is not traced.

## Layout

One vertical chain of nine hops. Each hop is a zone with the type of the column (colored by layer,
red where the type changes) next to the exact text applied. The two consumers sit at the end of the
chain next to the definition, joined to hop 8 by short edges. Zone labels sit outside the border
(top left); the "Read by" label is short so that no edge crosses it.

## Render

Run from this directory with `d2` v0.9.0 on PATH.

```bash
d2 enterprise.d2 enterprise.svg
d2 --scale 0.3 enterprise.d2 enterprise.png   # preview, about 2300 x 2300 px
d2 --scale 0.3 dark.d2 dark.png               # Telegram variant
```
