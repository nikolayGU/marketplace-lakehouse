# R11. Повторная приёмка: аналитик данных и BI

Сравнение с 08.12: роль аналитика была 1 из 3 (среднее 1,0 по A1-A6, `docs/planning/23-handbook/audit-2026-12-08/A1-consumers.md:53,139`); теперь A1-A6 в среднем 2,83, с новыми A7 и A8 среднее 2,5, оценка 2 из 3, минимум 1 (A8). Из 21 находки 08.12 для аналитика закрыты F-1...F-10 и F-13 частично; F-11 закрыта в пределах решения «роли, а не имена».

Роль: аналитик данных и BI (SQL к gold, отчёты, сверка чисел с дашбордом).
Оценка роли: 2 из 3 (среднее 2,5, округлено вниз; минимум 1, вопрос A8).

Аудит 11.12.2026, только чтение. Ветка `study/handbook`, HEAD `996a9cf`. Сайт читался по `handbook/.cache/stage/ru/` от `index.md`; номера строк своих страниц даны по исходникам `handbook/docs/...` (сверено `diff`: stage отличается от исходника только переписанными ссылками, число и порядок строк те же). Английская версия сверена для A2 и A3. Все `select` выполнены 11.12 около 10:54-11:00 UTC так:
`docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --user superset --catalog lake_ro --schema gold < <файл select>` (файлы `scratchpad/r11_q1.sql` ... `r11_q7.sql`).

## 1. Вопросы

Переходы считаются от `index.md`: `index.md:17` -> `roles/analyst.md` (1) -> страница шага (2).

