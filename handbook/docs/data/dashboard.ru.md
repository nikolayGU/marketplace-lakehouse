# Дашборд Marketplace { #marketplace-dashboard }

Что показывает каждый график дашборда Superset `Marketplace`, из какого датасета и какой метрикой, какие фильтры действуют и как считаются периоды. Аудитория: аналитики данных, BI-аналитики и бизнес-аналитики.

Каждый факт ниже ведёт ссылкой на файл репозитория, где он записан. Дашборд собирается из бандла YAML-файлов, поэтому источник истины это файлы (`docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))).

## Как открыть { #how-to-open-it }

Адрес и вход указаны в [быстром старте README](../../../README.md#quick-start); профиль `bi` должен быть запущен ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi)). Дашборд называется `Marketplace` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), строка 1).

## Периоды { #periods }

Относительные периоды вроде «Last quarter» и «Last year» считаются не от сегодняшней даты, а от `SUPERSET_DATA_ANCHOR` ([`superset_config.py`](../../../docker/superset/superset_config.py), строки с 97 по 101). Значение по умолчанию `2026-07-01` ([`compose.yaml`](../../../docker/compose.yaml), строка 775): первый день месяца последнего заказа; текст дашборда говорит, что месяц в процессе в цифры не входит ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), строка 63). Про якорь и когда его сдвигать написано в OPERATIONS ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), строка 470).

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

Если якорь изменится, все даты выше сдвинутся вместе с ним. Даты в этом разделе даны для значения по умолчанию.

## Фильтры дашборда { #dashboard-filters }

На дашборде два фильтра ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml), строки с 380 по 427).

| Фильтр | По умолчанию | На что действует |
|---|---|---|
| Period | `Last quarter` | шесть плиток KPI, `Top 10 categories by GMV`, `States with the lowest on-time share`, `Orders by current status`. Не действует: `Data through`, `GMV by month, R$`, `On-time delivery by month`, `Cancellation rate by month` (записаны как исключённые, строки с 398 по 402) |
| Customer state | нет (все штаты), множественный выбор | все графики, кроме `Data through`, как заявлено в бандле (строки 426 и 427); фильтр берёт колонку `customer_state` у `fct_orders` (строка 410) |

Если в Period выбрать `No filter`, плитки KPI ломаются; выберите период ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), строка 481).

## Графики { #charts }

13 графиков, посчитаны в `docker/superset/dashboards/charts/`. Названия как на дашборде. «Фильтр графика» это собственный фильтр графика поверх двух фильтров дашборда. Фильтр статусов оплаченных заказов лежит внутри выражения метрики: `NOT IN ('canceled', 'unavailable')`.

| График | Что показывает | Датасет (gold) | Метрика: имя и выражение | Фильтр графика | Файл |
|---|---|---|---|---|---|
| Data through | Последняя дата покупки в gold (2026-07-18 на 2026-12-08, [Запрос 1](caveats.md#query-1-history-range)). Периоды считаются не от неё, а от якоря, см. [Периоды](dashboard.md#periods) | `fct_orders` | `data_through`: `to_unixtime(with_timezone(CAST(MAX(purchase_date) AS TIMESTAMP), 'UTC')) * 1000` | `No filter` | [`data_through.yaml`](../../../docker/superset/dashboards/charts/data_through.yaml) |
| GMV | GMV периода против предыдущего периода | `fct_orders` | `gmv`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END)` | `Last quarter` | [`kpi_gmv.yaml`](../../../docker/superset/dashboards/charts/kpi_gmv.yaml) |
| Orders | Заказы, оформленные в любом статусе | `fct_orders` | `orders`: `COUNT(*)` | `Last quarter` | [`kpi_orders.yaml`](../../../docker/superset/dashboards/charts/kpi_orders.yaml) |
| Average order value | GMV на один оплаченный заказ | `fct_orders` | `aov`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END) / NULLIF(COUNT_IF(order_status NOT IN ('canceled', 'unavailable') AND items_count > 0), 0)` | `Last quarter` | [`kpi_aov.yaml`](../../../docker/superset/dashboards/charts/kpi_aov.yaml) |
| Freight share | Доставка оплаченных заказов как доля GMV | `fct_orders` | `freight_share`: `SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN freight_value END) / NULLIF(SUM(CASE WHEN order_status NOT IN ('canceled', 'unavailable') THEN items_value END), 0)` | `Last quarter` | [`kpi_freight_share.yaml`](../../../docker/superset/dashboards/charts/kpi_freight_share.yaml) |
| On-time delivery | Доля доставленных заказов, пришедших к оценочной дате | `fct_orders` | `on_time_rate`: `1.0 * COUNT_IF(is_delivered AND NOT is_late) / NULLIF(COUNT_IF(is_delivered), 0)` | `Last quarter` | [`kpi_on_time.yaml`](../../../docker/superset/dashboards/charts/kpi_on_time.yaml) |
| Cancellation rate | Доля отменённых среди оформленных заказов | `fct_orders` | `cancellation_rate`: `1.0 * COUNT_IF(order_status = 'canceled') / NULLIF(COUNT(*), 0)` | `Last quarter` | [`kpi_cancellation_rate.yaml`](../../../docker/superset/dashboards/charts/kpi_cancellation_rate.yaml) |
| GMV by month, R$ | GMV по месяцам покупки за последний год и те же месяцы годом раньше | `fct_orders` | `gmv`, то же выражение, что у плитки GMV | `Last year`, по месяцам, сравнение с `1 year ago`. До 2025-01 прошлая линия не годится для сравнения: первые месяцы почти пустые ([оговорки](caveats.md#data-boundaries)) | [`daily_sales.yaml`](../../../docker/superset/dashboards/charts/daily_sales.yaml) |
| Top 10 categories by GMV | Десять крупнейших категорий товаров по GMV, столбчатый график | `fct_order_items` | `gmv`: `SUM(CASE WHEN NOT is_deleted AND order_status NOT IN ('canceled', 'unavailable') THEN price END)`, по `category_label` | `Last quarter`, топ 10 | [`gmv_by_category.yaml`](../../../docker/superset/dashboards/charts/gmv_by_category.yaml) |
| On-time delivery by month | Доля вовремя по месяцам покупки, пунктирная линия цели 95% | `mart_delivery_sla` | `on_time_rate`: `1.0 * SUM(on_time_orders) / NULLIF(SUM(delivered_orders), 0)` | `Last year`, по `purchase_month` | [`on_time_by_month.yaml`](../../../docker/superset/dashboards/charts/on_time_by_month.yaml) |
| States with the lowest on-time share | Штаты клиентов, сначала с самой низкой долей вовремя; доля ниже 95% подсвечена | `fct_orders` | `delivered_orders`, `late_orders`, `on_time_rate`, `avg_delivery_days`, по `customer_state` | `Last quarter`; только штаты с `COUNT_IF(is_delivered) >= 50`; 8 строк | [`delivery_sla.yaml`](../../../docker/superset/dashboards/charts/delivery_sla.yaml) |
| Cancellation rate by month | Доля отменённых заказов по месяцам покупки | `fct_orders` | `cancellation_rate`, то же выражение, что у плитки | `Last year`, по месяцам | [`cancellations.yaml`](../../../docker/superset/dashboards/charts/cancellations.yaml) |
| Orders by current status | Заказы периода по их статусу сегодня | `fct_orders` | `orders`: `COUNT(*)`, по `order_status` | `Last quarter`, до 10 столбцов | [`orders_by_status.yaml`](../../../docker/superset/dashboards/charts/orders_by_status.yaml) |

Графики читают `fct_orders`, `fct_order_items` и `mart_delivery_sla`. `mart_daily_sales` есть в бандле как датасет, но ни один график его не использует. Определения метрик на странице [Бизнес-метрики](metrics.md) (три доли отмен разобраны под её таблицей) и в [`dbt/models/docs.md`](../../../dbt/models/docs.md); здесь они не повторяются.

## Метрики датасета, которых нет на странице «Бизнес-метрики» { #dataset-metrics-not-on-the-business-metrics-page }

Метрики датасета `fct_orders` ([`fct_orders.yaml`](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml)), которых нет на странице [Бизнес-метрики](metrics.md) и которые можно выбрать, когда строите свой график. Ни один график дашборда их не использует.

| Метрика | Выражение | Строка |
|---|---|---|
| `paid_orders` | `COUNT_IF(order_status NOT IN ('canceled', 'unavailable'))` | [строка 42](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml) |
| `in_transit_orders` | `COUNT_IF(NOT is_delivered AND order_status NOT IN ('canceled', 'unavailable'))` | [строка 110](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml) |

`cancellation_rate`, `delivered_orders`, `late_orders` и `avg_delivery_days` есть в таблице [Бизнес-метрик](metrics.md), рядом с одноимёнными колонками витрин.

## Правки дашборда { #editing-the-dashboard }

В Superset один вход, `admin`, и правка графика из бандла в интерфейсе пропадает при следующем импорте ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), строка 463; [`import_bundle.py`](../../../docker/superset/import_bundle.py), строки с 56 по 58). Что с этим делать и что не доказано: [Подключиться и читать gold, учётные записи и правки](../guides/query-gold.md).

Таблицы, на которых стоят графики, описаны в [Бизнес-метриках](metrics.md) и в [словаре колонок](../reference/columns.md).

## Источники { #sources }

- `docker/superset/dashboards/` ([`Marketplace.yaml`](../../../docker/superset/dashboards/dashboards/Marketplace.yaml))
- [docker/superset/superset_config.py](../../../docker/superset/superset_config.py)
- [OPERATIONS.md](../../../OPERATIONS.md)
