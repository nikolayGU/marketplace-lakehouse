# Lineage { #lineage }

Откуда берётся число: путь таблиц через bronze, silver и gold и путь колонки GMV от `order_items.price`. Аудитория: аналитики и инженеры данных.

## Поток данных (D05) { #data-flow-d05 }

[![D05, поток данных по слоям](../diagrams/d05-data-flow/enterprise.svg)](../diagrams/d05-data-flow/enterprise.svg)

Доказательства для каждого узла и ребра: [факты D05](../diagrams/d05-data-flow/facts.md).

Читать сверху вниз, одна зона на слой: таблицы Postgres, топики Kafka, bronze (`cdc_events`, одна таблица только на добавление), семь таблиц silver, представления staging в dbt, промежуточные представления и витрины, затем два дашборда. Подпись на стрелке называет, кто двигает данные, и показана один раз на переход. Пунктирное ребро это incremental watermark витрины `mart_daily_sales` (Incremental watermark в [глоссарии](../start/glossary.md#оркестрация-и-аналитика)): витрина пересобирает только даты, в которых есть заказ из `fct_orders`, обновлённый после `max(source_updated_at)` (`dbt/models/marts/mart_daily_sales.sql:31` (`max`)). Это не watermark Spark из [глоссария](../start/glossary.md). Рёбра к дашбордам повторяют `depends_on` из exposures dbt ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)). Основа: [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow).

## Lineage колонки GMV (D06) { #gmv-column-lineage-d06 }

[![D06, lineage колонки GMV](../diagrams/d06-lineage-gmv/enterprise.svg)](../diagrams/d06-lineage-gmv/enterprise.svg)

Доказательства для каждого перехода: [факты D06](../diagrams/d06-lineage-gmv/facts.md).

Девять переходов в одной цепочке. На каждом показаны тип колонки и точный применённый текст. Тип меняется дважды: `numeric(10,2)` становится числом JSON в потоке, а silver приводит его обратно к `decimal(10,2)`.

### GMV по шагам { #gmv-step-by-step }

1. Источник: `price` в `shop.order_items`, [`oltp/migrations/001_schema.sql`](../../../oltp/migrations/001_schema.sql).
2. Debezium сериализует его как число JSON: [`connect/shop-connector.json`](../../../connect/shop-connector.json).
3. Bronze хранит строку как текст JSON: [`bronze_cdc_ingest.py`](../../../streaming/spark_jobs/bronze_cdc_ingest.py).
4. Silver типизирует его как `decimal(10,2)`, для удаления читая `before`: [`silver_upsert.py`](../../../streaming/spark_jobs/silver_upsert.py), контракт [`order_items.json`](../../../contracts/silver/order_items.json).
5. Представление staging: [`stg_order_items.sql`](../../../dbt/models/staging/stg_order_items.sql).
6. Факт gold: [`fct_order_items.sql`](../../../dbt/models/marts/fct_order_items.sql) пропускает `price` и `is_deleted` насквозь и присоединяет `order_status` из [`fct_orders.sql`](../../../dbt/models/marts/fct_orders.sql), где только живые заказы. Перенесённый статус читают панель Grafana «GMV by category, top 10» ([`marketplace.json`](../../../observability/grafana/dashboards/marketplace.json)) и метрика `gmv` датасета Superset `fct_order_items` ([`fct_order_items.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:26` (`gmv`)), а не шаг 7. Удалённые позиции остаются в `fct_order_items`.
7. Агрегация: [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) суммирует `price` по живым позициям заказов, которые не отменены и не недоступны, по дате покупки и штату продавца. Статус для фильтра берётся прямо из `fct_orders`, соединённого с `fct_order_items` по `order_id`.
8. Витрина: [`mart_daily_sales.sql`](../../../dbt/models/marts/mart_daily_sales.sql), колонка `gmv`.
9. Определение: блок `gmv` в [`dbt/models/docs.md`](../../../dbt/models/docs.md); `mart_seller_performance.gmv` это отдельный расчёт с тем же фильтром ([`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql)).

### Кто его читает { #who-reads-it }

Grafana читает `mart_daily_sales.gmv` для панелей по дням, а её панель «GMV by category, top 10» суммирует `price` по `fct_order_items` с `NOT is_deleted` и тем же фильтром по статусу (оба в [`marketplace.json`](../../../observability/grafana/dashboards/marketplace.json), панель по категориям, `observability/grafana/dashboards/marketplace.json:133` (`is_deleted`)). Superset не читает: его 13 графиков используют датасеты `fct_orders`, `fct_order_items` и `mart_delivery_sla`, а метрик GMV у него две: на `fct_orders`, как `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:26-33` (`gmv`)), для KPI и графика по месяцам, и на `fct_order_items` для графика «Top 10 categories by GMV» (шаг 6). Exposure dbt `marketplace_superset` всё ещё перечисляет `mart_daily_sales` в `depends_on` ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), но ни один график Superset этот датасет не использует. Так что exposure объявляет лишнее, а метрики GMV в Superset следуют тому же правилу, одна из них из другой модели.

## Дата покупки и доля вовремя (D07) { #purchase-date-and-on-time-rate-d07 }

[![D07, lineage даты покупки и доли вовремя](../diagrams/d07-lineage-date/enterprise.svg)](../diagrams/d07-lineage-date/enterprise.svg)

[Факты за схемой](../diagrams/d07-lineage-date/facts.md).

D07 прослеживает `order_purchase_timestamp` от сдвинутой колонки источника до `purchase_date` в `fct_orders` и дальше до `mart_delivery_sla.on_time_rate`. Читатели разные: график Superset `on_time_by_month` читает `mart_delivery_sla`, а `kpi_on_time` и панель Grafana «Delivery SLA by state» читают `fct_orders`. Дата это время бизнеса; `_updated_at` это время обработки и отдельная колонка. На этом пути единственный фильтр по статусу заказа это `is_delivered`, так что недоставленный заказ не входит ни в одну часть доли; статусы описаны в [Состояниях заказа (D13)](../architecture/context.md#order-states-d13). У метрики Superset `on_time_rate` два определения, по одному на датасет (см. [пробелы (Gaps) в фактах D07](../diagrams/d07-lineage-date/facts.md#gaps)).

## Полный граф { #full-graph }

Полный граф dbt и полный lineage колонок строит ручная команда `./build.sh dbt` против Trino; обычная сборка только копирует готовые файлы: [документация dbt и lineage колонок](../reference/dbt-docs.md). Имена и описания колонок по таблицам: [словарь колонок](../reference/columns.md); типов gold в нём нет. Смотрите их в Trino: подключитесь, как в руководстве [Подключиться и читать gold](../guides/query-gold.md), и выполните `describe fct_orders`; она перечисляет колонки с типами (чтение 2026-12-08, первая строка `"order_id","varchar"`).

## Статус { #status }

Implemented: каждый переход это код. Measured: `dbt build` от 2026-11-20, 0 ошибок, 4 предупреждения ([evidence, Status](../../../docs/evidence.md#status)); silver равен источнику по 7 таблицам из 7, `make reconcile`, 2026-10-29 (та же таблица). Равенство silver это заявление проекта об effectively-once, итоговое состояние silver, а не сквозная транзакция ([ARCHITECTURE](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Источники { #sources }

- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/README.md](../../../dbt/README.md)
- [Факты D05](../diagrams/d05-data-flow/facts.md) и [факты D06](../diagrams/d06-lineage-gmv/facts.md): каждый узел и переход с файлом и строкой