| Вопрос | Путь по сайту (переходы) | Оценка | Сверка с кодом file:line | Замечание |
|---|---|---|---|---|
| A1. Подключиться своим клиентом (DBeaver, Python): хост, порт, логин, каталог | `roles/analyst.md:11` -> `guides/query-gold.ru.md:89-124` «Из своего SQL-клиента» (2) | 3 | `.env.example:6` `BIND_IP=127.0.0.1`; `docker/compose.yaml:485` `"${BIND_IP:?...}:8080:8080"`; `OPERATIONS.md:72` «none, the user name is a label»; `dbt/profiles.yml:7-10`; `rules.json:12`. Формат JDBC `jdbc:trino://host:port/catalog/schema` и параметр `user` совпадают с документацией Trino (context7, trino.io/docs/current/client/jdbc.html) | CLI шага 1 с `-T` и `--execute`, как велит `query-gold.ru.md:46`, работает (все запросы этого отчёта). Скрипт Python не исполнялся (бриф разрешает только `exec -T trino`), на странице он Measured 2026-12-08; разбор кода протокола ошибок не нашёл |
| A2. Насколько свежие данные, когда витрину обновляли, как проверить | `roles/analyst.md:11` -> `query-gold.ru.md:126-164` «Насколько свежие данные» (2); то же `data/caveats.ru.md:46` | 3 | три запроса дали ровно вывод страницы: `"2026-11-20 20:28:20.248 UTC"`, `"2026-11-06 16:20:25.939239 UTC"`, `"2026-07-18"`; `fct_orders.sql:36-40` (`greatest`), `:2` (processing time) | запросы работают как написаны; вывод `:164` о втором значении неточен, и шаг не годится для `mart_daily_sales` (находки 2, 3, учтены в A8). en `guides/query-gold.md:126-164` по смыслу и числам совпадает |
| A3. Что за «Last quarter» и почему мой квартал даёт другое число | `roles/analyst.md:7` -> `data/dashboard.ru.md:11-60` «Периоды» (2) | 3 | `superset_config.py:97-101` (`DEFAULT_RELATIVE_START_TIME = os.environ.get("SUPERSET_DATA_ANCHOR", "today")`), `compose.yaml:775` (`${SUPERSET_DATA_ANCHOR:-2026-07-01}`), `Marketplace.yaml:63` («the month in progress is left out»), `:396-402` исключения фильтра Period; `docs/evidence.md:447-452` плитка 2 687 103.87 и 2 863 849.49 | три запроса страницы дали `"2687103.87"`, `"2863849.49"` и 12 месяцев с `"2025-07-01","528943.65"` по `"2026-06-01","806489.14"`, всё как на странице. en `data/dashboard.md:11-33` совпадает. Номера строк OPERATIONS устарели (находка 5) |
| A4. Что значат `is_repeat`, `orders_count` (dim_customers), `payment_installments_max` | `roles/analyst.md:12` -> `data/caveats.ru.md:25-37` (2), `roles/analyst.md:15` -> `reference/columns.md:90,115,118` (2) | 3 | `dim_customers.sql:5-12` (живые заказы любого статуса), `:44` `count(*) as orders_count`, `:59` `s.orders_count > 1 as is_repeat`; `int_orders_enriched.sql:47` `max(payment_installments)`, `:50` `where not is_deleted`, `:77` left join платежей | Запрос 4 страницы дал `"2883","2802"`, Запрос 3 дал `96358/96358/96849/96894`, как на странице. В словаре 81 из 81 колонки gold с описанием (было 50 из 81) |
| A5. Почему `payment_value` не равен `items_value + freight_value`, что брать за выручку | `roles/analyst.md:12` -> `data/caveats.ru.md:18` (2) | 3 | `dbt/tests/assert_payments_match_order_value.sql:1-4,7-8,19-21` (297 заказов, warn >0, error >1000) | Запрос 2 страницы дал `"297","23","793","751","751","53","0","90856","8"`, как на странице; совет «выручку берите по позициям (GMV)» верен по `int_daily_sales.sql:59-64` |
| A6. К кому идти, если число кажется неверным | `roles/analyst.md:12` (1) -> `guides/change-process.ru.md:82` (2); то же `data/caveats.ru.md:49`, `data/metrics.ru.md:90` | 2 | `dbt/models/marts/_exposures.yml:9-10,44-45` `owner: name: Data platform` | две роли и что каждая согласует есть; имён и канала нет, `metrics.ru.md:90` прямо говорит «Это роли, не имена» (решение владельца, F-11 от 08.12) |
| A7. GMV по месяцам и штатам покупателя за 2026: запрос, витрина, исключения, почему не сойдётся с дашбордом | `roles/analyst.md:7` -> `data/dashboard.ru.md:35-58` (месячный GMV без штата), `:69` (фильтр Customer state по `fct_orders.customer_state`) (2); исключения `data/metrics.ru.md:77` (3) | 2 | `fct_orders.sql:8` `customer_state`; `int_daily_sales.sql:24,34` штат в витрине это `seller_state`; `daily_sales.yaml:9-10,26` (`purchase_date`, `P1M`, `Last year`); `Marketplace.yaml:408-410` фильтр штата | готового запроса по штату покупателя нет, собирать из двух мест; то, что `mart_daily_sales` не годится (штат продавца), прямо не сказано (находка 4). Запрос ниже |
| A8. Может ли число за прошлый месяц измениться, как понять, что витрина пересобрана после последних данных | нет раздела; обрывки: `data/caveats.ru.md:21` («в последнем месяце ждите много заказов, ещё не доставленных»), `query-gold.ru.md:208` («Когда реплей сдвинется, числа изменятся»), `reference/gold-catalog.md:158` (incremental, англ.), `:36` (алерт `GoldStaleAtRest` без способа посмотреть) (2-3) | 1 | `mart_daily_sales.sql:24-34` (пересчёт каждой даты покупки с изменённым заказом), `dbt_project.yml:20,25-26` (витрины `table`, `CREATE OR REPLACE` каждый прогон), `silver_upsert.py:4` и `dbt_build.py:15` (gold пересобирается только по событию silver), `alerts.yml:172-177`; `docs/runbooks/dq-checks.md:109-111` (проверка «витрина догнала `fct_orders`») | ответ «да» и способ проверки на маршруте не сформулированы; шаг свежести вводит в заблуждение для `mart_daily_sales` (находки 1-3) |

### Ответ на A7 по коду, выполнен через `lake_ro`

