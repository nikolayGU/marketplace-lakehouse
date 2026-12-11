# R2. Часть Б: новые страницы «Дашборд Marketplace» и «Оговорки данных»

Проверено 2026-12-08, 11:15-11:25 UTC, ветка `study/handbook`, страницы из индекса (не закоммичены):
`handbook/docs/data/dashboard.md`, `dashboard.ru.md`, `caveats.md`, `caveats.ru.md`. Только чтение;
стенд только `select` под пользователем Trino `superset`, `.env` не читался.

## Рекомендация

Вернуть на правку текста до коммита. Все запросы страниц перезапущены и дали те же числа, таблица
13 графиков, фильтры, периоды и номера строк yaml сходятся с бандлом. Но на страницах четыре
неверных утверждения (находки 1-4): «Data through» назван датой отсчёта периодов, раздел метрик
датасета противоречит соседней странице metrics из того же индекса, 793 заказа без позиций
помещены в штат `unknown` целиком, «только GMV исключает отмены». Ещё две средние (5, 6) меняют то,
что аналитик поймёт о `shipped` и о линии `1 year ago`. Все правки текстовые, размер S, «ок» на
код не нужен; повторная проверка точечная (запросы ниже).

## Находки

Серьёзность: высокая это неверный факт или число; средняя это недоказанное или вводящее в
заблуждение; низкая это точность ссылок, формулировок, языка. Строки EN и RU совпадают, если не
сказано иначе (структура пар одинаковая: 120 и 163 строки, по 32 и 27 строк таблиц).

