# erd-silver: facts

Purpose: logical data model of the 7 business silver tables of `lake.silver`; `quarantine` and `orders_per_minute` are not shown (the title says so), with keys, relations and the technical columns. Level: logical model, not physical (no partitioning or file layout). Paths are relative to the repository root.

## Tables and columns

Business columns and types come from `x-silver-type` in each contract. All 7 tables get the same 3 technical columns from `METADATA` (`streaming/spark_jobs/silver_upsert.py:29`): `_is_deleted boolean`, `_last_lsn bigint`, `_updated_at timestamp`. No other technical column exists: `ensure_table` fails when the table has any column outside contract plus `METADATA` (`silver_upsert.py:206-213`). `silver.quarantine` and `silver.orders_per_minute` are separate tables, not in the 7 (`silver_upsert.py:58-75`, `ARCHITECTURE.md:91-94`).

| Table | Primary key (merge key) | Columns on the diagram | Evidence |
|---|---|---|---|
| customers | customer_id | customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state (all string) | `contracts/silver/customers.json` `"x-primary-key": ["customer_id"]`; source `oltp/migrations/001_schema.sql:7-13` |
| sellers | seller_id | seller_id, seller_zip_code_prefix, seller_city, seller_state (string) | `contracts/silver/sellers.json`; `001_schema.sql:15-20` |
| products | product_id | product_id, product_category_name (string), product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm (int) | `contracts/silver/products.json`; `001_schema.sql:22-32` (the `lenght` typo is kept on purpose, `001_schema.sql:1-3`) |
| orders | order_id | order_id, customer_id, order_status (string); order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date (timestamp_ntz) | `contracts/silver/orders.json`; `001_schema.sql:34-49` |
| order_items | order_id, order_item_id | order_id, product_id, seller_id (string); order_item_id (int); shipping_limit_date (timestamp_ntz); price, freight_value (decimal(10,2)) | `contracts/silver/order_items.json` `"x-primary-key": ["order_id", "order_item_id"]`; `001_schema.sql:51-60` |
| payments | order_id, payment_sequential | order_id, payment_type (string); payment_sequential, payment_installments (int); payment_value (decimal(10,2)) | `contracts/silver/payments.json`; `001_schema.sql:62-72` |
| reviews | review_id, order_id | review_id, order_id, review_comment_title, review_comment_message (string); review_score (int); review_creation_date, review_answer_timestamp (timestamp_ntz) | `contracts/silver/reviews.json` ("review_id repeats across orders in the source, so the key is the pair"); `001_schema.sql:74-86` |

All columns are on the diagram, so nothing is moved to this file.

Type mapping: `contracts/README.md:25-30` (`integer, smallint` to `int`, `numeric(p, s)` to `decimal(p,s)`, `timestamp` to `timestamp_ntz`). Technical columns: `_last_lsn` is the Debezium `source.lsn` of the newest applied event (`silver_upsert.py:96`) and the merge guard (`:158`); `_is_deleted` is `op == "d"` (`:95`), "Deletes are soft" (`ARCHITECTURE.md:85`, ADR-009 index line `DECISIONS.md:17`); `_updated_at` is `current_timestamp()` at processing time (`silver_upsert.py:149`; `AGENTS.md`: "`_updated_at` это время обработки").

## Relations (crow's foot)

Parent side is exactly one, child side is many. Cardinality follows `NOT NULL` on the source FK column (all child FK columns are `not null`, so the parent side is "one required"). Whether a child may have zero rows is not enforced anywhere, so the many side is drawn as the plain crow's foot of the D2 `cf-many` shape.

| Relation | Source foreign key |
|---|---|
| customers 1 : N orders (`orders.customer_id`) | `oltp/migrations/001_schema.sql:36` `customer_id varchar(32) not null references shop.customers (customer_id)` |
| orders 1 : N order_items (`order_id`) | `001_schema.sql:52` `references shop.orders (order_id)` |
| products 1 : N order_items (`product_id`) | `001_schema.sql:54` `references shop.products (product_id)` |
| sellers 1 : N order_items (`seller_id`) | `001_schema.sql:55` `references shop.sellers (seller_id)` |
| orders 1 : N payments (`order_id`) | `001_schema.sql:63` `references shop.orders (order_id)` |
| orders 1 : N reviews (`order_id`) | `001_schema.sql:78` `references shop.orders (order_id)` |

`order_id` is part of the composite key in `order_items`, `payments` and `reviews`, so on the diagram it is marked `PK, FK`.

## Are foreign keys enforced?

- Source (Postgres): yes, the six `references` clauses above and the `primary key` clauses.
- Silver (Iceberg): no constraint is created. The DDL is `create table ... ({column_ddl}, {metadata_ddl}) using iceberg ... tblproperties` (`streaming/spark_jobs/silver_upsert.py:202-205`), with no `primary key` or `references`. The primary key is only the `ON` clause of the MERGE (`:157`). Silver rows are written table by table, "a reader can see `order_items` merged before `orders`" (`ARCHITECTURE.md:147-148`), so a child can briefly lack its parent. The statement that Iceberg itself has no FK enforcement is general knowledge, not a repo fact; the repo evidence is that silver declares none.
- Deleted parents: deletes are soft (`_is_deleted`) and consumers filter them (`AGENTS.md` "Инварианты данных", D4), so the logical link survives a deleted parent.

## Gaps

- ADR-009 (soft deletes) has no body in `DECISIONS.md`, only an index line (`DECISIONS.md:17`); the delete behaviour is taken from `ADR-021` and the code.
- `docs` do not state anywhere that silver FKs are logical only; the diagram says it, based on the DDL above.
- The label of the orders to order_items relation is shortened to "items" so it no longer sits on the orders table; the lines end on the right columns.
- The "dark look" follows the reference's palette only loosely: D2 theme 200 (Dark Mauve), no dotted grid, no key icons.

## Render

From this folder, plain `d2` v0.9.0. Theme and the ELK layout engine are set in the `d2-config` block of the file.

```bash
d2 erd-silver.d2 erd-silver.svg
d2 --scale 0.3964 erd-silver.d2 erd-silver.png
```

The PNG is 2002 x 2062 px. Measured with `/usr/bin/time -f "%e s, %M KB"`: SVG 0.10 s, 40424 KB; PNG 0.25 s, 52584 KB.