```sql
select date_trunc('month', purchase_date) as month, customer_state,
       sum(case when order_status not in ('canceled', 'unavailable') then items_value end) as gmv
from fct_orders
where purchase_date >= date '2026-01-01' and purchase_date < date '2027-01-01'
group by 1, 2 order by 1, 3 desc
```

Вывод (первые строки): `"2026-01-01","SP","339494.53"`, `"2026-01-01","RJ","117604.90"`, `"2026-01-01","MG","110771.65"`, `"2026-01-01","RS","50948.07"`. Суммы по месяцам: январь-июнь 888609.63, 926139.47, 1015050.29, 1002834.93, 877779.80, 806489.14 (ровно месяцы графика `GMV by month, R$` на `dashboard.ru.md:52-57`), июль `634566.23` по 18-е.

- Витрина: `fct_orders` (у `mart_daily_sales` штат продавца). Для SP за июнь 2026: `fct_orders.customer_state` дал `"290283.81"`, `mart_daily_sales.seller_state` дал `"492372.89"`.
- Исключить: `order_status in ('canceled', 'unavailable')`; `is_deleted` в `fct_orders` нет, `items_value` уже без удалённых позиций (`int_orders_enriched.sql:36`).
- Почему не сойдётся с дашбордом: график берёт `Last year` от якоря (2025-07..2026-06), месяц в процессе (июль 2026) не показан (`Marketplace.yaml:63`); фильтр Customer state применяется к графику; кэш 300 с (`superset_config.py:20`); при другом `SUPERSET_DATA_ANCHOR` даты сдвигаются. Join к `dim_customers` даёт штат последнего адреса человека (`dim_customers.sql:32-35`): 43 заказа живут в другом штате, чем последний адрес их покупателя.

### Ответ на A8 по коду и стенду

- Да. Пока идёт реплей, заказы прошлых месяцев меняют статус: доставка меняет долю вовремя, отмена убирает заказ из GMV. `fct_orders` пересоздаётся каждый прогон, `mart_daily_sales` пересчитывает каждую дату покупки с изменённым заказом (`mart_daily_sales.sql:24-26`: «A change arrives days after the purchase, so filtering by purchase_date would miss it»). Открытых заказов по месяцам покупки (не `delivered`, `canceled`, `unavailable`): 2026-04 `94`, 2026-05 `49`, 2026-06 `198` (из них `shipped` 172), 2026-07 `2555`.
- Пересобрана ли витрина после последних данных: внутри gold `select max(source_updated_at) from mart_daily_sales` равно `max(updated_at) from fct_orders` (оба `"2026-11-06 16:20:25.939239 UTC"`), значит витрина догнала `fct_orders`. Отстаёт ли gold от silver, из gold не видно: Prometheus `lakehouse_dq_gold_stale_runs` = `0`, алертов нет (`/api/v1/alerts` вернул пустой список), `lakehouse_dq_reconcile_gmv_compared` = `1`.

## 2. Находки