| # | Серьёзность | Файл:строка | Что не так | Источник | Предложение дословно |
|---|---|---|---|---|---|
| 1 | высокая | `dashboard.md:79`, `dashboard.ru.md:79` | «Data through: The latest purchase date in gold, the date the periods are counted against». Периоды считаются не от последней даты покупки (2026-07-18), а от якоря 2026-07-01; страница сама это пишет в `:13`, получилось противоречие. Формулировка взята из описания графика `data_through.yaml:2` («the anchor of the relative periods»), которое само неточно | `docker/superset/superset_config.py:99-100` (`DEFAULT_RELATIVE_START_TIME = os.environ.get("SUPERSET_DATA_ANCHOR", "today")`); `docker/compose.yaml:775` (`${SUPERSET_DATA_ANCHOR:-2026-07-01}`); Query 1 страницы, перезапуск 11:17 UTC: `"2024-08-09","2026-07-18","96358"`; `docs/evidence.md:457` «The tile "Data through" shows 18 Jul 2026»; `OPERATIONS.md:496` | EN: `The latest purchase date in gold (2026-07-18 on 2026-12-08). Periods are counted from the anchor, not from this date, see [Periods](#periods)`. RU: `Последняя дата покупки в gold (2026-07-18 на 2026-12-08). Периоды считаются от якоря, а не от этой даты, см. [Периоды](#periods)`. Владельцу отдельно: описание `data_through.yaml:2` на `main` вводит в заблуждение так же (решение владельца, не справочник) |
| 2 | высокая | `dashboard.md:95-108`, `dashboard.ru.md:95-108` | Раздел «Dataset metrics not on the Business metrics page»: строки 103-106 (`cancellation_rate`, `delivered_orders`, `late_orders`, `avg_delivery_days`) и фраза `:108` «Business metrics describes them as columns of the marts, not as these Superset metrics» неверны: metrics.md в том же индексе описывает их именно как метрики Superset на `fct_orders` с номерами строк | `handbook/docs/data/metrics.md:14` «also a Superset metric `delivered_orders` on the dataset `fct_orders` (... line 86)», `:15` (`avg_delivery_days`, line 102), `:16` (`late_orders`), `:17` «also a Superset metric `cancellation_rate` on the dataset `fct_orders` (... line 78)»; в `HEAD` такая фраза в metrics.md одна (`git show HEAD:handbook/docs/data/metrics.md \| grep -c "also a Superset metric"` -> `1`), то есть разошлись при правке части Б | Удалить строки 103-106 и абзац 108. Строку 97 EN: `Metrics of the dataset fct_orders ([fct_orders.yaml](...)) that the page [Business metrics](metrics.md) does not describe, and that you can pick when you build your own chart. No chart of the dashboard uses them.` RU: `Метрики датасета fct_orders ([fct_orders.yaml](...)), которых нет на странице [Бизнес-метрики](metrics.md) и которые можно выбрать, когда строите свой график. Ни один график дашборда их не использует.` |
| 3 | высокая | `caveats.md:20`, `caveats.ru.md:20` | «793 orders ... In `mart_daily_sales` they sit in the state `unknown`». В `unknown` лежит только 751 заказ без единой позиции; 42 заказа с удалёнными позициями остаются в штатах своих продавцов. Там же «an inner join to `fct_order_items` drops them» верно только для 751 (у 42 строки позиций есть, с `is_deleted`), а «They count in `orders_count`» неверно для `mart_seller_performance` (751 там нет, страница сама это пишет в `:33`) | `dbt/models/intermediate/int_daily_sales.sql:3-5` «An order counts in the state of every seller among its items, deleted items included ... An order that never had an item counts in 'unknown'»; `dbt/models/marts/_marts.yml:6`; `mart_seller_performance.sql:40-41` (inner join от позиций). Запрос 11:19 UTC: `select sum(orders_count) as unknown_orders, sum(gmv) as unknown_gmv from mart_daily_sales where seller_state = 'unknown'` -> `"751","0.00"`; заказов с позициями только удалёнными: `"42"` | EN, колонка «What to do»: `All 793 count in fct_orders and dim_customers.orders_count and add no GMV. The 751 without any item sit in the state unknown of mart_daily_sales, are absent from mart_seller_performance and drop out of any join to fct_order_items. The 42 keep the states and sellers of their deleted items. See [_core.yml](...)`. RU: `Все 793 входят в fct_orders и в dim_customers.orders_count и не добавляют GMV. 751 заказ без единой позиции лежит в штате unknown у mart_daily_sales, отсутствует в mart_seller_performance и теряется при любом join к fct_order_items. 42 заказа остаются в штатах и у продавцов своих удалённых позиций. См. [_core.yml](...)` (имена колонок в обратных кавычках, как на странице) |
| 4 | высокая | `caveats.md:37`, `caveats.ru.md:37` | «Only GMV leaves `canceled` and `unavailable` out». Тот же фильтр стоит у `items_count` и `freight_value` витрины `mart_daily_sales` и у метрик Superset `paid_orders`, `aov`, `freight_share`, `in_transit_orders`. Аналитик решит, что `mart_daily_sales.items_count` считает и отменённые | `int_daily_sales.sql:56-70` (`count_if(not i.is_deleted and o.order_status not in ('canceled', 'unavailable')) as items_count`, то же у `freight_value`); `dbt/models/docs.md:68-70` (`name_scopes`: «in mart_daily_sales only the orders counted in GMV»); `fct_orders.yaml:45`, `:53-69`, `:113` | EN: `None of these order counts leaves canceled and unavailable out. GMV does, and so do the measures with the same filter: items_count and freight_value of mart_daily_sales and the Superset metrics paid_orders, aov, freight_share and in_transit_orders, see [Filters](metrics.md#filters).` RU: `Ни один из этих счётчиков заказов не исключает canceled и unavailable. Их исключают GMV и меры с тем же фильтром: items_count и freight_value у mart_daily_sales, метрики Superset paid_orders, aov, freight_share и in_transit_orders, см. [Фильтры](metrics.md#filters).` Вторую фразу абзаца оставить |
| 5 | средняя | `caveats.md:21`, `:149`, `:153` (RU те же строки) | Сказано: «Order stuck in shipped: 2693 orders are in shipped now; 154 of them are replayed orders that stay there; Why: the replayed history of these orders ends on that status». Подтверждено: 2693 (Query 2); 154 это измерение на `replay.schedule` источника от 2026-11-27 (путь `created>approved>shipped`). Не подтверждено: что все 154 входят в нынешние 2693 (факты D13 прямо говорят, что сыгранность шагов не входит в результат). Не сказано: из 2693 заказов 1522 куплены в июле 2026, после якоря, и ждут шагов, которые реплей не проиграл; 891 куплены до 2026-04-01 и тоже не выйдут из `shipped` (загружены с итоговым статусом, переходов нет). Строка называет «застрявшими» 2693 и объясняет только 154. Кроме того, `:153` «Not proven: the 154» занижает: число измерено, просто не на gold | Запрос 11:23 UTC: `select count_if(purchase_date < date '2026-04-01'), count_if(purchase_date >= date '2026-04-01' and purchase_date < date '2026-07-01'), count_if(purchase_date >= date '2026-07-01') from fct_orders where order_status = 'shipped'` -> `"891","280","1522"`; по месяцам июль 2026: `shipped 1522, approved 899, created 109, delivered 1997` из 4612; `handbook/docs/diagrams/d13-order-states/facts.md:34`, `:51` (`created>approved>shipped \| 154`), `:60-61` («how many of the steps were already played ... is not part of this result»), `:79` (80% загружено с итоговым статусом). Вывод: 1522 июльских заказа «в пути» на конце данных; гипотеза, не проверено: проигранная часть начинается около 2026-04-28 (оценка 0,2 от заказов источника минус непроигранные) | EN, строка: `\| Order in shipped \| 2693 now: 1522 bought in July 2026, after the anchor, wait for steps the replay has not played; 891 bought before 2026-04-01 keep shipped as their final status; 154 of the replayed orders end on shipped in the source history ([D13 facts](../diagrams/d13-order-states/facts.md)) \| The source history ends on shipped, or the replay stopped before the next step \| Not delivered, so in neither the on-time nor the late part. Compare months before the anchor only. \|`; в Query 2 добавить `count_if` по июлю (вывод `1522`). `:149` и `:153`: `The 154 are measured on the replay schedule in the source (D13 facts, 2026-11-27); the user superset cannot read it, and whether all 154 are played yet is not known.` RU аналогично |
| 6 | средняя | `caveats.md:9`, `dashboard.md:86` (RU те же) | Неполнота первого года не названа (A1, B6 и F-8: «неполнота первого года, линия 1 year ago»). Линия `1 year ago` графика `GMV by month, R$` сравнивает июль-декабрь 2025 с почти пустыми месяцами 2024 | Запрос 11:20 UTC: `select date_trunc('month', purchase_date), count(*), sum(case when order_status not in ('canceled','unavailable') then items_value end) from fct_orders where purchase_date < date '2025-07-01' group by 1 order by 1` -> `2024-08: 4 / 207.86`, `2024-09: 324`, `2024-10` нет строки, `2024-11: 1 / 10.90`, `2024-12: 551`, `2025-01: 1931`; `daily_sales.yaml:48-50` (`time_compare: 1 year ago`) | В строку «History range» EN: `The first months are nearly empty: 4 orders in 2024-08, none in 2024-10, 1 in 2024-11 (Query 7). Before 2025-01 the line 1 year ago of the chart GMV by month, R$ is not a baseline.` RU: `Первые месяцы почти пустые: 4 заказа в 2024-08, ни одного в 2024-10, 1 в 2024-11 (Query 7). До 2025-01 линия 1 year ago графика GMV by month, R$ не годится для сравнения.` Добавить Query 7 с выводом; на dashboard в строке `:86` ссылку на эту строку caveats |
| 7 | средняя | `caveats.md:3`, `:153` (RU те же) | «Every count below comes from a query on the stand, listed with its output». Без запроса на странице: 751 и 42 (`:20`, есть только в `_core.yml:4-5`), 90856 (`:23`, источника нет), «all eight» статусов (`:31-34`) | Запрос 11:18 UTC: `never_item 751, all_deleted 42, delivered 90856`; `select order_status, count(*) from fct_orders group by 1` -> 8 строк (`delivered 90856`, `shipped 2693`, `approved 916`, `unavailable 608`, `canceled 557`, `invoiced 313`, `processing 301`, `created 114`) | В Query 2 добавить `(select count(*) from fct_orders o where not exists (select 1 from fct_order_items i where i.order_id = o.order_id)) as never_had_item` и `(select count(*) from fct_orders where order_status = 'delivered') as delivered` с выводом `"751"`, `"90856"`; под выводом: `42 = 793 - 751`. Либо убрать «every» из `:3` и `:153` |
| 8 | средняя | `dashboard.md:31`, `:33`, `:35` (RU те же) | «The GMV tile showed 2687103.87 on the same day», «the comparison value of the tile», «the same twelve values as the chart» без команды и без ссылки, хотя `:5` обещает ссылку у каждого факта. Для двух значений плитки источник в репо есть, но от 2026-11-12; для двенадцати месячных значений графика источника нет | `docs/evidence.md:447-452` (`GMV \| 2 687 103.87 \| 2 863 849.49`, чтение `/api/v1/chart/data` 2026-11-12); `grep -rn -E "528943\|1015050\|806489" --include=*.md .` вне dashboard: пусто | EN: `The GMV tile showed the same two values on 2026-11-12 ([evidence, Superset dashboard v2](../../../docs/evidence.md#superset-dashboard-v2)).` Про двенадцать значений: либо привести команду, которой читался график, либо `The chart itself was not read here.` RU: `Плитка GMV показывала те же два значения 2026-11-12 ([evidence, Superset dashboard v2](...)).` / `Сам график здесь не читался.` |
| 9 | средняя | `caveats.md:43-48`, `:37` (RU те же) | Вопрос «почему моя доля отмен другая» разобран на metrics.md (три доли отмен: 0.39%, 0.51%, 0.16%), но с caveats на это нет ссылки; шаг 3 «Grain» говорит только о суммах `orders_count`, не о средних долях по строкам. Шаг 3 «A mart row is a seller state or a seller» неполон: строка `mart_delivery_sla` это месяц и штат клиента, `dim_customers` это человек | `handbook/docs/data/metrics.md:22-40`; `mart_delivery_sla.sql:4-5`, `dim_customers.sql:1` | В шаг 3 EN добавить: `A rate in a mart row is the rate of that row: the mean of cancellation_rate over seller-month rows is not the company rate, see the three cancellation rates on [Business metrics](metrics.md).` RU: `Доля в строке витрины это доля этой строки: среднее cancellation_rate по строкам продавец-месяц не равно доле компании, см. три доли отмен на странице [Бизнес-метрики](metrics.md).` Первую фразу шага: `A mart row is a group (seller state and date, seller and month, customer state and month), not an order.` |
| 10 | низкая | `caveats.md:43`, `:46`, `:47`, `:61` (RU те же) | Ссылки ведут не туда, где ответ: OPERATIONS.md без якоря (файл около 900 строк) для кэша 300 с и для reconcile; «How to run these reads» на верх query-gold, а запросы свежести в разделе `#how-fresh-is-the-data`; `dashboard.md` без `#periods`; evidence без якоря | `OPERATIONS.md:494-496` (раздел `#superset-profile-bi`), `superset_config.py:19-20` (`"CACHE_DEFAULT_TIMEOUT": 300`); `handbook/docs/guides/query-gold.md:124` (`### How fresh is the data { #how-fresh-is-the-data }`); `docs/evidence.md:418` (`## Superset and local access`), `:427` (Access Denied) | `:43` -> `dashboard.md#periods`; `:46` -> `../../../OPERATIONS.md#superset-profile-bi` и `../guides/query-gold.md#how-fresh-is-the-data`; `:61` -> `../../../docs/evidence.md#superset-and-local-access` |
| 11 | низкая | `dashboard.md:112` (RU та же) | «Superset has one account, admin ([README, quick start])»: README показывает только логин; что учётка одна, говорят `init.sh` и `DECISIONS.md:520`. Абзац повторяет раздел query-gold, где копия графика под другим именем помечена «Not proven», а здесь она дана советом без оговорки | `README.md:92`; `docker/superset/init.sh:14-19` (создаётся только `admin`); `handbook/docs/guides/query-gold.md:164-166` («a copy is not tried here, Not proven») | EN: `Superset has one login, admin, and a UI edit of a bundled chart is lost at the next import ([import_bundle.py](../../../docker/superset/import_bundle.py), lines 56 to 58). What to do about it and what is not proven: [Connect and query gold, Accounts and edits in Superset](../guides/query-gold.md#accounts-and-edits-in-superset).` RU: `В Superset один вход, admin, и правка графика из бандла в интерфейсе пропадает при следующем импорте ([import_bundle.py](...), строки с 56 по 58). Что с этим делать и что не доказано: [Подключиться и читать gold, учётные записи и правки](../guides/query-gold.md#accounts-and-edits-in-superset).` |
| 12 | низкая | `caveats.md:9` (RU та же) | «the last purchase falls near the date of the initial load» читается как 2026-07-18; в источнике речь о последней покупке полной истории Olist, которая в данные ещё не попала | `dbt/models/docs.md:2-4` «shifted by one constant so that the last purchase of the full Olist history fell on the day of the initial load ... the replay has not played all of it, so the data ends earlier» | EN: `The dates are shifted by a constant so that the last purchase of the full source history falls on the day of the initial load. The replay has not played all of it, so the data ends at 2026-07-18.` RU: `Даты сдвинуты на константу так, что последняя покупка полной истории источника приходится на день первичной загрузки. Реплей проиграл не всё, поэтому данные кончаются 2026-07-18.` |
| 13 | низкая | `caveats.md:11` (RU та же) | «only `updated_at` has a zone»: зону имеет и `mart_daily_sales.source_updated_at`. По шкале брифа это неверный факт; ставлю низкую, потому что вывод для читателя (бизнес-время без зоны) верен | Запрос 11:19 UTC к `information_schema.columns`: `"mart_daily_sales","source_updated_at","timestamp(6) with time zone"`, также `fct_order_items.updated_at`, `fct_orders.updated_at` | EN: `only the processing-time columns (updated_at, mart_daily_sales.source_updated_at) have a zone`. RU: `зона есть только у колонок времени обработки (updated_at, mart_daily_sales.source_updated_at)` |
| 14 | низкая | `caveats.md:29` (RU «Строка модели») | Заголовок колонки «Model line», а ссылки ведут на файлы без строк | `int_orders_enriched.sql:17`, `int_daily_sales.sql:43`, `mart_seller_performance.sql:73`, `dim_customers.sql:44`, `:59` | Либо заголовок `Model` / `Модель`, либо в ячейки `line 17`, `line 43`, `line 73`, `line 44`, `line 59` (RU `строка ...`) |
| 15 | низкая | `dashboard.md:89` (RU та же) | У графика «States with the lowest on-time share» не сказан лимит 8 строк (у соседних указаны «top 10», «up to 10 bars») | `delivery_sla.yaml:41` (`row_limit: 8`) | EN: `` `Last quarter`; only states with `COUNT_IF(is_delivered) >= 50`; 8 rows ``. RU: `` `Last quarter`; только штаты с `COUNT_IF(is_delivered) >= 50`; 8 строк `` |
| 16 | низкая | `caveats.ru.md:67`, `:78`, `:96`, `:114`, `:127`, `:138`; тексты ссылок `caveats.ru.md:9`, `:10`, `:11`, `:21`, `:22`, `:27`, `:35`, `:37`, `:44`, `:46`, `:48`, `:52`, `:59`, `:61`, `:155`; `dashboard.ru.md:95`, `:97`, `:108` | Отклонение от соседних RU-страниц: заголовки «### Query N» при «### Запрос N» в `query-gold.ru.md`; тексты ссылок по-английски («Filters», «Known quirks», «Connect and query gold», «Order states», «Order process», «Business metrics», «Add a dbt model, metric or gold column», «Column dictionary», «Query 1») при русских на `metrics.ru.md`; заголовок «...на странице Business metrics» при заголовке страницы «Бизнес-метрики». Сайт не единообразен: `index.ru.md:6`, `:8` тоже пишет «Business metrics», «Column dictionary»; но эталон из брифа, `metrics.ru.md`, ссылается по-русски | `handbook/docs/guides/query-gold.ru.md:208` (`### Запрос 0, таблицы gold`); `handbook/docs/data/metrics.ru.md:1` (`# Бизнес-метрики`), ссылки `[Фильтры](metrics.md#filters)`, `[Состояниях заказа (D13)](...)`, `[Добавить модель dbt, метрику или колонку gold](...)`; `lineage.ru.md`: `[словарь колонок]`, `[Подключиться и читать gold]` | Заголовки: `### Запрос 1, диапазон истории` и далее, якоря оставить. Ссылки: `[Запрос 1]`, `[Фильтры]`, `[Известные особенности]`, `[Подключиться и читать gold]`, `[Состояния заказа (D13)]`, `[Процесс заказа (D12)]`, `[Бизнес-метрики]`, `[Добавить модель dbt, метрику или колонку gold]`, `[словарь колонок]`; заголовок `dashboard.ru.md:95`: `Метрики датасета, которых нет на странице «Бизнес-метрики»` (после правки 2) |

