# A1. Справочник глазами потребителя данных (аналитик и BI, бизнес- и системный аналитик, новичок)

Аудит 08.12.2026, только чтение. Репо `marketplace-lakehouse`, ветка `study/handbook`,
HEAD `ffdebbd`, дерево чистое на старте. Сайт читался как Markdown из `handbook/.cache/stage/ru`
(сверка пар по `stage/en`), начиная с `index.md`. Номера строк своих страниц даны по исходникам
`handbook/docs/...` (совпадают со stage); генерируемые страницы по `handbook/.cache/stage/ru/reference/...`.
Находки приёмки 04.12 (Р-1...Р-6, Б-1...Б-12) не повторяются, только ссылки.

Обозначения: «Факт» это цитата или вывод команды; «Вывод» это следствие из фактов; «Гипотеза» не проверена.

## Живые запросы (Trino, `--user superset --catalog lake_ro --schema gold`, 08.12, только select)

| # | Запрос (суть) | Вывод |
|---|---|---|
| Q1 | колонки gold из `information_schema.columns` | 8 таблиц, 81 колонка: dim_customers 8, dim_products 10, dim_sellers 4, fct_order_items 14, fct_orders 22, mart_daily_sales 9, mart_delivery_sla 7, mart_seller_performance 7 |
| Q2 | `max(purchase_date), max(updated_at), count(*)` по fct_orders; `sum(gmv), max(source_updated_at)` по mart_daily_sales; `committed_at` из `"fct_orders$snapshots"` | `"2026-07-18","2026-11-06 16:20:25.939239 UTC","96358"`; `"13113797.93","2026-11-06 16:20:25.939239 UTC"`; `"2026-11-20 20:28:20.248 UTC","append"` |
| Q3 | 2026-04-01..2026-06-30: GMV из mart и из fct_orders, сумма orders_count и count(*), payment_value против items_value+freight_value | `"2687103.87","2687103.87","19110","18991","3148141.59","3147869.21"` |
| Q4 | доля отмен за тот же период: fct_orders; среднее и взвешенное по mart_seller_performance | `"0.003896582591753989"`; `"0.005110256899819612","0.0016109754196331134"` |
| Q5 | диапазон дат и статусы fct_orders; dim_customers | `"2024-08-09","2026-07-18","96358","557","608"`; `"93152","2883","96358"` (всего, is_repeat, сумма orders_count) |
| Q6 | доставлен без даты доставки; удалённые позиции | `"8","90856"`; `"53"` |
| Q7 | типы колонок | `gmv` и `items_value` `decimal(38,2)`, `price` `decimal(10,2)`, `on_time_rate`, `late_rate`, `cancellation_rate`, `avg_review_score` `double`, `purchase_date` `date` |

Вывод из Q2: пользователь `superset` читает метатаблицу `$snapshots` через `lake_ro` (правило
`docker/trino/etc/rules.json:12`, `"table": "(fct|dim|mart)_.*"`), то есть время последней сборки
gold можно узнать одним select. Сайт этого не говорит (F-6).

## 1. Вопросы ролей (новые, не из P06)

Оценка: 0 нет; 1 есть, но трудно найти, неполно или неверно; 2 за 3 перехода и верно; 3 ещё и
готовая команда или запрос с выводом. Переходы считаются от `index.md`.