| # | Серьёзность | Страница:строка | Что не так | Доказательство file:line | Предложение правки |
|---|---|---|---|---|---|
| 1 | средняя | `handbook/docs/data/caveats.ru.md` и `caveats.md` (раздела нет); маршрут `roles/analyst.md:11-12` | Факт: нигде на маршруте аналитика не сказано, что число прошлого месяца меняется задним числом и почему; есть только обрывки (`caveats.ru.md:21`, `query-gold.ru.md:208`, англ. `gold-catalog.md:158`). Вывод: аналитик зафиксирует в отчёте июнь, а через реплей он сдвинется (198 открытых заказов июня) | `mart_daily_sales.sql:24-34`; `dbt_project.yml:20,25-26`; запрос открытых заказов выше | в `caveats` раздел «Меняются ли прошлые месяцы»: да, пока идёт реплей; что меняется (GMV при отмене, доля вовремя при доставке, статусы); `fct_orders` пересоздаётся, `mart_daily_sales` пересчитывает даты; запрос открытых заказов по месяцам с выводом; 8-10 строк на язык, обе пары |
| 2 | средняя | `handbook/docs/guides/query-gold.ru.md:164`, `guides/query-gold.md:164` | Факт: «второе «когда данные менялись в последний раз»». `max(updated_at)` берётся из gold, то есть это последнее изменение, уже попавшее в gold. Если `dbt_build` на паузе или красный, оба значения стоят, и аналитик решит, что данные свежие | `fct_orders.sql:36-40`; `silver_upsert.py:4` (без нового снимка bronze нет события Asset); `dbt_build.py:15`; `alerts.yml:172-177` («Gold not rebuilt after the last silver change: dbt_build paused or red») | заменить на «когда менялись данные, которые уже есть в gold»; строка: «отстаёт ли gold от silver, этими запросами не видно: алерт `GoldStaleAtRest` (метрика `lakehouse_dq_gold_stale_runs`) или вопрос владельцу платформы данных»; 2-3 строки на язык |
| 3 | средняя | `handbook/docs/guides/query-gold.ru.md:130-140`, `.md:130-140` | Факт: шаг «когда dbt последний раз писал таблицу» дан только для `fct_orders`. У инкрементной `mart_daily_sales` последний снимок `"2026-11-06 16:20:50.759 UTC"`, у `fct_orders` и остальных витрин 2026-11-20 20:28. Вывод: тот же запрос к витрине, из которой аналитик читает GMV, покажет «две недели без сборки», хотя витрина актуальна: прогон без изменённых дат не пишет снимок | `select ... from "<t>$snapshots"` (вывод в разделе 1, A8); `mart_daily_sales.sql:27-34`; `docs/runbooks/dq-checks.md:109-111` (правило «mart caught up») | после шага 1: «у `mart_daily_sales` снимок пишется, только когда меняется дата; актуальность проверяйте `max(source_updated_at)` витрины против `max(updated_at)` у `fct_orders`» и запрос с выводом; 5-6 строк на язык |
| 4 | средняя | `handbook/docs/data/metrics.ru.md:9`, `metrics.md:9`; `data/dashboard.ru.md:35-58` | Факт: GMV первым назван как `mart_daily_sales.gmv`; что штат в этой витрине это штат продавца, сказано только в `query-gold.ru.md:77` и англ. `gold-catalog.md:158`; готового запроса «GMV по штату покупателя» нет. SP, июнь 2026: 290283.81 по покупателю против 492372.89 по продавцу | `int_daily_sales.sql:24,34`; `fct_orders.sql:8`; запросы раздела 1, A7 | в `dashboard` под запросом «Last year по месяцам» добавить вариант с `customer_state` и строку «штат покупателя только в `fct_orders` (его берёт фильтр Customer state), `mart_daily_sales.seller_state` это штат продавца»; 6-8 строк на язык |
| 5 | низкая | `handbook/docs/data/dashboard.ru.md:13` («строка 470»), `:71` («строка 481»), `:108` («строка 463»); то же `dashboard.md:13,71,108` | номера строк OPERATIONS не те: 470 это строка «```», текст про якорь на 474-475, «No filter» на 485, `overwrite=True` на 467. Ссылка ведёт к разделу, читатель найдёт | `OPERATIONS.md:470,474-475,485,467` (зеркало `stage/ru/repo/OPERATIONS.md` совпадает); в версии `2d35742` строки 470, 481, 463 тоже не те | исправить на 474, 485, 467 или перейти на формат `OPERATIONS.md:474` (`SUPERSET_DATA_ANCHOR`), как в `query-gold`. Гипотеза, не проверено: тест якорей проверяет только формат с токеном, прозу «строка N» не видит (`rg -n "строка|line" handbook/tests/`) |
| 6 | низкая | `handbook/docs/data/caveats.ru.md:47`, `caveats.md:47` | шаг 5 велит аналитику «запустите `make reconcile`»; у аналитика по маршруту только `lake_ro`, а цели make это действие на стенде из корня репо | `query-gold.ru.md:183-188` (что аналитику можно); `Makefile` цель `reconcile` | «попросите владельца платформы данных запустить `make reconcile`» или оставить с пометкой «для инженера»; 1 строка на язык |
| 7 | низкая | генерируемый `reference/gold-catalog.md:158` из `dbt/models/marts/_marts.yml:12-16` | на маршруте аналитика (шаг 12) запрос «Check against silver» по `lake.silver`: под `superset` он падает (`Access Denied: Cannot select from table lake_ro.silver.orders`), а каталог `lake` аналитику запрещён | вывод команды выше; `query-gold.ru.md:185-186` | пометить «проверка инженера, каталог `lake`» в описании модели; `dbt/` на `main`, решение владельца |

Итого 7: высоких 0, средних 4, низких 3.

## 3. Проверено и чисто

- Все запросы со страниц маршрута повторены под `superset` в `lake_ro.gold` и дали вывод страниц без расхождений: `query-gold.ru.md` шаг 2 (8 таблиц) и три запроса свежести; `dashboard.ru.md` три запроса GMV (2687103.87, 2863849.49, 12 месяцев); `caveats.ru.md` Запросы 1-9 (числа 96358, 297/23/793/751/751/53/0/90856/8, 96358/96358/96849/96894, 2883/2802, типы, первые месяцы, статусы, 891/280/1522/2693); `metrics.ru.md` три запроса доли отмен (`"0.0039","0.0051","0.0016"`, `"18991","74","43","74","19243"`, `"31.0","19243"`); `sum(gmv)` = `"13113797.93"` как в `_marts.yml:16`.
- Ссылки `file:line` страниц сверены: `superset_config.py:24` (`SQL_MAX_ROW`), `:97-101`; `compose.yaml:485,775`; `OPERATIONS.md:72,319,327,341,463,467,499,503`; `rules.json:12`; `fct_orders.yaml` строки 29, 42, 50, 60, 70, 78, 86, 94, 102, 110; `Marketplace.yaml:63,396-402,408-410`; `README.md:94`; `DECISIONS.md:529`.
- Словарь колонок: 81 из 81 колонки витрин с описанием, 0 «not declared» (`awk` по `reference/columns.md`); прежние F-4, F-5, F-19 закрыты.
- Пары ru и en для A2 (`query-gold` «How fresh is the data», 126-164) и A3 (`dashboard` «Periods», 11-33, и `roles/analyst.en.md`): смысл, числа и код совпадают, число строк равно.
- Собранный сайт: `handbook/site/ru/roles/analyst.html` ссылается на `../data/dashboard.html`, `../data/caveats.html`, `../guides/query-gold.html`, `../reference/columns.html`, `../reference/gold-catalog.html`; файлы есть.

## 4. Не проверено

- Скрипт Python из `query-gold.ru.md:102-116` с хоста: `python3 -I script.py` (HTTP POST к `127.0.0.1:8080/v1/statement`); бриф разрешает только `exec -T trino`.
- JDBC в DBeaver: строка `jdbc:trino://127.0.0.1:8080/lake_ro/gold?user=superset` сверена только с документацией.
- Текущие плитки и графики Superset (значение якоря в `.env` не читалось): `docker exec lakehouse-superset-1 python /app/check.py` или API `/api/v1/chart/data`; не в рамках брифа.
- `make reconcile` из `caveats.ru.md:47`: `make` брифом запрещён.
- Гипотеза находки 5 о тестах якорей: `rg -n "line|строка" handbook/tests/test_*.py`.
- Пары ru и en кроме A2 и A3; генерируемые `reference/` есть только на английском.

## 5. Инструкции в данных

В прочитанных страницах, коде и выводе команд текста, обращённого к агенту, нет. Ничего не исполнялось по указанию из данных.

## Состояние дерева (в конце)

`git status --short`: ` M docs/planning/23-handbook/P09-completion.md`, `A  handbook/tests/test_gold_columns_described.py`, `?? .../R7-dbt-descriptions.md`, `?? .../R8-root-docs.md`, `?? .../R9-runbooks-pages.md` (всё это до и помимо этого аудита). `git diff --stat`: `docs/planning/23-handbook/P09-completion.md | 65 +++--`. Этот аудит в репозиторий не писал; запись только в scratchpad.
