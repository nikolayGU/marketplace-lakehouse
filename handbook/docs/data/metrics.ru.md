# Бизнес-метрики { #business-metrics }

Где живут GMV, AOV, доля вовремя и другие метрики и как считается каждая, включая фильтры отмен и мягких удалений. Аудитория: аналитики и бизнес-аналитики.

Определения лежат в одном файле, [`dbt/models/docs.md`](../../../dbt/models/docs.md), как блоки документации dbt (`{% docs <name> %}`). У блоков нет якорей на странице, поэтому таблица называет блок. Эта страница не копирует формулировки: откройте файл и найдите имя блока.

| Метрика | Модель и колонка | Определение (блок в `dbt/models/docs.md`) | Lineage |
|---|---|---|---|
| GMV | `mart_daily_sales.gmv` (читает Grafana); штат в этой витрине это штат продавца (`dbt/models/marts/mart_daily_sales.sql:14` (`seller_state`)), а GMV по штату покупателя считают по `fct_orders` (`dbt/models/marts/fct_orders.sql:8` (`customer_state`), колонка фильтра дашборда Customer state, см. [Дашборд, Периоды](dashboard.md#periods)); также `mart_seller_performance.gmv`; Superset считает её на `fct_orders` и, для графика по категориям, на `fct_order_items` | [`gmv`](../../../dbt/models/docs.md) | [путь GMV](lineage.md#gmv-step-by-step), [кто его читает](lineage.md#who-reads-it) |
| GMV отменённых | `mart_daily_sales.canceled_gmv` | [`canceled_gmv`](../../../dbt/models/docs.md) | [путь GMV](lineage.md#gmv-step-by-step), та же модель `int_daily_sales` |
| Заказы | `mart_daily_sales.orders_count`, `mart_seller_performance.orders_count`; метрика Superset `orders`, `COUNT(*)` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:34-40` (`orders`)) | [`orders`](../../../dbt/models/docs.md), область: [`name_scopes`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Дата покупки | `purchase_date` в `fct_orders`, `mart_daily_sales` | [`purchase_date`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Доля вовремя | `mart_delivery_sla.on_time_rate`; также метрика Superset `on_time_rate` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:70` (`on_time_rate`)) | [`on_time_rate`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05), [дата покупки и доля вовремя](lineage.md#purchase-date-and-on-time-rate-d07) |
| Доставленные заказы | `mart_delivery_sla.delivered_orders`; также метрика Superset `delivered_orders` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:86` (`delivered_orders`)); метрики этой строки и двух следующих читает график [`delivery_sla.yaml`](../../../docker/superset/dashboards/charts/delivery_sla.yaml) (`docker/superset/dashboards/charts/delivery_sla.yaml:12-16` (`delivered_orders`)) | [`delivered_orders`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Среднее число дней доставки | `mart_delivery_sla.avg_delivery_days`; также метрика Superset `avg_delivery_days` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:102` (`avg_delivery_days`)) | [`avg_delivery_days`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Опоздавшие заказы, доля опозданий | `mart_seller_performance.late_rate` (опоздавшие заказы считаются в модели); также метрика Superset `late_orders` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:94` (`late_orders`)) | [`late_orders`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Доля отмен | `mart_seller_performance.cancellation_rate`; также метрика Superset `cancellation_rate` на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:78` (`cancellation_rate`)); её читают плитка и месячный график дашборда ([`kpi_cancellation_rate.yaml`](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml), `docker/superset/dashboards/charts/kpi_cancellation_rate.yaml:9` (`cancellation_rate`)) | [`cancellation_rate`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| Оценка отзывов | `mart_seller_performance.avg_review_score` | [`review_score`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05) |
| AOV | не колонка gold: метрика Superset на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:50` (`aov`)) | [`aov`](../../../dbt/models/docs.md) | [поток данных](lineage.md#data-flow-d05), источник `fct_orders` |
| Доля стоимости доставки | не колонка gold: метрика Superset на датасете `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:60` (`freight_share`)) | [`freight_share`](../../../dbt/models/docs.md) | как у AOV |

В `mart_seller_performance` одна строка на продавца и месяц (`seller_id`, `purchase_month`; [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql)), поэтому среднее её долей не равно доле по компании. Для доли по компании считайте по `fct_orders`, на нём построены метрики Superset выше. Запрос ниже даёт три разные доли отмен за один период, с 2026-04-01 по 2026-06-30. Запущен 2026-12-08 в 11:04 UTC, только чтение, от пользователя `superset` в `lake_ro.gold`; пример вывода, 2026-12-08 UTC (`fct_orders_rate`, `mean_of_seller_months`, `weighted_by_orders`):

```
select
  cast(1.0 * count_if(order_status = 'canceled') / nullif(count(*), 0) as decimal(8, 4)) as fct_orders_rate,
  (select cast(avg(cancellation_rate) as decimal(8, 4)) from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as mean_of_seller_months,
  (select cast(sum(cancellation_rate * orders_count) / sum(orders_count) as decimal(8, 4))
    from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as weighted_by_orders
from fct_orders
where purchase_date between date '2026-04-01' and date '2026-06-30'
```

```
"0.0039","0.0051","0.0016"
```

Первое значение, 0,39%, это выражение метрики Superset `cancellation_rate`, применённое к `fct_orders`; плитку дашборда не открывали, поэтому совпадение с ней здесь Not proven. Второе, 0,51%, это простое среднее по строкам «продавец и месяц». Третье, 0,16%, взвешивает каждую строку по `orders_count`. Взвешенное значение всё равно ниже первого, потому что витрина продавцов строится от позиций ([`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql), `dbt/models/marts/mart_seller_performance.sql:40-41` (`inner join`)): заказ без строки позиции не попадает ни к одному продавцу. В этом квартале у 43 из 74 отменённых заказов нет ни одной строки позиции, поэтому витрина видит 31 из них, а знаменатель это 19243 строки «продавец и заказ» вместо 18991 заказа. Это показывают два запроса, запущены 2026-12-08 в 11:27 UTC, только чтение, от пользователя `superset` в `lake_ro.gold`; колонки первого: заказы квартала, отменённые, отменённые без строки позиции, все заказы без строки позиции и сумма `orders_count` витрины; второй: отменённые заказы, которые видит витрина, и строки «продавец и заказ»:

```
select count(*) as orders,
  count_if(o.order_status = 'canceled') as canceled,
  count_if(o.order_status = 'canceled' and not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as canceled_without_item_rows,
  count_if(not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as orders_without_item_rows,
  (select sum(orders_count) from mart_seller_performance
    where purchase_month between date '2026-04-01' and date '2026-06-30') as sum_orders_count
from fct_orders o
where purchase_date between date '2026-04-01' and date '2026-06-30'
```

```
"18991","74","43","74","19243"
```

```
select sum(round(cancellation_rate * orders_count)) as canceled_in_mart, sum(orders_count) as seller_orders
from mart_seller_performance
where purchase_month between date '2026-04-01' and date '2026-06-30'
```

```
"31.0","19243"
```

Другие ловушки такого рода: [Оговорки](caveats.md).

AOV и долю стоимости доставки считает Superset, как метрики датасета `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:50-69` (`freight_share`)). Их определения лежат в `dbt/models/docs.md`, а exposure dbt `marketplace_superset` перечисляет блоки документации в своём описании ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), но ни одна модель gold их не считает, поэтому колонки gold для прослеживания нет. Superset считает и собственный GMV, на `fct_orders` и на `fct_order_items`, с тем же фильтром по статусу, что у витрины.

Несколько из этих метрик зависят от `order_status` (GMV, доля вовремя, доставленные заказы); восемь статусов и переходы, замеченные в той части истории, которую проиграл реплей, описаны в [Состояниях заказа (D13)](../architecture/context.md#order-states-d13).

Одно имя колонки, разная область: `orders_count` и `items_count` в разных витринах значат разное. Прочитайте блок `name_scopes`, прежде чем суммировать по строкам.

## Фильтры { #filters }

Отмены и удалённые позиции отсекает одно выражение, `not i.is_deleted and o.order_status not in ('canceled', 'unavailable')`, в [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql) и, для продавцов, в [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql). Удалённые заказы, клиенты и платежи отбрасываются раньше, в [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql) (`where not is_deleted`): в `fct_orders` только живые заказы, колонки `is_deleted` там нет. Удалённые позиции остаются в `fct_order_items` с `is_deleted`, поэтому в своём запросе к этой таблице пишите `not is_deleted`. Отмены в своём запросе отсекайте сами, в обеих таблицах: `order_status not in ('canceled', 'unavailable')`. В `fct_order_items` статус перенесён из `fct_orders`, поэтому там нужны оба фильтра. В `fct_orders` колонка `items_value` уже без удалённых позиций, нужен только фильтр статуса, как в метрике Superset на этом датасете ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml), `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:29` (`items_value`)). GMV отменённых считает все позиции заказов со статусом `canceled`, удалённые тоже; заказы `unavailable` не входят ни в GMV, ни в GMV отменённых.

