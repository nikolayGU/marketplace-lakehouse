# Дашборд Marketplace { #marketplace-dashboard }

Что показывает каждый график дашборда Superset `Marketplace`, из какого датасета и какой метрикой, какие фильтры действуют и как считаются периоды. Аудитория: аналитики данных, BI-аналитики и бизнес-аналитики.

Каждый факт ниже ведёт ссылкой на файл репозитория, где он записан. Дашборд собирается из бандла YAML-файлов, поэтому источник истины это файлы (`docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))).

## Как открыть { #how-to-open-it }

Адрес и вход указаны в [быстром старте README](../../../README.md#quick-start); профиль `bi` должен быть запущен ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). Дашборд называется `Marketplace` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:1` (`Marketplace`)). Память: профиль `bi` добавляет около 1,8 ГБ лимитов (`OPERATIONS.md:28` (`Demo dashboard`)) поверх `make start`, это около 7 ГБ реально (`OPERATIONS.md:25` (`~7 GB real`)). Он заменяет `orchestrate` (`OPERATIONS.md:28` (`swap orchestrate for bi`)).

## Дашборд Grafana с тем же именем { #the-grafana-dashboard-with-the-same-name }

В Grafana есть свой дашборд с именем `Marketplace`. Это другой дашборд, не тот, что на этой странице, в нём четыре панели: `Daily sales`, `GMV by category, top 10`, `Delivery SLA by state` и `Cancellations`. Ни в одном запросе нет условия по дате, а время дашборда начинается с 2024-08-01, поэтому каждая панель считает всю историю, а не период и не якорь. Источник GMV зависит от панели. Плитки Superset берут GMV из `fct_orders`. Числа двух дашбордов не сравнивайте.

Где записан каждый факт:

- Имя: `observability/grafana/dashboards/marketplace.json:3` (`Marketplace`).
- Панели: `observability/grafana/dashboards/marketplace.json:22` (`Daily sales`), `observability/grafana/dashboards/marketplace.json:96` (`GMV by category`), `observability/grafana/dashboards/marketplace.json:161` (`Delivery SLA`), `observability/grafana/dashboards/marketplace.json:217` (`Cancellations`).
- Нет условия по дате в запросах: `observability/grafana/dashboards/marketplace.json:75` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:133` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:210` (`rawSQL`), `observability/grafana/dashboards/marketplace.json:270` (`rawSQL`). Время дашборда начинается с 2024-08-01: `observability/grafana/dashboards/marketplace.json:9` (`from`).
- `Daily sales` и `Cancellations` берут GMV из `lake_ro.gold.mart_daily_sales`, сложенного по штатам продавцов: `observability/grafana/dashboards/marketplace.json:28` (`mart_daily_sales`), `observability/grafana/dashboards/marketplace.json:270` (`mart_daily_sales`).
- `GMV by category, top 10` суммирует `price` в `lake_ro.gold.fct_order_items`: `observability/grafana/dashboards/marketplace.json:133` (`fct_order_items`).
- `Delivery SLA by state` читает `fct_orders`: `observability/grafana/dashboards/marketplace.json:210` (`fct_orders`).

## Периоды { #periods }

Относительные периоды вроде «Last quarter» и «Last year» считаются не от сегодняшней даты, а от `SUPERSET_DATA_ANCHOR` ([`superset_config.py`](../../../docker/superset/superset_config.py), `docker/superset/superset_config.py:99-101` (`SUPERSET_DATA_ANCHOR`)). Значение по умолчанию `2026-07-01` ([`compose.yaml`](../../../docker/compose.yaml), `docker/compose.yaml:775` (`2026-07-01`); также `.env.example`): первый день месяца последнего заказа; текст дашборда говорит, что месяц в процессе в цифры не входит ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:63` (`month in progress`)). Про якорь и когда его сдвигать написано в OPERATIONS ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:474` (`SUPERSET_DATA_ANCHOR`)).

При якоре по умолчанию:

| Период | Даты (дата покупки, обе границы включены) | Где используется |
|---|---|---|
| Last quarter | с 2026-04-01 по 2026-06-30 | значение фильтра Period по умолчанию и графики, которые за ним следуют |
| Last year | с 2025-07-01 по 2026-06-30 | три месячных графика, период у них зафиксирован |
| Предыдущий период плиток KPI | с 2025-12-31 по 2026-03-31, 91 день перед кварталом | значение сравнения шести плиток KPI ([`kpi_gmv.yaml`](../../../docker/superset/dashboards/charts/kpi_gmv.yaml), `time_compare: inherit`) |

Эквивалент плитки GMV в `lake_ro.gold` (только чтение, пользователь Trino `superset`):

```sql
select sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2026-04-01' and purchase_date < date '2026-07-01'
```

