# Оговорки данных и почему число не сходится { #data-caveats-and-why-a-number-does-not-match }

Известные особенности данных в gold и порядок проверки, когда ваше число не совпало с дашбордом или с источником. Аудитория: аналитики, BI-аналитики и бизнес-аналитики. Каждое число ниже получено запросом на стенде; запросы с выводом собраны в конце страницы. Два числа взяты из репозитория, и текст это говорит.

## Границы данных { #data-boundaries }

| Граница | Что значит для числа | Источник |
|---|---|---|
| Диапазон истории | Покупки идут с 2024-08-09 по 2026-07-18, 96358 живых заказов ([Запрос 1](caveats.md#query-1-history-range)). Даты сдвинуты на константу так, что последняя покупка полной истории источника приходится на день первичной загрузки. Реплей проиграл не всё, поэтому данные кончаются 2026-07-18. Первые месяцы почти пустые: 4 заказа в 2024-08, ни одного в 2024-10, 1 в 2024-11 ([Запрос 7](caveats.md#query-7-first-months)). График `GMV by month, R$` показывает месяцы 2025-07 по 2026-06, а его линия `1 year ago` показывает те же месяцы годом раньше (`docker/superset/dashboards/charts/daily_sales.yaml:49` (`1 year ago`)). На точках 2025-07 по 2025-12 эта линия показывает почти пустые месяцы 2024 года и базой для сравнения там не служит. На точках 2026-01 по 2026-06 она показывает 2025 год: сравнивайте с 2026-01. См. [Дашборд](dashboard.md#charts). | [блок `purchase_date`](../../../dbt/models/docs.md) |
| Сдвиг дат | Даты сдвинуты на один постоянный интервал: `now()` на момент загрузки минус последняя покупка исходной истории (`oltp/replayer/load.py:225` (`max(order_purchase_timestamp)`)). Для одной загрузки он постоянен, у каждой загрузки свой. На этом стенде это 2896 целых дней, поле `shift_days` вывода `make replay-status` (`oltp/replayer/__main__.py:40` (`shift_days`), прочитано 2026-12-11). На другом стенде своя величина; её показывает та же команда. | [Процесс заказа (D12)](../architecture/context.md#order-process-d12) |
| Загруженная часть и проигранная часть | 80% истории загружено сразу с итоговым статусом каждого заказа. Остальные 20% проиграны как настоящие изменения. Переходы статусов есть только у проигранной части. | [Процесс заказа (D12)](../architecture/context.md#order-process-d12), [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow) |
| Время без часового пояса | Время в источнике наивное: Debezium передаёт миллисекунды эпохи наивного значения, часовой пояс не выдумывается. В gold `order_purchase_timestamp` имеет тип `timestamp(6)`, а пояс есть только у колонок времени обработки, `updated_at` и `mart_daily_sales.source_updated_at` ([Запрос 6](caveats.md#query-6-column-types)). | [`contracts/README.md`](../../../contracts/README.md) |
| Даты витрин | Дата в витрине это дата покупки, а не время обработки строки. | [блок `purchase_date`](../../../dbt/models/docs.md) |

## Известные особенности { #known-quirks }

| Что | Сколько | Почему | Что делать |
|---|---|---|---|
| `payment_value` не равен позициям плюс доставка | 297 заказов (не отменённые и не `unavailable`), больше 1000 роняют сборку | Особенность исходных данных; проверка только предупреждает | Выручку берите по позициям (GMV). `payment_value` используйте как оплаченную сумму и ждите, что эти заказы разойдутся. Тест: [assert_payments_match_order_value](../../../dbt/tests/assert_payments_match_order_value.sql) |
| Доставлен раньше, чем перевозчик получил заказ | 23 заказа, больше 100 роняют сборку | Особенность исходных данных | Исключайте их из любого интервала от перевозчика до клиента. Тест: [assert_delivered_not_before_carrier](../../../dbt/tests/assert_delivered_not_before_carrier.sql) |
| Заказ без живой позиции | 793 заказа: у 751 позиций не было никогда, у 42 все позиции потеряны при отмене (42 это 793 минус 751) | Заказы бывают до позиций и без них | Все 793 входят в `fct_orders` и в `dim_customers.orders_count` и не добавляют GMV. 751 заказ без единой позиции лежит в штате `unknown` у `mart_daily_sales` ([Запрос 2](caveats.md#query-2-the-quirks)), отсутствует в `mart_seller_performance` и теряется при любом join к `fct_order_items`. 42 заказа остаются в штатах и у продавцов своих удалённых позиций. См. [`_core.yml`](../../../dbt/models/marts/_core.yml) |
| Заказ застрял в `shipped` | Сейчас в `shipped` 2693 заказа: 1522 куплены с 2026-07-01, 280 куплены с 2026-04-01 по 2026-06-30, 891 куплены до 2026-04-01 ([Запрос 9](caveats.md#query-9-shipped-orders-by-purchase-date)) | История части заказов заканчивается на `shipped`: 154 заказа с путём created, approved, shipped измерены на расписании реплея в источнике 2026-11-27 ([факты D13](../diagrams/d13-order-states/facts.md)). Входят ли они в эти 2693, неизвестно. Месяц после якоря на конце данных ещё не закончен | У них нет даты доставки, поэтому они ни в доле вовремя, ни в опозданиях. В последнем месяце ждите много заказов, ещё не доставленных, и сравнивайте месяцы до якоря. См. [Состояния заказа (D13)](../architecture/context.md#order-states-d13) |
| Мягко удалённая позиция | 53 позиции, все в заказах `canceled` | Удаление это флаг, а не удалённая строка | `fct_order_items` хранит их с `is_deleted`: пишите `not is_deleted`. В `fct_orders` такой колонки нет, там только живые заказы. См. [Фильтры](metrics.md#filters) |
| Доставлен без даты доставки | 8 из 90856 заказов `delivered` ([Запрос 2](caveats.md#query-2-the-quirks)) | Особенность исходных данных | Считается доставленным и не вовремя, в среднее дней доставки не входит, опозданием не считается. См. [`on_time_rate`](../../../dbt/models/docs.md) |

## Счётчики с разным охватом { #counters-with-different-scope }

Все четыре считают заказы, а суммы у них разные ([Запрос 3](caveats.md#query-3-orders-counted-four-ways)). Восемь статусов в [Запросе 8](caveats.md#query-8-orders-by-status). Прочтите [блок `name_scopes`](../../../dbt/models/docs.md), прежде чем складывать строки.

| Колонка | Какие статусы входят | Считается по | Сумма по таблице |
|---|---|---|---|
| строки `fct_orders` | все восемь, удалённые заказы исключены | заказ | 96358 |
| `mart_daily_sales.orders_count` | все восемь, `canceled` и `unavailable` тоже | дата покупки и штат продавца, поэтому заказ с продавцами из двух штатов считается дважды | 96849 |
| `mart_seller_performance.orders_count` | все восемь, `canceled` и `unavailable` тоже; заказа без позиций нет | продавец и месяц покупки, удалённые позиции учтены | 96894 |
| `dim_customers.orders_count` | все восемь, `canceled` и `unavailable` тоже | человек (`customer_unique_id`) | 96358 |
| `dim_customers.is_repeat` | `orders_count > 1`, поэтому отменённый заказ делает человека повторным | человек | 2883 повторных; 2802, если исключить отменённые и `unavailable` ([Запрос 4](caveats.md#query-4-repeat-customers)) |

Где считается каждый счётчик:

- [`int_orders_enriched.sql`](../../../dbt/models/intermediate/int_orders_enriched.sql): строки `fct_orders`
- [`int_daily_sales.sql`](../../../dbt/models/intermediate/int_daily_sales.sql): `mart_daily_sales.orders_count`
- [`mart_seller_performance.sql`](../../../dbt/models/marts/mart_seller_performance.sql): `mart_seller_performance.orders_count`
- [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql): `dim_customers.orders_count`, `dim_customers.is_repeat`

Ни один из этих счётчиков заказов не исключает `canceled` и `unavailable`. Их исключают GMV и меры с тем же фильтром: `items_count` и `freight_value` у `mart_daily_sales` (в `fct_orders` они покрывают заказы любого статуса, см. [блок `name_scopes`](../../../dbt/models/docs.md)) и метрики Superset `paid_orders`, `aov`, `freight_share` и `in_transit_orders`, см. [Фильтры](metrics.md#filters). `mart_seller_performance.orders_count` это ещё и знаменатель `cancellation_rate`, поэтому отменённые заказы стоят по обе стороны этой доли.

## Когда число не сходится { #when-a-number-does-not-match }

Проверяйте по порядку. Остановитесь на первом шаге, который объясняет разницу.

1. Какой дашборд: Superset или Grafana. В Grafana есть дашборд `Marketplace` с тем же именем, и его панели считают всю историю, без фильтра Period, а GMV берут из разных таблиц. См. [дашборд Grafana с тем же именем](dashboard.md#the-grafana-dashboard-with-the-same-name). Затем период. Сравнивайте одни и те же даты. У дашборда свой фильтр периода, см. [страницу дашборда](dashboard.md#periods). Дата в витрине это дата покупки, а данные кончаются 2026-07-18.
2. Фильтры. Фильтр GMV: `not is_deleted and order_status not in ('canceled', 'unavailable')`, см. [Фильтры](metrics.md#filters) и [Подключиться и читать gold](../guides/query-gold.md). В `fct_orders` колонки `is_deleted` нет; для счёта заказов добавьте только фильтр статуса, если он нужен.
3. Зерно. Строка витрины это группа (штат продавца и дата, продавец и месяц, штат клиента и месяц), а не заказ. Суммы `orders_count` по штатам или продавцам больше числа заказов, см. таблицу выше. Заказы считайте через `count(*)` по `fct_orders`. Доля в строке витрины это доля этой строки: среднее `cancellation_rate` по строкам продавец-месяц не равно доле компании, см. три доли отмен на странице [Бизнес-метрики](metrics.md).
4. Свежесть. График может отставать от gold на 300 с ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). Время последней сборки gold даёт [Запрос 5](caveats.md#query-5-last-gold-build). Как выполнять такие чтения: [Подключиться и читать gold, насколько свежие данные](../guides/query-gold.md).
5. Источник против silver. Если gold верен, а число из источника другое, инженер запускает `make reconcile` на стенде. Аналитик передаёт случай инженеру или владельцу платформы данных вместе с отчётом ниже. Команда сверяет источник и silver по семи таблицам, см. [Reconciliation: source against silver](../../../docs/evidence.md#reconciliation-source-against-silver) и [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands).
6. Известная особенность. Поищите заказ в [Известных особенностях](caveats.md#known-quirks).
7. Ничто выше не объясняет. К владельцу данных идите, если вопрос в том, что значит метрика, к владельцу платформы данных, если данные расходятся. Кто что согласует: [Процесс изменений](../guides/change-process.md#what-writes-data-and-who-approves).

### Что написать в отчёте о расхождении { #what-to-write-in-a-discrepancy-report }

Отправьте эти пункты владельцу платформы данных. Каждый избавляет от встречного вопроса.

- Дашборд и график или плитку по названию, и какой инструмент: Superset или Grafana.
- Значения фильтров Period и Customer state, или «нет».
- Число, которое вы видите, и время, когда вы на него смотрели.
- Число, которое вы ожидали, и откуда оно: отчёт, запрос, источник.
- Время последней сборки gold из [Запроса 5](caveats.md#query-5-last-gold-build).
- Какие шаги выше вы прошли и что дал каждый.
- Для месяца начиная с `cutoff` так и напишите: он может измениться, см. [Могут ли измениться прошлые месяцы](caveats.md#can-past-months-change).

## Могут ли измениться прошлые месяцы { #can-past-months-change }

Только месяцы начиная с `cutoff` и только пока идёт реплей. Начальная загрузка вставила каждый заказ с покупкой не позже `cutoff` сразу с итоговым статусом (`oltp/replayer/load.py:5` (`initial load`), `oltp/replayer/load.py:179` (`order_purchase_timestamp <= %s`)), и в расписание реплея эти заказы не входят. Поэтому месяцы до месяца `cutoff` от реплея не меняются, а их открытые заказы несут итоговый статус источника, это не заказы, которые ещё в пути.

На этом стенде `cutoff` равен `2026-04-28 18:08:52.898404` (поле `cutoff` вывода `make replay-status`, `oltp/replayer/__main__.py:37` (`cutoff`), прочитано 2026-12-11; сдвиг дат даёт каждому времени долю секунды, и последний из 79553 заказов начальной загрузки куплен в `2026-04-28 18:08:52.898`, поэтому в запросе пишите `cutoff` целиком), так что могут меняться месяцы с 2026-04; в 2026-04 есть обе части.

Новая начальная загрузка стенда меняет всё: даты сдвигаются заново, и `cutoff` уходит вместе с ними. Реплей пишет смены статусов у заказов с покупкой после `cutoff`, поэтому месяц, казавшийся законченным, может сдвинуться. Меняются три вещи:

- GMV месяца падает, когда один из его заказов отменён, потому что GMV не включает `canceled`.
- Доля вовремя за месяц меняется, когда приходит доставка заказа, который был в `shipped`.
- Счётчики статусов меняются по мере того, как заказы идут дальше.

Каждая сборка gold пересоздаёт `fct_orders` целиком, потому что витрины это таблицы (`dbt/dbt_project.yml:26` (`+materialized: table`)). `mart_daily_sales` инкрементальна: она пересчитывает каждую дату покупки, у которой есть заказ, изменившийся после её прошлого запуска, сразу со всеми штатами продавцов этой даты (`dbt/models/marts/mart_daily_sales.sql:30` (`updated_at`)).

Сдвинуться могут заказы двух видов. Открытые заказы после `cutoff`, то есть в `created`, `approved`, `invoiced`, `processing` или `shipped` ([Запрос 10](caveats.md#query-10-open-orders-by-purchase-month), по месяцам, и разбивка по `cutoff` под ним), могут сменить статус. Заказы, которые реплей ещё не вставил, в озере отсутствуют совсем и добавят GMV и счётчики ([Запрос 11](caveats.md#query-11-orders-the-replay-has-not-inserted-yet)). На 2026-12-11 открытых заказов 4337: 2802 куплены после `cutoff` и ещё могут сдвинуться, 1535 куплены не позже него и хранят статус источника. 2555 из 4337 куплены в 2026-07. У 3083 клиентов в silver ещё нет заказа: их заказы впереди, все куплены позже часов реплея (2026-07-18 06:02:03 на 2026-12-11), поэтому 2026-07 вырастет, а следующие месяцы появятся. Реплей сейчас не идёт, поэтому данные стоят, пока он не запустится снова.

## Чего в gold нет { #what-gold-does-not-have }

В gold восемь таблиц ([словарь колонок](../reference/columns.md)). Этого в них нет.

| Чего нет | Где лежит | Источник |
|---|---|---|
| Способ оплаты | silver `payments`, колонка `payment_type` (`credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined`); в gold у `fct_orders` только `payment_value` и `payment_installments_max` | [`payments.json`](../../../contracts/silver/payments.json) |
| Текст отзыва | silver `reviews`, колонки `review_comment_title` и `review_comment_message`; в gold только оценка, как `avg_review_score` по продавцу и месяцу | [`reviews.json`](../../../contracts/silver/reviews.json) |
| Когорты | модели нет; для неё есть `first_order_ts` и `last_order_ts` в `dim_customers` | [`dim_customers.sql`](../../../dbt/models/marts/dim_customers.sql) |
| Атрибуты товара в витринах | ни одна таблица `mart_*` их не несёт; они есть в `dim_products` и в `fct_order_items.product_category` | [словарь колонок](../reference/columns.md) |

Пользователь `superset` читает только `fct_*`, `dim_*` и `mart_*` из `lake_ro.gold`, а silver отвечает `Access Denied` ([evidence, Superset and local access](../../../docs/evidence.md#superset-and-local-access)). Новая колонка или метрика это изменение dbt: [Добавить модель dbt, метрику или колонку gold](../guides/add-dbt-model.md).

## Запросы к числам { #queries-behind-the-numbers }

Выполнено 2026-12-08, с 11:06 до 11:28 UTC (Запрос 10: 2026-12-11, 11:09 UTC; его разбивка по `cutoff`: 12:32 UTC; Запрос 11: 2026-12-11, 12:06 UTC, без `--user`, схема `silver`), под пользователем Trino `superset`, каталог `lake_ro`, схема `gold`, только чтение. Последняя сборка gold: Запрос 5.

### Запрос 1, диапазон истории { #query-1-history-range }

```
select min(purchase_date) as first_purchase, max(purchase_date) as last_purchase, count(*) as orders from fct_orders
```

```
"first_purchase","last_purchase","orders"
"2024-08-09","2026-07-18","96358"
```

### Запрос 2, особенности { #query-2-the-quirks }

```
select
  (select count(*) from fct_orders where order_status not in ('canceled', 'unavailable') and abs(payment_value - (items_value + freight_value)) > 0.01) as payments_differ,
  (select count(*) from fct_orders where order_delivered_customer_date < order_delivered_carrier_date) as before_carrier,
  (select count(*) from fct_orders o where not exists (select 1 from fct_order_items i where i.order_id = o.order_id and not i.is_deleted)) as no_live_items,
  (select count(*) from fct_orders o where not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as never_had_item,
  (select sum(orders_count) from mart_daily_sales where seller_state = 'unknown') as unknown_state_orders,
  (select count(*) from fct_order_items where is_deleted) as deleted_items,
  (select count(*) from fct_order_items i join fct_orders o on o.order_id = i.order_id where i.is_deleted and o.order_status <> 'canceled') as deleted_not_canceled,
  (select count(*) from fct_orders where order_status = 'delivered') as delivered,
  (select count(*) from fct_orders where order_status = 'delivered' and order_delivered_customer_date is null) as delivered_no_date
```

```
"payments_differ","before_carrier","no_live_items","never_had_item","unknown_state_orders","deleted_items","deleted_not_canceled","delivered","delivered_no_date"
"297","23","793","751","751","53","0","90856","8"
```

42 заказа, у которых все позиции удалены, это `no_live_items` минус `never_had_item`, 793 минус 751. Выполнено 2026-12-08, 11:28 UTC.

### Запрос 3, заказы четырьмя способами { #query-3-orders-counted-four-ways }

```
select 'fct_orders' as source, count(*) as orders from fct_orders
union all select 'mart_daily_sales', sum(orders_count) from mart_daily_sales
union all select 'mart_seller_performance', sum(orders_count) from mart_seller_performance
union all select 'dim_customers', sum(orders_count) from dim_customers
order by 1
```

```
"source","orders"
"dim_customers","96358"
"fct_orders","96358"
"mart_daily_sales","96849"
"mart_seller_performance","96894"
```

### Запрос 4, повторные клиенты { #query-4-repeat-customers }

```
select
  (select count(*) from dim_customers where is_repeat) as repeat_all_statuses,
  (select count(*) from (select customer_unique_id from fct_orders where order_status not in ('canceled', 'unavailable') group by 1 having count(*) > 1)) as repeat_without_canceled
```

```
"repeat_all_statuses","repeat_without_canceled"
"2883","2802"
```

### Запрос 5, последняя сборка gold { #query-5-last-gold-build }

```
select max(committed_at) as gold_built from "fct_orders$snapshots"
```

```
"gold_built"
"2026-11-20 20:28:20.248 UTC"
```

### Запрос 6, типы колонок { #query-6-column-types }

```
select typeof(order_purchase_timestamp) as purchase_ts, typeof(order_delivered_carrier_date) as carrier_ts, typeof(updated_at) as updated_at_type from fct_orders limit 1
```

```
"purchase_ts","carrier_ts","updated_at_type"
"timestamp(6)","timestamp(6)","timestamp(6) with time zone"
```

```
select table_name, column_name, data_type from information_schema.columns where table_schema = 'gold' and data_type like '%with time zone' order by 1, 2
```

```
"fct_order_items","updated_at","timestamp(6) with time zone"
"fct_orders","updated_at","timestamp(6) with time zone"
"mart_daily_sales","source_updated_at","timestamp(6) with time zone"
```

### Запрос 7, первые месяцы { #query-7-first-months }

```
select date_trunc('month', purchase_date) as month, count(*) as orders,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date < date '2025-07-01'
group by 1 order by 1
```

```
"month","orders","gmv"
"2024-08-01","4","207.86"
"2024-09-01","324","44507.30"
"2024-11-01","1","10.90"
"2024-12-01","551","75079.39"
"2025-01-01","1931","273083.25"
"2025-02-01","2348","326558.02"
"2025-03-01","2516","366875.27"
"2025-04-01","3445","473076.14"
"2025-05-01","3350","449401.80"
"2025-06-01","3860","466888.83"
```

Строки за 2024-10 нет. Выполнено 2026-12-08, 11:28 UTC.

### Запрос 8, заказы по статусам { #query-8-orders-by-status }

```
select order_status, count(*) as orders from fct_orders group by 1 order by 2 desc
```

```
"order_status","orders"
"delivered","90856"
"shipped","2693"
"approved","916"
"unavailable","608"
"canceled","557"
"invoiced","313"
"processing","301"
"created","114"
```

Выполнено 2026-12-08, 11:27 UTC. Восемь строк это восемь статусов.

### Запрос 9, заказы в shipped по дате покупки { #query-9-shipped-orders-by-purchase-date }

```
select count_if(purchase_date < date '2026-04-01') as before_2026_04,
       count_if(purchase_date >= date '2026-04-01' and purchase_date < date '2026-07-01') as from_2026_04_to_06,
       count_if(purchase_date >= date '2026-07-01') as from_2026_07,
       count(*) as shipped
from fct_orders where order_status = 'shipped'
```

```
"before_2026_04","from_2026_04_to_06","from_2026_07","shipped"
"891","280","1522","2693"
```

Выполнено 2026-12-08, 11:28 UTC.

Не покрыто: число 154 заказов с путём created, approved, shipped взято из [фактов D13](../diagrams/d13-order-states/facts.md), измерено 2026-11-27 на расписании реплея в базе источника. Эта таблица вне gold, поэтому число не повторялось.

### Запрос 10, открытые заказы по месяцу покупки { #query-10-open-orders-by-purchase-month }

```
select date_trunc('month', purchase_date) as month, count(*) as open_orders
from fct_orders
where order_status in ('created', 'approved', 'invoiced', 'processing', 'shipped')
group by 1 order by 1
```

```
"month","open_orders"
"2024-08-01","1"
"2024-09-01","28"
"2024-12-01","25"
"2025-01-01","75"
"2025-02-01","63"
"2025-03-01","73"
"2025-04-01","90"
"2025-05-01","82"
"2025-06-01","63"
"2025-07-01","75"
"2025-08-01","82"
"2025-09-01","74"
"2025-10-01","125"
"2025-11-01","116"
"2025-12-01","119"
"2026-01-01","66"
"2026-02-01","153"
"2026-03-01","131"
"2026-04-01","94"
"2026-05-01","49"
"2026-06-01","198"
"2026-07-01","2555"
```

Выполнено 2026-12-11, 11:09 UTC, под пользователем `superset`. Реплей не шёл, поэтому данные стоят. Сумма 4337: 114 `created`, 916 `approved`, 313 `invoiced`, 301 `processing`, 2693 `shipped` ([Запрос 8](caveats.md#query-8-orders-by-status)).

Те же открытые заказы, разделённые по `cutoff` этого стенда, `2026-04-28 18:08:52.898404` (поле `cutoff` вывода `make replay-status`), сравнение `<=`, как в начальной загрузке (`oltp/replayer/load.py:179` (`order_purchase_timestamp <= %s`)). Выполнено 2026-12-11, 12:32 UTC, под пользователем `superset`, реплей не шёл.

```
select order_purchase_timestamp <= timestamp '2026-04-28 18:08:52.898404' as before_cutoff, count(*) as open_orders
from fct_orders
where order_status in ('created', 'approved', 'invoiced', 'processing', 'shipped')
group by 1 order by 1
```

```
"before_cutoff","open_orders"
"false","2802"
"true","1535"
```

### Запрос 11, заказы, которые реплей ещё не вставил { #query-11-orders-the-replay-has-not-inserted-yet }

У каждого заказа набора свой `customer_id`, а клиенты загружены целиком, поэтому клиент без заказа это заказ, который реплей ещё не вставил.

```
select
  (select count(*) from silver.customers where not _is_deleted) as customers,
  (select count(*) from silver.orders where not _is_deleted) as orders,
  (select count(*) from silver.customers c
   where not c._is_deleted
     and not exists (select 1 from silver.orders o
                     where o.customer_id = c.customer_id and not o._is_deleted)) as customers_without_order
```

```
"customers","orders","customers_without_order"
"99441","96358","3083"
```

Выполнено 2026-12-11, 12:06 UTC, через `lake_ro` без `--user` (этот запрос читает silver, как уровень 1 в [Первом запуске](../start/first-run.md)). Реплей не шёл, поэтому данные стоят. Эти 3083 заказа куплены позже часов реплея, поэтому добавят заказы в 2026-07 и создадут следующие месяцы.

## Статус { #status }

Измерено: каждое число на странице, 2026-12-08 UTC, на стенде, кроме Запроса 10 с разбивкой по `cutoff`, Запроса 11, самого `cutoff` и сдвига 2896 дней (всё прочитано 2026-12-11 UTC, последние два командой `make replay-status`) и 154 заказов: их измерили 2026-11-27 в источнике. Не доказано: входят ли эти 154 заказа в 2693 в `shipped`, и отставание графика на 300 с, оно взято из [`OPERATIONS.md`](../../../OPERATIONS.md#superset-profile-bi) и не замерялось.

Следующий шаг: [Бизнес-метрики](metrics.md).

## Источники { #sources }

- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [dbt/models/marts/_core.yml](../../../dbt/models/marts/_core.yml)
- [dbt/models/marts/_marts.yml](../../../dbt/models/marts/_marts.yml)
- [dbt/tests/_tests.yml](../../../dbt/tests/_tests.yml)
- [README, Business layer](../../../README.md#business-layer)