## Утверждение о застрявших в `shipped`

- Сказано (`caveats.md:21`): сейчас в `shipped` 2693 заказа, 154 из них проигранные и там
  остаются, потому что их проигранная история кончается на этом статусе; они не входят ни в долю
  вовремя, ни в опоздания. `:149`, `:153`: 154 взято с диаграммы D13, запросом не пересчитано,
  «Not proven».
- Подтверждено: 2693 (Query 2, перезапуск 11:17 UTC); 154 как число проигранных заказов с итоговым
  `shipped` в расписании реплея (`d13-order-states/facts.md:34`, `:51`, `:80`); «ни вовремя, ни
  опоздание» (`fct_orders.sql:21`, `:28-34`, `docs.md:24-28`).
- Не подтверждено: что эти 154 входят в нынешние 2693 (`facts.md:60-61`).
- Не сказано и меняет смысл: 1522 из 2693 куплены в июле 2026 и ждут непроигранных шагов; 891
  куплены до апреля 2026 и тоже останутся в `shipped` (вывод из `facts.md:79` и запроса). Находка 5.

## Покрытие находок A1 и приёмки

| ID | Закрыто | Где | Остаток |
|---|---|---|---|
| F-1 | да | `dashboard.md:11-60`, `query-gold.md:87` | противоречие «Data through» (находка 1) |
| F-3 | да | `dashboard.md:62-108` | раздел метрик датасета (находка 2) |
| F-5 | да | `caveats.md:34-35` | нет |
| F-8 | частично | `caveats.md:5-23` | неполнота первого года (находка 6), `shipped` (находка 5) |
| F-9 | частично | `caveats.md:39-48` | нет шага о средних долях по строкам (находка 9) и шага «Grafana против Superset» из предложения A1 |
| F-17 | да | `dashboard.md:110-112` | дубль с query-gold (находка 11) |
| F-18 | да | `caveats.md:50-61` | нет |
| Б-4 | да | `caveats.md:33`, `:37` | нет |

