# ERD

Entity relationship diagrams: silver with its seven tables, keys and technical columns, and the gold marts. Audience: analysts and data engineers.

## Silver (D08)

[![D08, silver ERD](../diagrams/d08-erd-silver/enterprise.svg)](../diagrams/d08-erd-silver/enterprise.svg)

Evidence for every table, key and relation: [facts of D08](../diagrams/d08-erd-silver/facts.md).

## Gold (D09)

[![D09, gold ERD](../diagrams/d09-erd-gold/enterprise.svg)](../diagrams/d09-erd-gold/enterprise.svg)

Evidence for every table and relation: [facts of D09](../diagrams/d09-erd-gold/facts.md).

## How to read the diagrams

**Keys and relations are logical.** The seven silver tables mirror the seven source tables, and the relations on D08 are the foreign keys of the source schema (`oltp/migrations/001_schema.sql`). Silver is an Iceberg table written by a MERGE: its DDL declares no `primary key` or `references`, and the key is only the `ON` clause of the MERGE (`streaming/spark_jobs/silver_upsert.py`). Silver commits table by table, so a reader can briefly see `order_items` merged before `orders` ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)). In gold the links are checked by dbt `relationships` tests on `fct_orders` and `fct_order_items` ([`dbt/models/marts/_core.yml`](../../../dbt/models/marts/_core.yml)), not by the storage.

**Technical columns.** Every silver table carries three columns on top of the contract: `_is_deleted` (soft delete flag), `_last_lsn` (the Debezium log position of the newest applied event, the MERGE guard) and `_updated_at` (processing time, not the time of the order event). They are listed per table in the [column dictionary](../reference/columns.md) and in the [data contracts](../reference/contracts.md).

**Where gold filters them.** Deletes are soft in silver and the consumer filters them. Staging keeps `is_deleted` ([`stg_orders.sql`](../../../dbt/models/staging/stg_orders.sql)); the entity models drop deleted rows ([`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql), [`dim_products.sql`](../../../dbt/models/marts/dim_products.sql), [`dim_sellers.sql`](../../../dbt/models/marts/dim_sellers.sql), [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql)). `fct_order_items` keeps deleted items on purpose, with the `is_deleted` flag, because canceled GMV counts them ([`fct_order_items.sql`](../../../dbt/models/marts/fct_order_items.sql)). `_updated_at` is never a business date: marts use the purchase date ([`dbt/models/docs.md`](../../../dbt/models/docs.md), block `purchase_date`).

Status: Implemented (code and dbt tests), Verified by the test `assert_gold_has_no_deleted_entities` ([`dbt/tests/assert_gold_has_no_deleted_entities.sql`](../../../dbt/tests/assert_gold_has_no_deleted_entities.sql)). Measured: the last `dbt build`, 2026-11-20, 0 errors, 4 warnings ([evidence, Status](../../../docs/evidence.md#status)). Status labels follow `done` and `measured` of that page.

Next: [business metrics](metrics.md) and [lineage](lineage.md).

## Sources

- [contracts/README.md](../../../contracts/README.md)
- [dbt/README.md](../../../dbt/README.md)
- [dbt/models/marts/_core.yml](../../../dbt/models/marts/_core.yml)
- [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
