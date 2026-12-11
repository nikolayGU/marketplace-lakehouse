# Урок 2. Источник: заказ в Postgres, реплей, сдвиг дат

Уровень: базовый

Вид: короткий

Нужно знать: [урок 1](01-platform.md)

Цель: объяснить, откуда в платформе берутся заказы, как реплей пишет их в Postgres и почему даты витрин считаются от `order_purchase_timestamp`.

## Что происходит и почему так

Источник это схема `shop` в Postgres. Семь таблиц, ключи заданы в [`oltp/migrations/001_schema.sql`](../../../oltp/migrations/001_schema.sql): `customers`, `sellers`, `products` (по одному ключу), `orders` (`order_id`), `order_items` (`order_id`, `order_item_id`), `payments` (`order_id`, `payment_sequential`) и `reviews` (`review_id`, `order_id`). Позиции, платежи и отзывы ссылаются на заказ внешним ключом. Составные ключи важны дальше: по ним Debezium задаёт ключ сообщения в Kafka, а silver сливает строки.

Своих данных интернет-магазина нет, а синтетика даёт равномерные распределения и бессмысленные графики. Поэтому по [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay) в Postgres загружается реальный датасет Olist, и не разовой выгрузкой: 80% истории кладётся сразу итоговыми строками, остальные 20% реплеер проигрывает на виртуальных часах как настоящие `INSERT`, `UPDATE` и `DELETE`: заказ создан, одобрен, отправлен, доставлен или отменён, отзыв добавлен или удалён ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)). Шаги реплея исполняет `Replayer.execute` `oltp/replayer/replay.py:155` (`execute`). Для платформы это настоящий поток изменений, а не пакетная выгрузка: Debezium читает WAL и видит каждый `INSERT`, `UPDATE` и `DELETE` реплеера, в том числе удаления (как именно: [урок 3](03-cdc.md)).

Даты в Olist старые, поэтому загрузчик сдвигает все даты на одну константу: последняя покупка полной истории приходится на момент начальной загрузки. Константу считает `oltp/replayer/load.py:225` (`now()`), применяет `oltp/replayer/load.py:165` (`shift_staging`). Определение в блоке `purchase_date` файла [`dbt/models/docs.md`](../../../dbt/models/docs.md). Одна константа сохраняет все интервалы между событиями. Реплей проиграл не всю историю, поэтому данные заканчиваются раньше сегодняшнего дня ([глоссарий, «Время и даты»](../start/glossary.md#время-и-даты)).

Даты витрин считаются от `order_purchase_timestamp`, это время бизнеса. Колонка `_updated_at` это время обработки: момент, когда silver слил строку. Заказ меняется через дни после покупки, и по `_updated_at` он «переехал» бы на день слияния. Поэтому `fct_orders` берёт `purchase_date` из `order_purchase_timestamp` `dbt/models/marts/fct_orders.sql:20` (`purchase_date`), а `mart_daily_sales` пересчитывает все даты покупки, у которых заказ менялся после отметки прошлого запуска (`max(source_updated_at)`, в ADR-030 это watermark витрины, не watermark Spark из [урока 5](05-spark-bronze.md); [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)).

Реплей это запись в источник и расход ограниченного бюджета реплея (`make replay-burst`, `make replay-start`, `make replay-live`, [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)). В этом уроке он только описан: запускается с согласия владельца стенда.

## Схема

D12 показывает процесс заказа как BPMN: создан, одобрен, отправлен, доставлен, отменён. Интерактивный вид и пояснение: [Процесс заказа (D12)](../architecture/context.md#order-process-d12), статичная картинка: [схема D12 целиком](../diagrams/d12-order-process/order-process.svg).

D13 показывает состояния заказа и переходы, которые реплеер проиграл на 20% истории. Остальные 80% загружены сразу с итоговым статусом, переходов у них нет. Диаграмма и пояснение: [Состояния заказа (D13)](../architecture/context.md#order-states-d13).

Читайте обе так: D12 это бизнес-процесс, D13 это то, что реально лежит в колонке `order_status` источника, и именно эти изменения уходят дальше по цепочке.

## Команды на чтение

Только `select`, ничего не пишут. Вывод снят 04.12.2026, время UTC указано в первой строке каждого блока. Сеанс `make psql` открывается суперпользователем источника и позволяет писать, поэтому первой командой выполните `set default_transaction_read_only = on;` (случайная запись будет отклонена) и набирайте только `select` ([Безопасный первый запуск](../start/first-run.md)). Запросы набраны в сеансе `make psql`, вывод дословный.

Последний заказ источника:

```
04.12.2026 17:04 UTC
$ make psql
select order_id, order_status, order_purchase_timestamp from shop.orders order by order_purchase_timestamp desc limit 1;
             order_id             | order_status |  order_purchase_timestamp
----------------------------------+--------------+----------------------------
 569cb3533c4e55e00e6194974c746ec0 | approved     | 2026-07-18 04:47:13.898404
(1 row)
```

Границы дат покупки:

```
04.12.2026 17:04 UTC
$ make psql
select min(order_purchase_timestamp), max(order_purchase_timestamp) from shop.orders;
            min             |            max
----------------------------+----------------------------
 2024-08-09 21:19:40.898404 | 2026-07-18 04:47:13.898404
(1 row)
```

Таблицы служебной схемы реплеера:

```
04.12.2026 17:04 UTC
$ make psql
select table_name from information_schema.tables where table_schema = 'replay' order by 1;
 table_name
-------------
 order_items
 orders
 payments
 reviews
 schedule
 state
(6 rows)
```

## Самопроверка

- Предскажите максимум `order_purchase_timestamp` до запроса: дата должна совпасть с последней датой `mart_daily_sales` из [урока 1](01-platform.md), потому что витрина считает дату от покупки. Это верно, если `dbt_build` отработал после последнего слияния silver; если нет, это и есть отставание gold из [урока 9](09-downstream.md).
- Предскажите, что покажет `max(_updated_at)` в silver по сравнению с `max(order_purchase_timestamp)`. Ответ: `_updated_at` это время слияния, оно позже, и по нему даты витрин считать нельзя. Проверка (Trino, каталог `lake_ro`, 04.12.2026 17:23 UTC): `select max(_updated_at), max(order_purchase_timestamp) from lake_ro.silver.orders` дала `2026-11-06 16:20:23.248121 UTC` и `2026-07-18 04:47:13.898000`.
- Почему в схеме `replay` есть `state`? Сверьте с `oltp/replayer/state.py:54` (`shift`): там хранится константа сдвига.

## Вопросы

1. Почему для платформы взят реплей Olist, а не генератор синтетики ([ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay))?
2. Что даёт сдвиг дат на одну константу и что он не меняет?
3. Почему `_updated_at` нельзя брать как дату покупки?
4. Чем бизнес-процесс D12 отличается от состояний D13?
5. Что реплей даёт CDC такого, чего не даст разовая выгрузка: [interview notes, Kafka and CDC](../../../docs/interview-notes.md#kafka-and-cdc).

## Ссылки

- [Урок 1](01-platform.md), [Глоссарий](../start/glossary.md)
- [Контекст и границы](../architecture/context.md), [Бизнес-метрики](../data/metrics.md)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)
- [001_schema.sql](../../../oltp/migrations/001_schema.sql), [dbt/models/docs.md](../../../dbt/models/docs.md)