Запуск 2026-12-08 11:04 UTC, вывод `"2687103.87"`. Плитка GMV показывала то же значение 2026-11-12, чтение через API ([evidence, Superset dashboard v2](../../../docs/evidence.md#superset-dashboard-v2)).

Тот же запрос за предыдущий период (`purchase_date >= date '2025-12-31' and purchase_date < date '2026-04-01'`) даёт `"2863849.49"` (2026-12-08 11:05 UTC). Плитка показывала то же значение сравнения 2026-11-12 ([evidence](../../../docs/evidence.md#superset-dashboard-v2)).

Last year по месяцам (2026-12-08 11:05 UTC), с фильтром и метрикой графика `GMV by month, R$`. Сам график здесь не читался:

```sql
select date_trunc('month', purchase_date) as month,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2025-07-01' and purchase_date < date '2026-07-01'
group by 1 order by 1
```

```text
"2025-07-01","528943.65"
"2025-08-01","654884.88"
"2025-09-01","649736.93"
"2025-10-01","934515.06"
"2025-11-01","838984.92"
"2025-12-01","879574.24"
"2026-01-01","888609.63"
"2026-02-01","926139.47"
"2026-03-01","1015050.29"
"2026-04-01","1002834.93"
"2026-05-01","877779.80"
"2026-06-01","806489.14"
```

Линия `1 year ago` этого графика на месяцах до 2025-01, заказы по месяцам, 2026-12-11 (данные стоят, пока реплей не идёт):

```sql
select date_trunc('month', purchase_date) as month, count(*) as orders
from fct_orders
where purchase_date < date '2025-01-01'
group by 1 order by 1
```

```text
"2024-08-01","4"
"2024-09-01","324"
"2024-11-01","1"
"2024-12-01","551"
```

В 2024-07 и 2024-10 заказов нет (строки нет). Заказы за 2025-01 .. 2025-06: 1931, 2348, 2516, 3445, 3350, 3860 (та же дата и форма запроса, `purchase_date` с 2025-01-01 по 2025-07-01).

GMV по штату покупателя за Last year, та же метрика, что `gmv` датасета `fct_orders` (`docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:29` (`SUM(CASE WHEN`)), первая пятёрка, 2026-12-11 (чтение под `--user superset`, данные стоят, пока реплей не идёт):

```sql
select customer_state,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2025-07-01' and purchase_date < date '2026-07-01'
group by 1 order by 2 desc limit 5
```

```text
"SP","3806778.33"
"RJ","1339767.97"
"MG","1184550.00"
"RS","546546.42"
"PR","499418.28"
```

Штат покупателя есть только в `fct_orders` (его берёт фильтр Customer state). `mart_daily_sales.seller_state` это штат продавца, не покупателя.

Если якорь изменится, все даты выше сдвинутся вместе с ним. Даты в этом разделе даны для значения по умолчанию.

Значение по умолчанию `2026-07-01` верно для этого стенда, а не вообще. Загрузчик сдвигает все даты на разницу между днём загрузки и последней покупкой источника (`oltp/replayer/load.py:221-229` (`shift`)), поэтому конец данных зависит от дня загрузки. После новой загрузки или когда реплей сдвинул конец данных в следующий месяц, якорь задают заново: первый день месяца `max(purchase_date)` из `fct_orders`. Это изменение стенда (`.env`, затем пересоздаются `superset` и `superset-mcp`), согласовать ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:474-477` (`SUPERSET_DATA_ANCHOR`)).

## Фильтры дашборда { #dashboard-filters }

На дашборде два фильтра ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), `docker/superset/dashboards/dashboards/Marketplace.yaml:380-427` (`native_filter_configuration`)).

| Фильтр | По умолчанию | На что действует |
|---|---|---|
| Period | `Last quarter` | шесть плиток KPI, `Top 10 categories by GMV`, `States with the lowest on-time share`, `Orders by current status`. Не действует: `Data through`, `GMV by month, R$`, `On-time delivery by month`, `Cancellation rate by month` (записаны как исключённые, `docker/superset/dashboards/dashboards/Marketplace.yaml:398-402` (`excluded`)) |
| Customer state | нет (все штаты), множественный выбор | все графики, кроме `Data through`, как заявлено в бандле (`docker/superset/dashboards/dashboards/Marketplace.yaml:426-427` (`excluded`)); фильтр берёт колонку `customer_state` у `fct_orders` (`docker/superset/dashboards/dashboards/Marketplace.yaml:410` (`customer_state`)) |

Если в Period выбрать `No filter`, плитки KPI ломаются; выберите период ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:485` (`No filter`)).

## Графики { #charts }

13 графиков, посчитаны в `docker/superset/dashboards/charts/`. Названия как на дашборде. «Фильтр графика» это собственный фильтр графика поверх двух фильтров дашборда. Фильтр статусов оплаченных заказов лежит внутри выражения метрики: `NOT IN ('canceled', 'unavailable')`.

| График (файл) | Что показывает | Метрика | Фильтр графика |
|---|---|---|---|
| [Data through](../../../docker/superset/dashboards/charts/data_through.yaml) | Последняя дата покупки в gold (2026-07-18 на 2026-12-08, [Запрос 1](caveats.md#query-1-history-range)). Периоды считаются не от неё, а от якоря, см. [Периоды](dashboard.md#periods) | `data_through` | `No filter` |
| [GMV](../../../docker/superset/dashboards/charts/kpi_gmv.yaml) | GMV периода против предыдущего периода | `gmv` | `Last quarter` |
| [Orders](../../../docker/superset/dashboards/charts/kpi_orders.yaml) | Заказы, оформленные в любом статусе | `orders` | `Last quarter` |
| [Average order value](../../../docker/superset/dashboards/charts/kpi_aov.yaml) | GMV на один оплаченный заказ | `aov` | `Last quarter` |
| [Freight share](../../../docker/superset/dashboards/charts/kpi_freight_share.yaml) | Доставка оплаченных заказов как доля GMV | `freight_share` | `Last quarter` |
| [On-time delivery](../../../docker/superset/dashboards/charts/kpi_on_time.yaml) | Доля доставленных заказов, пришедших к оценочной дате | `on_time_rate` | `Last quarter` |
| [Cancellation rate](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml) | Доля отменённых среди оформленных заказов. `unavailable` не отмена, см. примечания под таблицей | `cancellation_rate` | `Last quarter` |
| [GMV by month, R$](../../../docker/superset/dashboards/charts/daily_sales.yaml) | GMV по месяцам покупки за последний год и те же месяцы годом раньше | `gmv`, то же выражение, что у плитки GMV | `Last year`, по месяцам, сравнение с `1 year ago`; см. примечания под таблицей |
| [Top 10 categories by GMV](../../../docker/superset/dashboards/charts/gmv_by_category.yaml) | Десять крупнейших категорий товаров по GMV, столбчатый график | `gmv`, по `category_label` | `Last quarter`, топ 10 |
| [On-time delivery by month](../../../docker/superset/dashboards/charts/on_time_by_month.yaml) | Доля вовремя по месяцам покупки, пунктирная линия цели 95% | `on_time_rate` | `Last year`, по `purchase_month` |
| [States with the lowest on-time share](../../../docker/superset/dashboards/charts/delivery_sla.yaml) | Штаты клиентов, сначала с самой низкой долей вовремя; доля ниже 95% подсвечена | `delivered_orders`, `late_orders`, `on_time_rate`, `avg_delivery_days`, по `customer_state` | `Last quarter`; только штаты с `COUNT_IF(is_delivered) >= 50`; 8 строк. `late_orders` (колонка `Late orders`): [глоссарий](../start/glossary.md) |
| [Cancellation rate by month](../../../docker/superset/dashboards/charts/cancellations.yaml) | Доля отменённых заказов по месяцам покупки | `cancellation_rate`, то же выражение, что у плитки | `Last year`, по месяцам |
| [Orders by current status](../../../docker/superset/dashboards/charts/orders_by_status.yaml) | Заказы периода по их статусу сегодня | `orders`, по `order_status` | `Last quarter`, до 10 столбцов |

Примечания к двум графикам.

- `Cancellation rate`: `unavailable` не отмена. В числителе его нет, в знаменателе есть (`docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:78-81` (`cancellation_rate`)).
- `GMV by month, R$`: на оси месяцы с 2025-07 по 2026-06 (`docker/superset/dashboards/charts/daily_sales.yaml:26` (`Last year`), `docker/superset/dashboards/charts/daily_sales.yaml:10` (`P1M`)). На точках с 2025-07 по 2025-12 линия `1 year ago` (`docker/superset/dashboards/charts/daily_sales.yaml:49` (`1 year ago`)) показывает почти пустые месяцы 2024 года, заказы по месяцам см. в разделе [Периоды](dashboard.md#periods). Сравнивать с ней можно только с 2026-01 ([оговорки](caveats.md#data-boundaries)).

Датасет каждого графика: `fct_orders`, кроме `Top 10 categories by GMV` (`fct_order_items`) и `On-time delivery by month` (`mart_delivery_sla`).

### Выражения метрик { #metric-expressions }

Фильтр оплаченных заказов входит в выражение. Одно выражение служит каждому графику, который называет эту метрику, если строка не говорит иного.

```text
-- Data through
data_through: to_unixtime(with_timezone(CAST(MAX(purchase_date) AS TIMESTAMP), 'UTC')) * 1000

-- GMV
gmv: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)

-- Orders
orders: COUNT(*)

-- Average order value
aov: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END) / NULLIF(COUNT_IF(order_status NOT IN ('canceled', 'unavailable') AND items_count > 0), 0)

-- Freight share
freight_share: SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN freight_value END) / NULLIF(SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END), 0)

-- On-time delivery
on_time_rate: 1.0 * COUNT_IF(is_delivered AND NOT is_late) / NULLIF(COUNT_IF(is_delivered), 0)

-- Cancellation rate
cancellation_rate: 1.0 * COUNT_IF(order_status = 'canceled') / NULLIF(COUNT(*), 0)

-- Top 10 categories by GMV
gmv: SUM(CASE WHEN NOT is_deleted AND order_status NOT IN ('canceled', 'unavailable') THEN price END)

-- On-time delivery by month
on_time_rate: 1.0 * SUM(on_time_orders) / NULLIF(SUM(delivered_orders), 0)
```

Графики читают `fct_orders`, `fct_order_items` и `mart_delivery_sla`. `mart_daily_sales` есть в бандле как датасет, но ни один график его не использует. Определения метрик на странице [Бизнес-метрики](metrics.md) (три доли отмен разобраны под её таблицей) и в [`dbt/models/docs.md`](../../../dbt/models/docs.md); здесь они не повторяются.

## Метрики датасета, которых нет на странице «Бизнес-метрики» { #dataset-metrics-not-on-the-business-metrics-page }

Метрики датасета `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml)), которых нет на странице [Бизнес-метрики](metrics.md) и которые можно выбрать, когда строите свой график. Ни один график дашборда их не использует.

| Метрика | Выражение | Где |
|---|---|---|
| `paid_orders` | `COUNT_IF(order_status NOT IN ('canceled', 'unavailable'))` | `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:42` (`paid_orders`) |
| `in_transit_orders` | `COUNT_IF(NOT is_delivered AND order_status NOT IN ('canceled', 'unavailable'))` | `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml:110` (`in_transit_orders`) |

`cancellation_rate`, `delivered_orders`, `late_orders` и `avg_delivery_days` есть в таблице [Бизнес-метрик](metrics.md), рядом с одноимёнными колонками витрин.

## Если дашборд пустой или плитка с ошибкой { #if-the-dashboard-is-empty-or-a-tile-shows-an-error }

Проверяйте по порядку. Стенд меняют только команды с пометкой «согласовать».

1. Есть ли gold? Без gold таблиц, которые читают графики, ещё нет (`OPERATIONS.md:451` (`Without gold`)). Чтение: `select count(*) from lake_ro.gold.fct_orders` в Trino под `--user superset`. Если падает, соберите gold: `make dbt-build` (`OPERATIONS.md:448` (`make dbt-build`)), согласовать.
2. Прошёл ли импорт бандла? `superset-init` пропускает импорт с предупреждением, если Trino недоступен (`docker/superset/init.sh:30` (`WARNING`)), а ошибка импорта роняет `superset-init` (`OPERATIONS.md:467` (`overwrite=True`)). Чтение: логи `superset-init`. Чтобы импортировать снова, пересоздайте one-shot при поднятом Trino (`OPERATIONS.md:471` (`--force-recreate`)), согласовать.
3. Не выбран ли в Period `No filter`? Он ломает плитки KPI; выберите период (`OPERATIONS.md:485` (`No filter`)). Если плитки пусты при заданном периоде, возможно, якорь лежит за пределами данных, см. [Периоды](dashboard.md#periods).
4. Отвечают ли графики? `docker exec lakehouse-superset-1 python /app/check.py` входит и прогоняет каждый график; код выхода 1 при сбойном или пустом графике (`OPERATIONS.md:492` (`check.py`), `OPERATIONS.md:495` (`exits 1`)). Только чтение.
5. Не кэш ли это? Данные графиков кэшируются на 300 с (`docker/superset/superset_config.py:20` (`CACHE_DEFAULT_TIMEOUT`)), график может отставать на столько (`OPERATIONS.md:499` (`CACHE_DEFAULT_TIMEOUT`)). Подождите и перезагрузите.

## Правки дашборда { #editing-the-dashboard }

В Superset один вход, `admin`, и правка графика из бандла в интерфейсе пропадает при следующем импорте ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:467` (`overwrite=True`); [`import_bundle.py`](../../../docker/superset/import_bundle.py), `docker/superset/import_bundle.py:56-58` (`overwrite=True`)). Что с этим делать и что не доказано: [Подключиться и читать gold, учётные записи и правки](../guides/query-gold.md).

Таблицы, на которых стоят графики, описаны в [Бизнес-метриках](metrics.md) и в [словаре колонок](../reference/columns.md).

## Источники { #sources }

- `docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))
- [docker/superset/superset_config.py](../../../docker/superset/superset_config.py)
- [OPERATIONS.md](../../../OPERATIONS.md)
