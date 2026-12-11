# ERD { #erd }

Диаграммы сущностей и связей: silver с семью таблицами, ключами и техническими колонками, а также витрины gold. Аудитория: аналитики и инженеры данных.

## Silver (D08) { #silver-d08 }

[![D08, ERD silver](../diagrams/d08-erd-silver/enterprise.svg)](../diagrams/d08-erd-silver/enterprise.svg)

Доказательства для каждой таблицы, ключа и связи: [факты D08](../diagrams/d08-erd-silver/facts.md).

## Gold (D09) { #gold-d09 }

[![D09, ERD gold](../diagrams/d09-erd-gold/enterprise.svg)](../diagrams/d09-erd-gold/enterprise.svg)

Доказательства для каждой таблицы и связи: [факты D09](../diagrams/d09-erd-gold/facts.md).

## Как читать диаграммы { #how-to-read-the-diagrams }

**Ключи и связи логические.** Семь таблиц silver повторяют семь таблиц источника, а связи на D08 это внешние ключи схемы источника (`oltp/migrations/001_schema.sql`). Silver это таблица Iceberg, которую пишет слияние MERGE: её DDL не объявляет `primary key` и `references`, а ключ это только условие `ON` в MERGE (`streaming/spark_jobs/silver_upsert.py`). Silver коммитит таблицу за таблицей, поэтому читатель может ненадолго увидеть `order_items` уже слитыми, а `orders` ещё нет ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)). В gold связи проверяют тесты dbt `relationships` на `fct_orders` и `fct_order_items` ([`dbt/models/marts/_core.yml`](../../../dbt/models/marts/_core.yml)), а не хранилище.

**Технические колонки.** В каждой таблице silver поверх контракта есть три колонки: `_is_deleted` (флаг мягкого удаления), `_last_lsn` (позиция в журнале Debezium самого нового применённого события, защита слияния) и `_updated_at` (время обработки, а не время события заказа). Они перечислены по таблицам в [словаре колонок](../reference/columns.md) и в [контрактах данных](../reference/contracts.md).

**Где gold их отфильтровывает.** В silver удаления мягкие, фильтрует потребитель. Staging сохраняет `is_deleted` ([`stg_orders.sql`](../../../dbt/models/staging/stg_orders.sql)); модели сущностей отбрасывают удалённые строки ([`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql), [`dim_products.sql`](../../../dbt/models/marts/dim_products.sql), [`dim_sellers.sql`](../../../dbt/models/marts/dim_sellers.sql), [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql)). `fct_order_items` намеренно оставляет удалённые позиции с флагом `is_deleted`, потому что GMV отменённых заказов их считает ([`fct_order_items.sql`](../../../dbt/models/marts/fct_order_items.sql)). `_updated_at` никогда не бизнес-дата: витрины берут дату покупки ([`dbt/models/docs.md`](../../../dbt/models/docs.md), блок `purchase_date`).

Статус: Implemented (код и тесты dbt), Verified тестом `assert_gold_has_no_deleted_entities` ([`dbt/tests/assert_gold_has_no_deleted_entities.sql`](../../../dbt/tests/assert_gold_has_no_deleted_entities.sql)). Measured: последний `dbt build`, 2026-11-20, 0 ошибок, 4 предупреждения ([evidence, Status](../../../docs/evidence.md#status)). Метки статуса следуют `done` и `measured` с той страницы.

Дальше: [бизнес-метрики](metrics.md) и [lineage](lineage.md).

## Источники { #sources }

- [contracts/README.md](../../../contracts/README.md)
- [dbt/README.md](../../../dbt/README.md)
- [dbt/models/marts/_core.yml](../../../dbt/models/marts/_core.yml)
- [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
