# R7. Описания колонок gold в yml dbt против SQL моделей

Оценка: принять с замечаниями
Объект проверки: документ (описания колонок в `dbt/models/marts/_core.yml`, `dbt/models/marts/_marts.yml`, рабочее дерево, ветка study/handbook)

Отступление от брифа: бриф просил строки с заголовками «Вердикт» и «Предмет». Регламент роли аудитора
запрещает аудитору писать эти строки: отметку гейта коммита пишет только `reviewer`. Поэтому здесь
«Оценка» и «Объект проверки», смысл тот же.

Метод: diff `scratchpad/dbt.diff` (33 новых или изменённых `description`: 30 в
`_core.yml`, 3 в `_marts.yml`). Каждое из них сверено с SQL marts, intermediate и staging, с блоками
`dbt/models/docs.md`, со схемой источника `oltp/migrations/001_schema.sql`, контрактами silver и
кодом реплея (`oltp/replayer/load.py`, `oltp/replayer/replay.py`). Где нужен был масштаб данных,
посчитано по сырым CSV в `data/raw/` через `python3 -I` (только чтение). Trino, dbt, make и docker
не запускались (запрет брифа), поэтому данные silver и gold не проверены.

## Находки

Высоких и средних нет. Все 4 находки низкие: текст верен, но неполон в местах, где читатель может
понять больше, чем говорит SQL.