## Нужна новая метрика или колонка { #need-a-new-metric-or-column }

Сначала опишите запрос словами, до любого SQL. Укажите:

- определение в одном-двух предложениях; для доли числитель и знаменатель;
- зерно: на заказ, на позицию, на день, на продавца и месяц;
- фильтры: какие значения `order_status` учитываются и остаются ли отменённые, `unavailable` и мягко удалённые строки ([Фильтры](metrics.md#filters));
- дату, по которой считается метрика, по умолчанию дата покупки (`purchase_date`);
- колонки источника из [словаря колонок](../reference/columns.md); если колонки нет, так и напишите;
- где метрика будет использоваться: график дашборда, отчёт, разовый вопрос;
- как проверить готовую метрику: ожидаемое значение за известный период или пример заказов с ответом, посчитанным вручную.

Канал подачи заявки (тикет, письмо, форма) задаёт компания. Передайте запрос владельцу данных, который согласует, что значит метрика, и владельцу платформы данных, который согласует всё, что пишется в стенд или в gold ([Процесс изменения](../guides/change-process.md#what-writes-data-and-who-approves)). Это роли, не имена: компания подставляет в них своих людей. Дальше инженер идёт по руководству [Добавить модель dbt, метрику или колонку gold](../guides/add-dbt-model.md): блок документации, модель, YAML с тестами и, если нужно дашборду, метрика Superset.

## Статус { #status }

Implemented: каждая строка выше есть в коде. Verified: тесты dbt и `assert_mart_daily_sales_matches_full_recompute` ([`dbt/tests/`](../../../dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql)). Measured: `dbt build` от 2026-11-20, 0 ошибок, 4 предупреждения ([evidence, Status](../../../docs/evidence.md#status)). Not proven: шаг gold не покрыт smoke-прогоном на чистом клоне ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)).

Сами колонки описаны в [словаре колонок](../reference/columns.md). Следующий переход: [lineage](lineage.md).

## Источники { #sources }

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/README.md](../../../dbt/README.md)
- [README, Business layer](../../../README.md#business-layer)
