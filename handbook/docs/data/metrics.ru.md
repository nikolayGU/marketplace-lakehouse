# Бизнес-метрики { #business-metrics }

Где живут GMV, AOV, доля вовремя и другие метрики и как считается каждая, включая фильтры отмен и мягких удалений. Аудитория: аналитики и бизнес-аналитики.

Определения лежат в одном файле, [`dbt/models/docs.md`](../../../dbt/models/docs.md), как блоки документации dbt (`{% docs <name> %}`). У блоков нет якорей на странице, поэтому таблица называет блок. Эта страница не копирует формулировки: откройте файл и найдите имя блока.

| Метрика | Модель и колонка | Определение (блок в `dbt/models/docs.md`) | Lineage |
|---|---|---|---|
| GMV | `mart_daily_sales.gmv` (читает Grafana); также `mart_seller_performance.gmv`; Superset считает её на `fct_orders` и, для графика по категориям, на `fct_order_items` | [`gmv`](../../../dbt/models/docs.md) | [путь GMV](lineage.md#gmv-step-by-step), [кто его читает](lineage.md#who-reads-it) |
| GMV отменённых | `mart_daily_sales.canceled_gmv` | [`canceled_gmv`](../../../dbt/models/docs.md) | [путь GMV](lineage.md#gmv-step-by-step), та же модель `int_daily_sales` |
| Заказы | `mart_daily_sales.orders_count`, `mart_seller_performance.orders_count`; метрика Superset `orders`, `COUNT(*)` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строки с 34 по 40) | [`orders`](../../../dbt/models/docs.md), область: [`name_scopes`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Дата покупки | `purchase_date` в `fct_orders`, `mart_daily_sales` | [`purchase_date`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Доля вовремя | `mart_delivery_sla.on_time_rate`; также метрика Superset `on_time_rate` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строка 70) | [`on_time_rate`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05), [дата покупки и доля вовремя](lineage.md#purchase-date-and-on-time-rate-d07) |
| Доставленные заказы | `mart_delivery_sla.delivered_orders` | [`delivered_orders`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Среднее число дней доставки | `mart_delivery_sla.avg_delivery_days` | [`avg_delivery_days`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Опоздавшие заказы, доля опозданий | `mart_seller_performance.late_rate` (опоздавшие заказы считаются в модели) | [`late_orders`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Доля отмен | `mart_seller_performance.cancellation_rate` | [`cancellation_rate`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Оценка отзывов | `mart_seller_performance.avg_review_score` | [`review_score`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| AOV | не колонка gold: метрика Superset на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строка 50) | [`aov`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05), источник `fct_orders` |
| Доля стоимости доставки | не колонка gold: метрика Superset на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строка 60) | [`freight_share`](../../../dbt/models/docs.md) | как у AOV |

AOV и долю стоимости доставки считает Superset, как метрики датасета `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строки с 50 по 69). Их определения лежат в `dbt/models/docs.md`, а exposure dbt `marketplace_superset` перечисляет блоки документации в своём описании ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), но ни одна модель gold их не считает, поэтому колонки gold для прослеживания нет. Superset считает и собственный GMV, на `fct_orders` и на `fct_order_items`, с тем же фильтром по статусу, что у витрины.

Несколько из этих метрик зависят от `order_status` (GMV, доля вовремя, доставленные заказы); восемь статусов и переходы, замеченные в той части истории, которую проиграл реплей, описаны в [Состояниях заказа (D13)](../architecture/context.md#order-states-d13).

Одно имя колонки, разная область: `orders_count` и `items_count` в разных витринах значат разное. Прочитайте блок `name_scopes`, прежде чем суммировать по строкам.

## Фильтры { #filters }

Отмены и удалённые позиции отсекает одно выражение, `not i.is_deleted and o.order_status not in ('canceled', 'unavailable')`, в [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) и, для продавцов, в [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql). Удалённые заказы, клиенты и платежи отбрасываются раньше, в [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql) (`where not is_deleted`): в `fct_orders` только живые заказы, колонки `is_deleted` там нет. Удалённые позиции остаются в `fct_order_items` с `is_deleted`, поэтому в своём запросе к этой таблице пишите `not is_deleted`. Отмены в своём запросе отсекайте сами, в обеих таблицах: `order_status not in ('canceled', 'unavailable')`. В `fct_order_items` статус перенесён из `fct_orders`, поэтому там нужны оба фильтра. В `fct_orders` колонка `items_value` уже без удалённых позиций, нужен только фильтр статуса, как в метрике Superset на этом датасете ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), строка 29). GMV отменённых считает все позиции заказов со статусом `canceled`, удалённые тоже; заказы `unavailable` не входят ни в GMV, ни в GMV отменённых.

## Статус { #status }

Implemented: каждая строка выше есть в коде. Verified: тесты dbt и `assert_mart_daily_sales_matches_full_recompute` ([`dbt/tests/`](../../../dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql)). Measured: `dbt build` от 2026-11-20, 0 ошибок, 4 предупреждения ([evidence, Status](../../../docs/evidence.md#status)). Not proven: шаг gold не покрыт smoke-прогоном на чистом клоне ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)).

Сами колонки описаны в [словаре колонок](../reference/columns.md). Следующий переход: [lineage](lineage.md).

## Источники { #sources }

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/README.md](../../../dbt/README.md)
- [README, Business layer](../../../README.md#business-layer)