## Глазами аналитика

| Вопрос | Ответ есть | Что мешает |
|---|---|---|
| Какой период у плитки | да: `dashboard.md:17-21`, даты, 91 день сравнения, SQL-эквивалент с выводом | строка «Data through» говорит, что периоды считаются от последней даты покупки (находка 1); плитка показывает 18 Jul 2026, а квартал кончается 30 июня |
| Почему моя доля отмен другая | частично: `caveats.md:37` (знаменатель `mart_seller_performance.orders_count`) | главная причина, среднее долей по строкам против доли по `fct_orders`, разобрана на metrics.md, но с caveats ссылки нет (находка 9) |
| Почему сумма заказов по витринам разная | да: `caveats.md:25-37`, четыре суммы с запросом и зерном каждой | неверная фраза «Only GMV» (находка 4) |
| Где способ оплаты | да: `caveats.md:56`, silver `payments.payment_type`, `superset` silver не читает, путь через dbt `:61` | нет |

## Правила

- Длинного и среднего тире нет: `grep -n -P "\x{2014}|\x{2013}" dashboard*.md caveats*.md` -> пусто.
- Агенты, Claude, имена людей, слова процесса: `grep -i -E "пакет|этап|аудит|приёмк|находк|agent|агент|claude|owner|владел|package|audit|acceptance|finding|P09|F-[0-9]|Б-[0-9]"` -> только «Аудитория» (`dashboard.ru.md:3`, `caveats.ru.md:3`), ложное срабатывание.
- Пересказа источников абзацами нет; определения метрик не копируются, `dashboard.md:93` ссылается
  на metrics и `docs.md`. Выражения SQL в таблице графиков это предмет страницы (F-3), не определения.
  Строка `caveats.md:23` пересказывает часть блока `on_time_rate`, но как оговорку, со ссылкой: допустимо.