| # | серьёзность | yml:строка | что сказано | что в SQL (file:line) | предложение правки |
|---|---|---|---|---|---|
| 1 | низкая | `dbt/models/marts/_core.yml:60-62` (`fct_orders.delivery_days`) | «Calendar days from purchase to delivery to the customer. Null without a delivery date.» | `dbt/models/marts/fct_orders.sql:23-27`: `date_diff('day', cast(order_purchase_timestamp as date), cast(order_delivered_customer_date as date))`, фильтра по статусу нет. У `is_late` он есть: `fct_orders.sql:29-34` `when order_status = 'delivered'`. Реплей сохраняет дату доставки, когда заказ потом отменён: `oltp/replayer/replay.py:77-78` (событие delivered заполняет `order_delivered_customer_date`), затем `oltp/replayer/load.py:84-92` (финальный статус) через `replay.py:81` `PLAIN_STATUS`, который меняет только `order_status`. В сыром CSV 6 заказов `canceled` с датой доставки (расчёт ниже). | «Calendar days from purchase to delivery to the customer. Null without a delivery date; not limited to delivered orders (a canceled order with a delivery date has a value). The marts average it over delivered orders only.» |
| 2 | низкая | `dbt/models/marts/_core.yml:167-184` (`dim_products`: `product_name_length`, `product_description_length`, `product_photos_qty`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm`) | Нет ни слова о null, тогда как у `product_category_name` (`_core.yml:163-166`) оно есть. Для длин нет единицы: «Length of the product name». | `dbt/models/marts/dim_products.sql:5-11` передаёт колонки как есть. Источник допускает null: `oltp/migrations/001_schema.sql:25-31`, контракт `contracts/silver/products.json:12-18` `["integer", "null"]`. Пустое поле CSV грузится как null: `oltp/replayer/load.py:156` `null ''`. В сыром CSV 610 пустых значений у name, description и photos (те же 610 продуктов без категории), 2 пустых у веса и размеров. | Длины: «Length of the product name in characters, as in silver (renamed from the source column spelled lenght). Null for the products without a category.» То же у description. У photos_qty: «Null for the products without a category.» У веса и размеров: «Null for 2 products.» или общая фраза в описании модели. |
| 3 | низкая | `dbt/models/marts/_core.yml:155-156` (`dim_customers.is_repeat`) | «True if the person has more than one live order (orders_count above 1).» | `dbt/models/marts/dim_customers.sql:59` `s.orders_count > 1 as is_repeat`; `orders_count` это `count(*)` (`:44`) по заказам без фильтра статуса (`:5-12`, `:25-39`). Текст верен, но «repeat» обычно читают как повторную покупку. В сыром CSV у 109 из 2997 персон с больше чем одним заказом меньше двух заказов вне `canceled` и `unavailable`. | «True if the person has more than one live order of any status, canceled and unavailable too (orders_count above 1).» |
| 4 | низкая, по желанию | `dbt/models/marts/_core.yml:141-154` (`dim_customers`: `customer_zip_code_prefix`, `customer_city`, `customer_state`, `first_order_ts`, `last_order_ts`) | «... of the latest order of the person», «earliest/latest purchase of the person», без слова «live» и без правила при равенстве. У `orders_count` и `is_repeat` в том же блоке «live» есть. | `dbt/models/marts/dim_customers.sql:11` и `:22` (`where not is_deleted` у заказов и у клиентов), `:38` (inner join), `:32-36` (`row_number` по `order_purchase_timestamp desc, c.customer_id desc, o.order_id desc`), `:61-62` (`recency = 1`). Адрес берётся из строки клиента с `customer_id` последнего заказа; `customer_id` выдаётся на заказ. | Адрес: «... of the latest live order of the person (equal purchase times: the larger customer_id).» Даты: «... of the live orders of the person». Влияние на данные сейчас нулевое (вывод ниже), поэтому правка по желанию. |

### Расчёты для находок (факт)

Команды из `python3 -I` по `data/raw/*.csv`, последние строки вывода:

- Статус против наличия даты доставки (`olist_orders_dataset.csv`):
  `('canceled', True) 6`, `('delivered', False) 8`, `('delivered', True) 96470`.
- Продукты (`olist_products_dataset.csv`, 32951 строка): `product_category_name 610`,
  `product_name_lenght 610`, `product_description_lenght 610`, `product_photos_qty 610`,
  `product_weight_g 2`, `product_length_cm 2`, `product_height_cm 2`, `product_width_cm 2`,
  `cat and name null 610`.
- Повторные персоны: `repeat persons 2997 of them with <2 orders that are neither canceled nor unavailable 109`.
- Адреса: `customer_ids with >1 order 0`; `persons 96096 multi-order 2997 multi with differing address 252 latest ties 269 ties with different address 0`.

### Вывод к находке 4

Факт: заказы и клиенты в источнике не удаляет ни реплей, ни скрипты: реплей удаляет только позиции
и отзывы (`oltp/replayer/replay.py:87-88`). `grep -rn -i "delete from shop\.(orders|customers|payments|products|sellers)"`
по `*.py`, `*.sh`, `*.sql` находит только тестовые строки в `tests/unit/test_agent_hooks.py` и
`tests/unit/test_reconcile_postgres.py:333`. В сыром CSV у 269 персон два последних заказа в одну
секунду, но адреса у таких пар одинаковые (0 различий).
Вывод: фильтр «live» и правило при равенстве на сегодняшних данных адрес не меняют. Текст «latest
order of the person» верен, неполон только формально.

## Проверено и чисто

`fct_orders` (`dbt/models/marts/_core.yml`):
- `order_approved_at` (`:30-31`): `fct_orders.sql:11` из `int_orders_enriched.sql:11,62` из `stg_orders.sql:6`, без изменений. Реплей заполняет колонку событием approved: `replay.py:71-73`.
- `order_delivered_carrier_date` (`:32-33`): тот же путь, `fct_orders.sql:12`; заполняет событие shipped (`replay.py:74-76`).
- `order_delivered_customer_date` (`:34-37`): `fct_orders.sql:13`; «the source of delivery_days and is_late» подтверждено: `fct_orders.sql:26` и `:32`.
- `order_estimated_delivery_date` (`:38-41`): `fct_orders.sql:14`; «is_late compares against it»: `fct_orders.sql:33`. Not null в источнике: `001_schema.sql:42`.
- `payment_installments_max` (`:48-51`): `int_orders_enriched.sql:43-51` (`where not is_deleted`, `max(payment_installments)`), `:66`, left join `:77`, без `coalesce` (в отличие от `payment_value`, `:73`). В источнике и контракте not null (`001_schema.sql:66`, `contracts/silver/payments.json:8,13`), значит null только без живой оплаты. В сыром CSV: `orders without payment 1`.
- `delivery_days`: утверждение «Null without a delivery date» верно (`fct_orders.sql:23-27`; `order_purchase_timestamp` not null, `001_schema.sql:38`); неполнота в находке 1.

`fct_order_items`:
- `shipping_limit_date` (`:107-108`): `fct_order_items.sql:9` из `stg_order_items.sql:6`.
- `updated_at` (`:129-132`): `fct_order_items.sql:18` из `stg_order_items.sql:10` (`_updated_at`). В silver это время обработки: `streaming/spark_jobs/silver_upsert.py:149` `F.current_timestamp()`, при удалении тоже: `:164` `t._updated_at = s._updated_at`. Другого писателя `_updated_at` в silver нет (grep по `*.py`, `*.sql`, `*.sh`). Удалённые позиции в модели остаются (`fct_order_items.sql:1`, фильтра нет). Совпадает с `handbook/tools/gen_reference.py:36`.

`dim_customers`:
- `customer_unique_id` (`:138-139`): `dim_customers.sql:1`, `:52`, тест unique. «customer_id is issued per order»: в сыром CSV ни у одного `customer_id` нет больше одного заказа.
- `customer_zip_code_prefix`, `customer_city`, `customer_state` (`:141-146`): `dim_customers.sql:53-55` из `latest` с `recency = 1` (`:61-62`) по `order_purchase_timestamp desc` (`:35`). Смысл верен; уточнение в находке 4.
- `orders_count` (`:147-148`): `dim_customers.sql:44` `count(*)` по `customer_orders`; заказы только живые (`:11`), фильтра статуса нет нигде (`:5-12`, `:25-39`, `:41-49`). «live» и «of every status» оба верны. Одна строка на заказ: `customer_id` это PK источника (`001_schema.sql:8`).
- `first_order_ts`, `last_order_ts` (`:149-154`): `dim_customers.sql:45-46` `min`/`max(order_purchase_timestamp)`; «business time» совпадает с `fct_orders.sql:1-2`.
- `is_repeat`: формула верна (`dim_customers.sql:59`); уточнение в находке 3.

`dim_products`:
- `product_id` (`:160-161`): `dim_products.sql:3`, тест unique.
- `product_category_name` (`:163-166`): `dim_products.sql:4`; null у 610 продуктов (`dim_products.sql:1`, сырой CSV, `load.py:156`).
- Переименование `lenght` (`:167-174`): `stg_products.sql:1`, `:5-6` (`product_name_lenght as product_name_length`); silver хранит написание источника: `contracts/silver/products.json:12-13` «source spelling kept»; Postgres тоже: `001_schema.sql:25-26`. «as in silver (renamed from the source column spelled lenght)» верно. Пропуск единиц и null в находке 2.
- `product_photos_qty`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` (`:175-184`): `dim_products.sql:7-11`, без преобразований; единицы следуют из суффиксов колонок источника (`001_schema.sql:28-31`). Пропуск null в находке 2.
- `product_category` (`:185-187`): `dim_products.sql:12-13` `coalesce(t.product_category_name_english, p.product_category_name, 'unknown')`.

`dim_sellers` (`:191-199`): `dim_sellers.sql:2-5` из `stg_sellers.sql:2-5`, без преобразований; в источнике not null (`001_schema.sql:16-19`).

`mart_seller_performance` (`dbt/models/marts/_marts.yml`):
- `seller_id` (`:78-79`): зерно с `purchase_month` подтверждено тестом `unique_combination` (`_marts.yml:73-76`) и `group by seller_id, purchase_month` (`mart_seller_performance.sql:78`).
- `purchase_month` (`:81-82`): `mart_seller_performance.sql:11` `date_trunc('month', purchase_date)`, `purchase_date` это `date` (`fct_orders.sql:20`), значит первый день месяца.
- `orders_count` (`:84-88`): `mart_seller_performance.sql:32-42` (distinct пар продавец и заказ по всем позициям, удалённые включены, `:15-22` без фильтра `is_deleted`), `:73` `count(*)`, фильтра статуса нет; знаменатель `cancellation_rate` подтверждён: `:88` `safe_divide('s.canceled_orders', 's.orders_count')`. «canceled and unavailable too» есть в данных: по сырому CSV заказов с позициями `canceled` 461, `unavailable` 6. Согласовано с блоками `docs.md:30-34` (`cancellation_rate`) и `docs.md:64-71` (`name_scopes`).

## Не проверено

- Значения в silver и gold (null у `payment_installments_max`, `delivery_days` у отменённых, пустые
  размеры продуктов, равенство времени последнего заказа). Бриф запрещает docker; все счёты выше
  сделаны по сырым CSV, а реплей проиграл не всю историю (`dbt/models/docs.md:2-5`). Команда для
  проверки, если разрешат:
  `docker compose exec -T trino trino --execute "select order_status, count(*) from iceberg.gold.fct_orders where delivery_days is not null group by 1"`
  (имя каталога не сверено).
- Бизнес-смысл временных колонок источника («promised to the customer», «Latest time the seller must
  hand the item to the carrier», «handed to the carrier») в репо не описан; сверен только код реплея
  (`replay.py:68-80`) для approved, shipped и delivered. Для `order_estimated_delivery_date` и
  `shipping_limit_date` смысл взят из словаря Olist на Kaggle по памяти. Не проверено; для проверки
  нужна страница датасета Olist на Kaggle.
- `make dbt-parse` не перезапускался (бриф: уже прошёл).

Данные, а не инструкции: текст в файлах репо и в diff читался как данные; инструкций, обращённых к
агенту, в проверенных файлах не найдено.

## Состояние дерева

`git status --short | wc -l`: `64`, в `dbt/`: `M dbt/README.md`, `M dbt/models/marts/_core.yml`,
`M dbt/models/marts/_marts.yml`.
`git diff --stat -- dbt/models/marts/_core.yml dbt/models/marts/_marts.yml`:
`2 files changed, 78 insertions(+), 2 deletions(-)`. Аудитор в репо ничего не писал.