| Роль | Вопрос | Путь по сайту | Оценка | Сверка с кодом | Замечание |
|---|---|---|---|---|---|
| Аналитик | A1. Как подключиться из своего клиента (DBeaver, Python): хост, порт, логин, каталог? | `index.md:17` -> `roles/analyst.md:16` -> `guides/query-gold.ru.md:40-46` (только `docker compose ... exec trino trino ...`) -> `engineering/ports-profiles.md:21` (`${BIND_IP}:8080:8080`) | 1 | `docker/compose.yaml:485` порт 8080; `dbt/profiles.yml:7-10` (`method: none`, `127.0.0.1`, `8080`) доказывает доступ с хоста без пароля; `rules.json:3,12` | рецепта JDBC или Python нет; что пароль не нужен и имя `superset`, собирать из трёх мест |
| Аналитик | A2. Насколько свежие данные, когда витрина обновлялась последний раз, как проверить? | `index.md:17` -> `roles/analyst.md:12` -> `stage/ru/reference/gold-catalog.md:139` («Refresh: after every silver merge») и `:141` («There is no gauge for the age of gold») | 1 | `airflow/dags/silver_upsert.py:30` `*/5 * * * *`; `airflow/dags/dbt_build.py:15` `schedule=[Asset(...)]`; Q2: данные до 2026-07-18, последнее слияние silver в gold 2026-11-06, последняя сборка gold 2026-11-20 20:28 UTC | расписание описано, проверочного запроса нет; что стенд сейчас стоит, читатель не узнает (F-6) |
| Аналитик | A3. Что за период «Last quarter» на дашборде и почему мой запрос за последний квартал даёт другое число? | на маршруте аналитика ответа нет; только `index.md:7` -> `repo/OPERATIONS.md:470-475` | 1 | `docker/superset/superset_config.py:99-101` (`DEFAULT_RELATIVE_START_TIME = os.environ.get("SUPERSET_DATA_ANCHOR", "today")`), `docker/compose.yaml:775` (`${SUPERSET_DATA_ANCHOR:-2026-07-01}`); Q3: GMV 2026-04-01..06-30 = 2687103.87 = плитка из `docs/evidence.md:447-455` | вывод: «Last quarter» это 2026-Q2 от якоря, а не квартал от сегодня; значение якоря в `.env` не читалось, совпадение чисел даёт вывод, что он 2026-07-01 (F-1) |
| Аналитик | A4. Что значат `dim_customers.is_repeat`, `dim_customers.orders_count`, `fct_orders.payment_installments_max`? | `index.md:17` -> `roles/analyst.md:11` -> `stage/ru/reference/columns.md:99` (у dim_customers только ключ без описания; трёх колонок нет); формула `is_repeat` только в `diagrams/d09-erd-gold/facts.md:13` (через `data/erd`, 3 перехода) | 1 | `dbt/models/marts/dim_customers.sql:5-12` (все живые заказы любого статуса), `:44` `count(*) as orders_count`, `:59` `s.orders_count > 1 as is_repeat`; `int_orders_enriched.sql:47` `max(payment_installments)`; Q5: 2883 повторных из 93152 | смысл «повторный» с учётом отмен нигде не сказан; третье значение `orders_count` нет в `name_scopes` (F-4, F-5) |
| Аналитик | A5. Почему сумма `payment_value` не равна `items_value + freight_value`, что брать за выручку? | `index.md:17` -> `roles/analyst.md:11` -> `columns.md:80` («Sum of payment_value over live payments»); аномалия только в `engineering/tests.md:33` (вне маршрута, без числа), число 297 в зеркале `repo/dbt/tests/_tests.yml:8` | 1 | `dbt/tests/assert_payments_match_order_value.sql:1-4` («payments differ from items plus freight ... for 297 orders»); Q3: 3148141.59 против 3147869.21 за квартал | потребитель о расхождении не узнает (F-8) |
| Аналитик | A6. К кому идти, если число кажется неверным, кто владелец витрины? | `gold-catalog.md:148` «Owner: not declared in dbt (`meta.owner`)»; `guides/query-gold.ru.md:106`, `guides/change-process.ru.md:73` называют роли «владелец платформы данных», «владелец данных» | 1 | `dbt/models/marts/_exposures.yml:9-10,44-45` `owner: name: Data platform` | ролей две, имён, канала и порядка обращения нет; решение владельца (F-11) |
| Бизнес-аналитик | B1. Есть ли в gold разбивка выручки по способу оплаты? | `index.md:20` -> `roles/business-analyst.md:10` (`README.md:111-112`: список закрытых вопросов, оплаты нет); вывод из отсутствия `payment_type` в gold (`columns.md:69-124`) и запрета silver | 1 | `fct_orders.sql:18-19` только `payment_value`, `payment_installments_max`; `rules.json:12` silver не читается; `docs/evidence.md:427` (`lake_ro.silver.orders` Access Denied) | явного списка «чего нет в gold» нет (F-18) |
| Бизнес-аналитик | B2. Что показывает дашборд Marketplace: графики, метрики, из каких витрин, какие фильтры? | `roles/business-analyst.md:10` -> `README.md:112` («13 charts over `lake_ro.gold`») и снимок `README.md:12`; обрывки в `data/lineage.ru.md:35,43` | 1 | `docker/superset/dashboards/charts/*.yaml`: 13 графиков, 11 на датасете `fct_orders` (uuid `ab73c7d5...`), 1 на `fct_order_items`, 1 на `mart_delivery_sla` | описания графиков нет ни на одной странице (F-3) |
| Бизнес-аналитик | B3. Почему заказы датированы 2026 годом, если Olist это 2016-2018? | `index.md:20` -> `roles/business-analyst.md:12` -> `start/glossary.md:89` | 2 | `oltp/replayer/load.py:1` («Shift the Olist history onto today's calendar»), `:258` `dates shifted by {shift.days} days` | величина сдвига не названа, для ответа хватает |
| Бизнес-аналитик | B4. Как считается доля отмен, входят ли `unavailable`? | `roles/business-analyst.md:8` -> `data/metrics.ru.md:17` -> `repo/dbt/models/docs.md:30-34` | 2 | `docs.md:31` «share of `canceled` orders among all orders»; `fct_orders.yaml:81` `COUNT_IF(order_status = 'canceled') / NULLIF(COUNT(*), 0)` | определение верно, но строка таблицы ведёт в витрину продавцов (F-2) |
| Бизнес-аналитик | B5. Как заказать новую метрику и кто её согласует? | `roles/business-analyst.md:15` -> `guides/add-dbt-model` -> `guides/change-process.ru.md:73` («Владелец данных согласует, что данные и метрики значат») | 1 | процесс в репо: только эти роли, шаблона заявки нет | что указать в заявке (формула, зерно, фильтры, знаменатель), куда отправить: нет (F-11) |
| Бизнес-аналитик | B6. Полна ли история, с какой по какую дату можно сравнивать периоды? | `architecture/context.ru.md:27` (80% загружено сразу, 20% реплей), `start/glossary.md:89` («данные заканчиваются раньше»), `guides/query-gold.ru.md:126` (до 2026-07-18); начало 2024-08-09 только в уроке `learn/02-source.md:55` | 1 | Q5: 2024-08-09..2026-07-18, 96358 заказов | диапазон и неполнота первого года (линия «1 year ago» на снимке `README.md:12`) не названы на маршруте (F-8) |
| Новичок | N1. Хочу только посмотреть дашборд: что поднять и сколько памяти? | `index.md:16` -> `roles/newcomer.md:8` -> `README.md:99-100` (`make dbt-build`, `make up PROFILE=bi`); память `repo/OPERATIONS.md:28` (через `start/first-run.md:9`, 3 перехода) | 3 | `Makefile:39` (`up`), `:208` (`dbt-build`); проверка `OPERATIONS.md:484-489` `docker exec lakehouse-superset-1 python /app/check.py`, прогон в `docs/evidence.md:455` | готовые команды есть |
| Новичок | N2. Где логин и пароль Superset и Grafana? | `roles/newcomer.md:8` -> `README.md:92-93` (`admin`, `SUPERSET_ADMIN_PASSWORD`); что это ключ `.env`: `OPERATIONS.md:455` (3 перехода) | 2 | `OPERATIONS.md:76`; `.env.example:71` ключ есть (значение не читалось) | для чужого стенда «спросить владельца» не сказано; учётка одна, `admin` (F-17) |
| Новичок | N3. Дашборд пустой или плитки с ошибкой: что проверить? | `roles/newcomer.md:11` -> `repo/OPERATIONS.md:443-447` (без gold таблиц нет), `:477-481` (`pop_kpi`, «No filter»), `:484-489` (`check.py`) | 2 | `superset_config.py` флаги; `OPERATIONS.md:481` | ответ в длинном документе без ссылки на раздел с маршрута; страницы диагностики для потребителя нет (F-9) |
| Новичок | N4. Superset или Grafana: что смотреть мне? | `index.md:16` -> `start/index.md` -> `start/architecture-in-5-minutes.md:31,33` -> `architecture/context.ru.md:13` | 1 | Grafana тоже имеет бизнес-дашборд Marketplace: `OPERATIONS.md:731`, `observability/grafana/dashboards/marketplace.json` | вывод «бизнесу Superset, инженеру Grafana» не сформулирован; у двух дашбордов разные датасеты |
| Новичок | N5. Чем отличаются `stg_*`, `int_*`, `fct_*`, `dim_*`, `mart_*`, что из этого мне можно читать? | `roles/newcomer.md:9` -> `start/glossary.md:75-77`; `roles/newcomer.md:13` -> `guides/query-gold.ru.md:85` и Запрос 0 с выводом (`:128-141`) | 3 | `rules.json:12` | готовый запрос и вывод есть |
| Новичок | N6. «Data through 18 Jul 2026», а сегодня декабрь: данные сломаны? | `roles/newcomer.md:9` -> `start/glossary.md:89`; `guides/query-gold.ru.md:61` («Самая новая дата это дата реплея, а не сегодняшняя») | 2 | `OPERATIONS.md:496`; Q2 max 2026-07-18 | верно |

Средние: аналитик 1,0; бизнес-аналитик 1,33; новичок 2,17.

## 2. Чек-лист потребителя данных

| Пункт | Статус | Где (file:line) | Что дописать |
|---|---|---|---|
| Доступ и подключение | частично | `guides/query-gold.ru.md:40-46` (CLI через `docker exec`), `:80-86` (SQL Lab), `README.md:90-95`, `OPERATIONS.md:56-80` | внешний клиент (JDBC, Python), что пароля в Trino нет; маршрут аналитика без пункта про Superset (`roles/analyst.md:5-14`); F-7, F-10 |
| Права только на чтение | частично | Trino: `query-gold.ru.md:33-36`, `OPERATIONS.md:300-348`; Superset: вход один, `admin` (`README.md:92`, `DECISIONS.md:520` «one user on one laptop») | на странице потребителя сказать, что в Superset все админы и правки графиков бандла затираются импортом (`OPERATIONS.md:461-463`); F-17 |
| Свежесть и расписание | частично | `gold-catalog.md:139,141`; `start/glossary.md:47` (silver раз в 5 минут); `OPERATIONS.md:494-496` (кэш 300 с, Data through) | запросы «данные по», «последнее слияние», «последняя сборка gold» с выводом; F-6 |
| Каталог gold с описанием колонок | частично | `stage/ru/reference/gold-catalog.md` (8 разделов, описание у 8 из 8 моделей); `columns.md:65-142` | gold: 50 из 81 колонки с описанием, 61,7% (Q1 против `_core.yml`, `_marts.yml`); dim_customers 0/8, dim_products 0/10, dim_sellers 0/4, fct_orders 17/22, fct_order_items 12/14, mart_seller_performance 5/7, mart_daily_sales 9/9, mart_delivery_sla 7/7. Silver: 4 из 45 колонок контракта, 8,9% (`contracts/silver/*.json`), с тремя техническими 7 из 48, 14,6%; F-4 |
| Определения метрик с фильтрами | есть | `data/metrics.ru.md:7-30`, `repo/dbt/models/docs.md:1-71` | метрики Superset на `fct_orders` для отмен и доставки в таблицу (F-2); `paid_orders`, `in_transit_orders` (`fct_orders.yaml:42-46,110-114`) нигде не описаны; якоря блоков: Б-3 |
| Оговорки и ловушки данных | частично | отмены, удаления, даты, области имён: `data/metrics.ru.md:24-30`, `start/glossary.md:38,89-90`; `query-gold.ru.md:77` (Р-6) | якорь периода Superset, 297 заказов с расхождением оплат, 23 доставки раньше перевозчика (`_tests.yml:11-14`), 793 заказа без позиций (`columns.md`/`_core.yml:4-5`), 154 заказа в shipped (`context.ru.md`, D13), неполный первый год, наивное время (`contracts/README.md:30`), `dim_customers.orders_count` со всеми статусами; F-5, F-8 |
| Описание дашбордов Superset | нет | только «13 charts» (`README.md:112`), снимок `README.md:12`, обрывки `data/lineage.ru.md:35,43`; Grafana одной строкой `OPERATIONS.md:731` | список 13 графиков: метрика, датасет, фильтры, период; F-3 |
| Lineage от метрики до источника | частично | GMV по колонке `data/lineage.ru.md:21-31` (D06); дата и доля вовремя `:43` (D07); остальные метрики только D05 по таблицам; полный граф `reference/dbt-docs.md` (сборка вручную, артефакты от 2026-11-27) | для AOV, доли отмен, оценки отзывов хватит строки «колонка источника» в таблице метрик |
| Глоссарий (15 терминов страниц потребителя) | частично, 10 из 15 | определены: GMV `glossary.md:80`, AOV `:81`, On-time rate `:82`, Soft delete `:38`, Grain `:78`, Mart `:77`, Replay date shift `:89`, Business vs processing time `:90`, Asset `:72`, `lake_ro` внутри Trino `:83`. Нет: Canceled GMV, Cancellation rate, Freight share, датасет и метрика Superset. Двусмысленно: Watermark `:49` только про Spark, а `columns.md:86,110` и `data/lineage.ru.md:11` говорят о водяном знаке `mart_daily_sales` | 6 строк и уточнение Watermark; читатель в `glossary.md:3` «новичок и ученик», аналитика нет; F-12 |
| «Число не сходится» или FAQ | нет | поиск по `не сход`, `FAQ`, `mismatch` на страницах потребителя: 0 (части разбросаны: `docs.md:64-70`, `OPERATIONS.md:733-735`) | раздел из 8 проверок по порядку; F-9 |
| Процесс «хочу метрику» для не-инженера | частично | `roles/business-analyst.md:15`, `guides/change-process.ru.md:73` | шаблон заявки и адресат; решение владельца; F-11 |
| ERD и состояния заказа | есть | `data/erd.ru.md` (D08, D09; D09 перечисляет все 83 колонки с seed), `architecture/context.ru.md:29-55` (D13), BPMN D12 | нет |

## 3. Пары ru и en

Факт: скрипт `scratchpad/cmp_tokens.py` сравнил числа, inline code и
цели ссылок в 11 парах (`start/what-is-this`, `start/first-run`, `start/glossary`,
`start/architecture-in-5-minutes`, `roles/analyst`, `roles/business-analyst`, `roles/newcomer`,
`data/metrics`, `data/lineage`, `data/index`, `data/erd`): расхождений нет (лишние только цифры из
кириллических якорей en). Тест пар требует совпадения inline code (`handbook/tests/test_translations.py:3-6,145-147`).
По смыслу прочитаны 6 пар: `roles/analyst`, `roles/business-analyst`, `data/metrics`,
`data/lineage`, `start/what-is-this`, `start/first-run` (и выборка `start/glossary`). Пропущенных
абзацев нет (число строк совпадает у всех пар). Расхождения:

- `start/what-is-this.en.md:44`: «the glossary goes both ways: the term in English, the explanation
  in Russian» и «Start Here, the lessons and the routes are written in Russian». На en-сайте
  глоссарий объясняет по-английски (`start/glossary.en.md:3` «the explanation is in the language of
  the page»), Start Here и маршруты переведены. Перенесено из ru без адаптации (F-15).
- `start/first-run.en.md:20,37,54`: в английском тексте `<сервис>`, `<имя>`, `make chaos-<имя>`;
  причина: тест пар требует одинаковый inline code (F-16).
- Обратное (низкое): в `guides/change-process.ru.md` около 10 ссылок с английским текстом («What is
  this platform», «Quality gates», «Guides index», «Add a dbt model, metric or gold column»); F-21.

## Находки

| # | Серьёзность | Файл:строка | Что не так | Предложение правки (страница, что, объём) | Стенд или решение владельца |
|---|---|---|---|---|---|
| F-1 | высокая | `repo/OPERATIONS.md:470-475` (единственное место); `roles/analyst.md:5-14`, `data/metrics.ru.md` без него | Факт: «Last quarter» и все относительные периоды Superset считаются от `SUPERSET_DATA_ANCHOR` (`superset_config.py:99-101`, умолчание 2026-07-01 `compose.yaml:775`). Вывод: аналитик назовёт плитку 2,69M «прошлым кварталом» от сегодня (Q3) или не сведёт её со своим запросом; на страницах потребителя этого нет | `guides/query-gold.ru.md` и `.md`, раздел Superset SQL Lab, и `data/metrics.ru.md`/`.md`: абзац «Периоды дашборда» с датами 2026-04-01..2026-06-30 и запросом-эквивалентом с выводом Q3 (2687103.87); 8-10 строк на язык | стенд только select; решения не нужно |
| F-2 | высокая | `data/metrics.ru.md:17`, `data/metrics.md:17` (и строки 14-16) | Факт: доля отмен указана только как `mart_seller_performance.cancellation_rate`; плитка и график дашборда берут метрику Superset на `fct_orders` (`fct_orders.yaml:78-82`, `kpi_cancellation_rate.yaml`, датасет `ab73c7d5`). Q4: дашборд 0,39%, среднее по витрине продавцов 0,51%, взвешенное 0,16%. То же для `delivered_orders`, `late_orders`, `avg_delivery_days` (`fct_orders.yaml:86-106`, график `delivery_sla.yaml`). Связано с Б-4, но не повтор | в строки 14-17 таблицы добавить метрику Superset на `fct_orders` со ссылкой на строку yaml; под таблицей: «`mart_seller_performance` это зерно продавец и месяц, для доли по компании считайте по `fct_orders`» и запрос; 6-8 строк на язык | стенд только select |
| F-3 | средняя | нет страницы; `README.md:112`, `data/lineage.ru.md:35,43` | Факт: 13 графиков (`docker/superset/dashboards/charts/*.yaml`), фильтры Period и Customer state, метрики датасетов нигде не перечислены; `paid_orders`, `in_transit_orders` не описаны | новая страница `data/dashboards` (ru, en) или генератор в `handbook/tools/gen_reference.py` из `charts/*.yaml` (`slice_name`, `description`, `viz_type`, датасет, метрики, `time_range`); вручную около 30 строк на язык, генератором 80-120 строк кода с тестом; ссылки с маршрутов аналитика и бизнес-аналитика | решение владельца: вручную или генератор |
| F-4 | средняя | `stage/ru/reference/columns.md:99-101,118-119`; `roles/analyst.md:11` («описание каждой колонки»); `handbook/tools/gen_reference.py:156-213` | Факт: словарь берёт колонки только из yml dbt; 31 из 81 колонки gold нет или без описания (Q1). Раздел «Gold» содержит `stg_*`, `int_*` (`columns.md:69,125-141`), которые `lake_ro` не отдаёт | (а) генератор: все колонки модели (из `select` модели или каталога dbt) с пометкой «не описана», отдельно витрины и staging; 30-40 строк кода и тест; (б) описания 31 колонки в `dbt/models/marts/_core.yml`, около 60 строк yml, `make dbt-parse`; (в) пока нет (б), поправить формулировку `roles/analyst.md:11` | (б) это файлы платформы на `main`: решение владельца |
| F-5 | средняя | `repo/dbt/models/docs.md:64-70` (`name_scopes`), `columns.md:99` | Факт: `dim_customers.orders_count` и `is_repeat` считают живые заказы любого статуса, отменённые и `unavailable` тоже (`dim_customers.sql:5-12,44,59`); третье значение `orders_count` в `name_scopes` не названо. Q5: 2883 повторных клиента | строка в `name_scopes` и описания в `_core.yml` (3-6 строк), упоминание в строке «Заказы» `data/metrics` | `dbt/` на `main`: решение владельца |
| F-6 | средняя | `stage/ru/reference/gold-catalog.md:141` («no gauge for the age of gold»); `guides/query-gold.ru.md` без шага про свежесть | Факт Q2: `select committed_at from "fct_orders$snapshots" order by committed_at desc limit 1` работает от `superset` и даёт 2026-11-20 20:28:20 UTC; `max(updated_at)` даёт последнее слияние silver, `max(purchase_date)` дату «по» | в G1 шаг «Насколько свежие данные» с тремя запросами и выводом; в тексте свежести генератора (`gen_reference.py:887`) ссылка на шаг; 12-15 строк на язык | стенд только select |
| F-7 | средняя | `guides/query-gold.ru.md:40-46` | Факт: подключение только через `docker compose exec`; внешнего клиента нет, хотя с хоста Trino доступен без пароля (`dbt/profiles.yml:7-10`, `compose.yaml:485`) | в G1 подраздел «Из своего клиента»: хост `127.0.0.1`, порт 8080, пользователь `superset`, без пароля, каталог `lake_ro`, схема `gold`; строка JDBC и 5 строк Python; метка Not proven до прогона; 12 строк на язык; формат строки JDBC сверить через context7 при правке | для Measured нужен один select с хоста; решения не нужно |
| F-8 | средняя | `engineering/tests.md:33` (вне маршрута, без чисел); `repo/dbt/tests/_tests.yml:6-14` | Факт: известные аномалии и границы данных (297 заказов с оплатой не равной позициям и доставке, 23 доставки раньше перевозчика, 793 заказа без живых позиций, 154 в shipped, история с 2024-08-09, 80% загружено сразу, наивное время `contracts/README.md:30`) не собраны для потребителя | раздел или страница «Оговорки данных»: таблица оговорка, сколько, где видно, как учесть; ссылки с маршрутов аналитика и бизнес-аналитика; около 25 строк на язык | стенд только select (числа уже есть) |
| F-9 | средняя | нет раздела (поиск `не сход`, `FAQ` пуст) | Факт: ответы на «не сходится» разбросаны: `docs.md:64-70`, `query-gold.ru.md:77`, `OPERATIONS.md:494-496,733-735` | раздел «Число не сходится: проверьте по порядку»: период дашборда, статус, `is_deleted`, суммирование `orders_count`, кэш 300 с, отставание gold, оплаты против позиций, Grafana против Superset; 10-12 строк на язык, можно вместе с F-8 | нет |
| F-10 | средняя | `roles/analyst.md:5-14` | Факт: в маршруте аналитика нет ни Superset (адрес, вход, дашборд), ни G1 в нумерованном списке (G1 только внизу, `:16`) | два пункта: «Superset: адрес и вход» (`README.md:92`, `OPERATIONS.md#superset-profile-bi`) и «Подключиться и читать gold»; плюс страница F-3; 2-3 строки на язык | нет |
| F-11 | средняя | `roles/business-analyst.md:15`, `guides/change-process.ru.md:73`, `gold-catalog.md:148` | Факт: согласуют «владелец данных» и «владелец платформы данных», но кто это и как к ним обратиться, не сказано; шаблона заявки на метрику нет | в G4 или на маршруте бизнес-аналитика «Заявка на метрику»: вопрос бизнеса, формула, зерно, фильтры статуса и удалений, дата (покупки), знаменатель, потребитель, согласующий; 10-12 строк на язык | решение владельца: кто владелец данных и канал; `meta.owner` в dbt по желанию |
| F-14 | средняя | `start/first-run.md:69`, `.en.md:69` | Факт: «Порядок первой сессии», шаг 4: «`make trino` и несколько select по silver.orders и по витринам gold»; G1 велит для анализа `make trino` не открывать (`guides/query-gold.ru.md:21`, `:103`) | шаг 4: «gold через `lake_ro` по G1; `make trino` только для silver и bronze и только select»; 1 строка на язык | нет |
| F-12 | низкая | `start/glossary.md:3,49` | см. чек-лист: 4 термина нет, Watermark двусмыслен, аналитик не назван читателем | 6 строк и правка строки Watermark; 8 строк на язык | нет |
| F-13 | низкая | `data/lineage.ru.md:47`, `data/lineage.md:47` | Факт: «Имена и типы колонок по таблицам: словарь колонок», но в разделе Gold словаря типов нет (`columns.md:67`); типы есть в Trino (Q7) | или колонка типа в генераторе, или текст «типы gold: `describe <таблица>`» плюс запрос в G1; 1-2 строки | нет |
| F-15 | низкая | `start/what-is-this.en.md:44`; `start/what-is-this.md:44` | en говорит, что объяснения глоссария на русском, а Start Here и маршруты только на русском; ru называет главы Architecture и Data Reference английскими, хотя на ru-сайте они переведены | переписать абзац под язык страницы («язык оригинала»); 1-2 строки на язык | нет |
| F-16 | низкая | `start/first-run.en.md:20,37,54` | кириллица в inline code англ. страницы | в обеих парах нейтральные `<service>`, `<name>` (тест пар требует равенства); 3 строки на язык | нет |
| F-17 | низкая | `guides/query-gold.ru.md:80-86` | Факт: у Superset одна учётка `admin` (`README.md:92`, `superset_config.py:37`, `DECISIONS.md:520`); правка графика бандла затирается следующим импортом (`OPERATIONS.md:461-463`, `import_bundle.py:6,56-58`). На странице потребителя этого нет. Гипотеза, не проверено: админ Superset может завести своё подключение к каталогу `lake` | 3 строки в G1: учётка одна, свои графики сохранять копией, бандл перезаписывается | решение владельца: модель доступа департамента (оставить одного пользователя и так написать) |
| F-18 | низкая | `README.md:111-112` | есть список закрытых вопросов, нет списка «чего в gold нет» (способы оплаты, тексты отзывов, когорты, атрибуты товара в витринах) | 5-6 строк в `data/metrics` или маршрут бизнес-аналитика | README на `main`: решение владельца; страница справочника без решения |
| F-19 | низкая | `columns.md:69,125-141` | под заголовком «Gold» staging и intermediate, недоступные потребителю | разделить в генераторе (часть F-4а) | нет |
| F-21 | низкая | `guides/change-process.ru.md:13-16,22-26,32-38` | английский текст ссылок на русской странице | перевести тексты ссылок; около 10 мест | нет |
| F-22 | низкая | `docs/evidence.md:430` | запись 2026-11-06 говорит `overwrite=False` для датасетов и графиков; с `4a237fe` (2026-11-12) `overwrite=True` (`import_bundle.py:6,56-58`) | пометка «до 4a237fe» в записи; 1 строка | `docs/` на `main`: решение владельца |

Итого 21 находка: высоких 2, средних 10, низких 9 (F-20 о `paid_orders` и `in_transit_orders` влита в F-3).

## Инструкции в данных

В прочитанных файлах и выводе команд инструкций, адресованных агенту, не встречено; исполнять было нечего.

## Не проверено

- Пауза DAG `silver_upsert` и `dbt_build` сейчас (Airflow API не входит в разрешённые GET):
  `curl -s 127.0.0.1:8090/api/v2/dags` по «ок».
- Подключение внешнего клиента с хоста (JDBC, Python): `uv run --no-project --with trino python -c "..."` select к `127.0.0.1:8080`.
- Вход в Superset UI, SQL Lab, поведение фильтров на графиках: не открывались.
- Фактическое значение `SUPERSET_DATA_ANCHOR` в `.env` (файл не читался): вывод 2026-07-01 по совпадению Q3 с плиткой `docs/evidence.md:451`.
- Гипотеза F-17 о подключении админа Superset к каталогу `lake`.
- Пары ru и en вне перечисленных 11; генерируемые страницы `reference/` только на ru.
- Уроки `learn/` по существу (исключены брифом).
- `git status --short`, `git diff --stat` в конце не запускались: стоп по указанию координатора; репозиторий не правился (запись только в scratchpad).

## Итог

Уровень по ролям:
- Аналитик данных и BI: 1 из 3 (среднее 1,0). Метрики, фильтры и путь GMV находятся (P06), но
  подключение из своего клиента, свежесть, период дашборда, незадокументированные колонки, аномалии
  и адресат закрыты частично.
- Бизнес- и системный аналитик: 1 из 3 (среднее 1,33). Процесс заказа, статусы и определения есть;
  описания дашборда, границ покрытия gold и процесса заявки на метрику нет.
- Новичок: 2 из 3 (среднее 2,17). Запуск, логин, слои и даты находятся за 2-3 перехода, часть с
  готовыми командами; спотыкается о выбор дашборда и о `make trino` в первой сессии.

5 главных правок по убыванию пользы:
1. Страница «Дашборд Marketplace» (F-3, F-1, F-10): 13 графиков с метрикой, датасетом и фильтрами,
   периоды от `SUPERSET_DATA_ANCHOR`, ссылки с маршрутов аналитика и бизнес-аналитика. 30-40 строк на язык.
2. Раздел «Оговорки данных и почему число не сходится» (F-8, F-9, F-5). 35 строк на язык.
3. Таблица метрик: метрики Superset на `fct_orders` для отмен и доставки, оговорка про зерно
   витрины продавцов (F-2). 8 строк на язык.
4. Дополнения G1: свой клиент, три запроса свежести с выводом, факты о входе в Superset (F-7, F-6,
   F-17). 30 строк на язык, select на стенде.
5. Полнота словаря колонок: генератор со всеми колонками и описания 31 колонки в `_core.yml`
   (F-4); вторая часть на `main`, решение владельца.