## Проверено и чисто

Запросы (Trino, `--user superset --catalog lake_ro --schema gold`, 2026-12-08 11:17-11:23 UTC):

- GMV квартала 2026-04-01..2026-07-01 -> `"2687103.87"`; предыдущие 91 день 2025-12-31..2026-04-01
  -> `"2863849.49"`; двенадцать месяцев 2025-07..2026-06 -> все 12 значений совпали со страницей
  (`"2025-07-01","528943.65"` ... `"2026-06-01","806489.14"`).
- Query 1 -> `"2024-08-09","2026-07-18","96358"`. Query 2 -> `"297","23","793","2693","53","0","8"`.
  Query 3 -> `dim_customers 96358`, `fct_orders 96358`, `mart_daily_sales 96849`,
  `mart_seller_performance 96894`. Query 4 -> `"2883","2802"`. Query 5 ->
  `"2026-11-20 20:28:20.248 UTC"`. Query 6 -> `"timestamp(6)","timestamp(6)","timestamp(6) with time zone"`.
- Разбиение 793: `never_item 751`, `all_deleted 42` (все 42 `canceled`); `delivered 90856`; восемь
  статусов есть в данных.
- Таблица 13 графиков: название (`slice_name`), датасет (`dataset_uuid`: 11 `ab73c7d5` = `fct_orders`,
  1 `7053ca35` = `fct_order_items`, 1 `c0822663` = `mart_delivery_sla`), метрика и выражение
  (`fct_orders.yaml:29-113`, `fct_order_items.yaml:29`, `mart_delivery_sla.yaml:29`), фильтр
  графика (`comparator: Last quarter / Last year / No filter`, `HAVING COUNT_IF(is_delivered) >= 50`,
  `row_limit: 10`), `time_compare: inherit` у шести плиток, `1 year ago` у `daily_sales.yaml:48-49`,
  пунктир 95% (`on_time_by_month.yaml:47-53`, `style: dashed`), подсветка ниже 0.95
  (`delivery_sla.yaml:45-48`, `targetValue: 0.95`). Расхождение только находки 1 и 15.
- Фильтры: Period `excluded: 1, 8, 10, 12` (`Marketplace.yaml:398-402`) = Data through, GMV by month,
  On-time by month, Cancellation by month (`chartId` в `:75`, `:210`, `:260`, `:310`); Customer state
  `excluded: 1` (`:426-427`), колонка `customer_state` датасета `fct_orders` (`:409-411`),
  `multiSelect: true` (`:413`). Колонка `customer_state` есть во всех трёх датасетах графиков
  (`fct_order_items.yaml:145`, `mart_delivery_sla.yaml:45`), так что фильтр не будет «несовместимым».
- Якорь: `superset_config.py:97-100` (строка 101 пустая, ссылка «97 to 101» безвредна),
  `compose.yaml:775`; `Marketplace.yaml:63`; `OPERATIONS.md:470`, `:481`, `:463`; `import_bundle.py:56-58`
  (`overwrite=True`); `evidence.md:447-448` подтверждает даты квартала и 91 день.
- Номера строк метрик датасета: `paid_orders` 42, `in_transit_orders` 110, `cancellation_rate` 78,
  `delivered_orders` 86, `late_orders` 94, `avg_delivery_days` 102 (строки `metric_name`); ни один
  график не использует `paid_orders` и `in_transit_orders` (grep по `charts/*.yaml` пуст).
- Счётчики: `fct_orders` без удалённых заказов (`int_orders_enriched.sql:17`); `mart_daily_sales`
  без фильтра статуса, по дате и штату продавца (`int_daily_sales.sql:39-47`); `mart_seller_performance`
  без фильтра статуса, удалённые позиции учтены, заказа без позиций нет (`:32-42`, `:73`, `:88`);
  `dim_customers` все статусы (`:5-12`, `:44`, `:59`).
- Допуски: 297 и `error above ... default 1000` (`_tests.yml:8-10`,
  `assert_payments_match_order_value.sql:7-8`), 23 и `default 100` (`_tests.yml:13-14`,
  `assert_delivered_not_before_carrier.sql:25-26`), оба `warn_if='>0'`.
- «Чего в gold нет»: `payment_type` и его пять значений (`contracts/silver/payments.json`),
  `review_comment_title`, `review_comment_message` (`contracts/silver/reviews.json`); в gold из
  оплаты только `payment_value`, `payment_installments_max`, из отзывов только
  `mart_seller_performance.avg_review_score`, у `mart_*` нет колонок товара, таблиц gold восемь
  (запрос к `information_schema.columns`); `first_order_ts`, `last_order_ts` (`dim_customers.sql:45-46`).
- Наивное время: `contracts/README.md:30` (`epoch milliseconds of the naive source value ... no time zone is invented`).
- Пары языков: смысл строк совпадает, строки таблиц и абзацы на месте (32/32 и 27/27 строк таблиц,
  по 121 непустой строке в caveats). Ссылки с маршрутов есть: `roles/analyst.md:7`, `:12`,
  `roles/business-analyst.md:11-12`, `data/index.md:9-10`.

## Не проверено

- Что плитки и график показывают эти числа 2026-12-08: Superset не открывался (инструмент вне списка
  брифа). Команда: `docker exec lakehouse-superset-1 python /app/check.py` (только чтение, но
  проверяет «не пусто», не значения) или чтение `/api/v1/chart/data` графиков 2 и 8.
- Значение `SUPERSET_DATA_ANCHOR` на стенде: `.env` не читался; что оно 2026-07-01, следует из
  совпадения GMV с `evidence.md:452`.
- Семантика Superset 6.1 для «Last quarter» и `time_compare: inherit` по документации (context7 не
  вызывался); подтверждена числами из `evidence.md:447-452`.
- Граница проигранной части около 2026-04-28 (гипотеза в находке 5): нужен `select` на
  `replay.schedule` в `postgres-oltp`, вне прав `superset`.
- Сборка `./build.sh --check` не повторялась (бриф: уже `build ok`).
- Посторонние данные: `docs/evidence.md:430` говорит, что датасеты и графики импортируются с
  `overwrite=False`, что противоречит `import_bundle.py:56-58` и `OPERATIONS.md:462-463`; страница
  ссылается на верные источники, но строка evidence устарела (файл на `main`, решение владельца).

## Состояние дерева

`git status --short`: без изменений от начала (34 файла в индексе, A и M, как в снимке сессии).
`git diff --stat`: пусто (неиндексированных правок нет). Файлы репозитория не менялись.
