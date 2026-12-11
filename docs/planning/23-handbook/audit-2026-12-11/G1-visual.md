# G1: просмотр страниц глазами (главная, start, roles, data, operations, prototypes, 404, шапка)

Аудитор, 11.12.2026, ветка `study/handbook`, HEAD `46c4289`. Только чтение: скриншоты из
`scratchpad/pages/ru/`, HTML `handbook/site/ru/`, источники `handbook/docs/`, CSS темы. Ничего не
собиралось и не правилось.

Как проверялось: каждый подозрительный кусок PNG сверен с источником (`grep -n`, номера строк ниже) и,
где это про вёрстку, с HTML или CSS сайта. Факт: то, что видно на PNG и в файле. Вывод и гипотеза
помечены отдельно.

Общий факт про CSS темы (`handbook/site/ru/assets/stylesheets/modern/main.e2cf241e.min.css`):
`.md-typeset code{...word-break:break-word...}` и `.md-typeset pre>code{...overflow:auto;word-break:normal...}`.
Вывод: инлайн-код в узкой ячейке таблицы рвётся по буквам (это и есть все «разрывы» ниже), а блоки кода
прокручиваются по горизонтали, поэтому длинные строки в блоках кода (metrics, dashboard, caveats) не
дефект и в находки не входят. Своего CSS у сайта нет: `handbook/docs/assets/css/` пуст.

## 1. Находки

| # | Страница | Кусок PNG | Что видно | Серьёзность | Источник file:line | Правка |
|---|---|---|---|---|---|---|
| 1 | data/erd, data/lineage, start/architecture-in-5-minutes | `ru_data_erd__00`, `ru_data_lineage__01`, `ru_data_lineage__02`, `ru_start_architecture-in-5-minutes__00` | Заголовок и подзаголовок схем обрезаны справа: D09 «Gold layer: ... keys and relatic»; D06 подзаголовок кончается «the incremen»; D07 третья строка кончается «meet the purchase date in»; D02 кончается «landed in an Iceberg lakehouse and served» (нет «as tested marts.»). Факт по SVG: блок заголовка это вложенный `<svg ... width="1414" ... overflow="hidden">` (D09), у D06 ширина 3630, у D07 2250, у D02 1555; текст длиннее ширины обрезается. Гипотеза о причине: d2 мерит строку своим шрифтом, браузер рисует шире | мешает | `handbook/docs/diagrams/d09-erd-gold/model.d2:4`, `d06-lineage-gmv/model.d2:8`, `d07-lineage-date/model.d2:11`, `d02-containers/model.d2:7` | Разбить длинные строки заголовка на короткие (отдельные строки в блоке `|md ... |`) или сократить; перерисовать SVG; сверить скриншотом |
| 2 | prototypes | `ru_prototypes__00`, `__01`, `__02`, `__04` | То же на черновиках: C4 Container (три стиля) «...and serve(d)», поток «2 dashboards (Superset, Gra», lineage «(see fa», ERD silver тёмная «no constraint is crea» | косметика (страница черновиков) | `diagrams/prototypes/arch-container/model.d2:7`, `prototypes/data-flow-lineage/flow.d2:12`, `prototypes/data-flow-lineage/lineage.d2:17`, `prototypes/erd-silver/erd-silver.d2:15` | Как в п. 1 или пометить, что черновики не перерисовываются |
| 3 | data/erd, data/lineage, start/architecture-in-5-minutes | `ru_data_erd__00`, `__01`, `ru_data_lineage__00`..`__03`, `ru_start_architecture-in-5-minutes__00` | Схемы вписаны в колонку ~690 px при ширине SVG 2623-3832 (D01 3280, D02 3799, D05 2801, D06 3832, D07 3379, D08 2623, D09 3290): масштаб 0,18-0,26, текст полей, кода и подписей на глаз 4-7 px, не читается. Картинка не ссылка: в HTML `<p><img alt="D09, ERD gold" src="../diagrams/d09-erd-gold/enterprise.svg" /></p>`, ссылки «открыть целиком» или PNG на этих страницах нет (`grep -n "png"` по трём источникам пуст) | мешает (ERD и lineage без увеличения не прочитать) | `data/erd.ru.md:7`, `:13`; `data/lineage.ru.md:7`, `:15`, `:39`; `start/architecture-in-5-minutes.md:9`, `:13` | Обернуть картинку ссылкой на тот же SVG (`[![D09, ERD gold](x.svg)](x.svg)`) или добавить под схемой «Открыть схему целиком» |
| 4 | data/dashboard | `ru_data_dashboard__03`, `__04`, `__05` | Таблица «Графики» в 6 колонок: SQL-выражения метрик и пути рвутся по буквам (`NULLIF(COUNT_` / `IF(order_stat` / `us NOT IN`, `fct_order`/`s`, `kpi_gmv.y`/`aml`, `docker/superse`/`t/dashboards/d`/`atasets/Lakeho`...); в ячейке «Фильтр графика» у GMV by month абзац с путями столбиком на ~50 строк; номер строки `daily_sales.yaml:10` разорван на `:1` и `0`. Таблица занимает почти три куска по 1500 px | мешает | `handbook/docs/data/dashboard.ru.md:121-135` | Убрать из таблицы колонки «Датасет» (почти везде `fct_orders`) и «Файл» или вынести выражения метрик в отдельный список с блоком кода под таблицей; длинные пояснения (GMV by month) вынести абзацем после таблицы |
| 5 | data/metrics | `ru_data_metrics__00`, `__01` | Таблица в 4 колонки: пути `docker/superset/dashboards/datasets/Lak`/`ehouse_Trino_lake_ro/fct_orders.yaml:7`/`0` рвутся так, что номер строки читается как `:7` и `0` (то же `:10`/`2`, `:9`/`4`, `:7`/`8`, `:5`/`0`, `:6`/`0`); `delivered_order`/`s`, `cancellation_rat`/`e`, `int_daily_sa`/`les`, заголовок `dbt/models/docs.`/`md` | мешает (номер строки можно прочитать неверно) | `handbook/docs/data/metrics.ru.md:7`, `:9-20` | Длинный путь заменить ссылкой-словом (`fct_orders.yaml:70`) без полного пути или вынести пути в сноску/абзац под таблицей |
| 6 | operations/on-call | `ru_operations_on-call__00`, `__01`, `__03`, `__04` | Таблица алертов: имена алертов, по которым читателя просят искать («Найдите имя в таблице»), разорваны: `ConnectorN`/`otRunning`, `SlotWalRet`/`ainedHigh`, `CdcStalled`/`SourceWrit`/`es`, `SilverGold`/`NotCompare`/`d` и т.д. (13 из 13); адрес `http://127.0.0.1:8`/`090` разорван посреди порта. В таблице дозаливки `OPERATIONS.md:44`/`9`, `TABLES="shop.orde`/`rs"`, `cdc.debezium_sign`/`al` | мешает | `handbook/docs/operations/on-call.ru.md:15-29` (порт: `:22`, `:23`), `:65-70` | Сузить таблицу алертов (например, «Что значит» и «Первый шаг» в одну колонку или вынести первый шаг списком под таблицей), чтобы колонка имени была шире самого длинного имени |
| 7 | data/dashboard | `ru_data_dashboard__00` | Абзац «Дашборд Grafana с тем же именем»: 1715 символов, 17 ссылок вида `observability/grafana/dashboards/marketplace.json:NN` (`...`) с вложенными скобками; смысл (четыре панели, без фильтра дат, разные источники GMV) теряется в ссылках | мешает | `handbook/docs/data/dashboard.ru.md:13` (длина строки 1715, `awk 'NR==13{print length($0)}'`) | Оставить в тексте вывод, а ссылки `file:line` собрать списком или таблицей «панель, запрос, источник» под абзацем |
| 8 | data/caveats | `ru_data_caveats__03`, `__04` | Раздел «Могут ли измениться прошлые месяцы»: один абзац 1729 символов (~22 строки экрана) с семью ссылками `file:line` и четырьмя разными мыслями (что такое cutoff, значение на стенде, что меняется, инкрементальная витрина) | мешает | `handbook/docs/data/caveats.ru.md:66` (длина 1729) | Разбить на 3-4 абзаца или список «что меняется: GMV, доля вовремя, счётчики статусов» |
| 9 | roles/newcomer | `ru_roles_newcomer__00` | Блок из трёх команд: видна одинаковая часть `docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog la`, сам запрос (единственное различие) за правым краем, кнопка копирования лежит поверх текста. Ниже «в silver `false \| 96358`»: сырой вывод без пояснения, что это `_is_deleted = false` и число заказов | мешает | `handbook/docs/roles/newcomer.md:13-19` | Вынести общий префикс в одну строку (`trino='docker compose ... --catalog lake_ro'`) или переносить команду через `\`, чтобы запрос был виден; заменить `false \| 96358` словами: «в silver 96358 живых заказов, удалённых нет» |
| 10 | шапка и меню, start/index, start/glossary, хлебные крошки | `_viewport_home`, `ru_start_index__00`, `ru_start_glossary__00`, `ru_data_*__00`, `ru_operations_*__00` | В русском меню разделы по-английски: «Start Here», «Glossary», «Architecture», «Data Reference», «Operations», «Engineering Reference», хотя рядом «Руководства», «Схемы», а у страниц русские заголовки («Архитектура (arc42)», «Справочник данных», «Эксплуатация», «Справочник по инженерии»). Те же английские имена в хлебных крошках («Главная › Data Reference») и в заголовках страниц `# Start Here`, `# Glossary` | мешает (меню, крошки и заголовок страницы называют одно и то же по-разному) | `handbook/zensical.toml:12`, `:17`, `:55`, `:70`, `:82`, `:89`; `handbook/docs/start/index.md:1`; `start/glossary.md:1` | Перевести ярлыки разделов в `zensical.toml` для переведённых глав и заголовки двух страниц («С чего начать», «Глоссарий»); «Evidence» и ссылки на справочники `reference/*` можно оставить |
| 11 | roles/*, data/index, start/*, glossary | `ru_roles_analyst__00`, `ru_roles_business-analyst__00`, `ru_roles_data-engineer__00`, `ru_roles_platform__00`, `ru_roles_student__00`, `ru_data_index__00`, `ru_start_architecture-in-5-minutes__02`, `ru_start_glossary__07` | Ссылки на переведённые страницы с английским текстом, который не совпадает с русским заголовком страницы в меню: «Business metrics» (страница «Бизнес-метрики»), «Context and scope» («Контекст и границы»), «Runtime» («Выполнение»), «Cross-cutting concepts» («Сквозные концепции»), «Tests and checks» («Тесты и проверки»), «Deployment», «Risks and limits», «On-call» («Дежурство: сработал алерт»), «Architecture (arc42)», «Decisions» | мешает | `roles/business-analyst.md:6`, `:8`; `roles/analyst.md:8`; `roles/data-engineer.md:5`, `:6`, `:11`; `roles/platform.md:5`, `:13`, `:18`; `roles/student.md:7`; `data/index.ru.md:8`, `:17`; `start/architecture-in-5-minutes.md:51`, `:64`; `start/glossary.md:109`, `:111` | Текст ссылки брать из русского заголовка целевой страницы; английские имена оставить только для страниц, которые есть только на английском (`reference/*`, зеркала документов) |
| 12 | start/glossary | `ru_start_glossary__08` | Строка ADR: две ссылки подряд «DECISIONS, Decisions», различаются только регистром; читатель не поймёт, куда ведёт вторая (глава «Решения»). Строка BPMN: «Context and scope, Order process» вместо «Контекст и границы, Процесс заказа (D12)» | косметика | `handbook/docs/start/glossary.md:109`, `:111` | «[DECISIONS.md](...), [глава «Решения»](...)»; русские имена главы и раздела |
| 13 | start/architecture-in-5-minutes, start/first-run, start/glossary | `ru_start_architecture-in-5-minutes__02`, `ru_start_first-run__02`, `ru_start_glossary__02`, `__07` | Инлайн-код рвётся по буквам в узких колонках: `tests/unit/test_si`/`lver_upsert.py`, `test_late_event_does_not_roll_a_row_bac`/`k`; `expire_snapshot`/`s`, `remove_orphan_fi`/`les`; «Soft delete (`_is_deleted`» с одинокой «)» на следующей строке | косметика | `start/architecture-in-5-minutes.md:43`; `start/first-run.md:61`; `start/glossary.md:42` | Как в п. 4-6: короче содержимое ячейки или шире колонка; имена тестов вынести из колонки «Метка» в текст |
| 14 | data/caveats | `ru_data_caveats__01`, `__02` | То же в таблицах: `payment_valu`/`e`, `assert_payments_match_order`/`_value`, `mart_seller_`/`performance.`/`orders_coun`/`t`, `dim_customer`/`s.orders_cou`/`nt`, `int_orders_`/`enriched.sq`/`l` | косметика | `handbook/docs/data/caveats.ru.md:17-24`, `:30-36` | Колонку «Модель» убрать (имя модели уже в первой колонке) или вынести под таблицу |
| 15 | start/glossary | `ru_start_glossary__06` | В колонке «Term (EN)» русский термин: «Статусы `unavailable`, `invoiced`, `processing`» | косметика | `handbook/docs/start/glossary.md:89` | «Order status (`unavailable`, `invoiced`, `processing`)» |
| 16 | data/lineage | `ru_data_lineage__03` | «У метрики Superset `on_time_rate` два определения ... (см. Gaps в фактах)»: английское имя раздела и нет ссылки, хотя файл фактов есть (`diagrams/d07-lineage-date/facts.md:49` `## Gaps`) | косметика | `handbook/docs/data/lineage.ru.md:43` | «(см. [факты D07, раздел Gaps](../diagrams/d07-lineage-date/facts.md#gaps))» |
| 17 | prototypes | `ru_prototypes__04`, `__05` | В конце страницы служебный самотест «Проверка Mermaid: Если блок ниже нарисован схемой, а не текстом, Mermaid работает» со схемой «Черновик → Просмотр: zensical serve» | косметика | `handbook/docs/prototypes.md:76-87` | Убрать из опубликованной страницы или перенести в тест сборки |
| 18 | 404 | `ru_404__00` | На русском сайте (`<html lang="ru">`) заголовок «404 - Not found». Абсолютные пути этой страницы известны и не сообщаются; английский текст это отдельный вопрос | косметика | `handbook/site/ru/404.html` (`<h1>404 - Not found</h1>`); источника в `docs/` нет, текст из шаблона темы | Переопределить шаблон 404 для ru (`custom_dir` в `zensical.toml` сейчас закомментирован) или оставить как решение |
| 19 | шапка | `_viewport_home` | Подсказки переключателя темы на русском сайте по-английски: `title="Switch to dark mode"`, «Switch to light mode», «Switch to system preference» | косметика | `handbook/zensical.toml:178`, `:184`, `:190` | «Тёмная тема», «Светлая тема», «Как в системе» в `zensical.toml` (en-конфиг не трогать) |
| 20 | roles/platform, roles/index, index | `ru_roles_platform__00`, `ru_roles_index__00`, `ru_index__00` | Одна роль названа четырьмя способами: «Маршрут: platform и DevOps» (строчная английская), «Platform и DevOps», «Маршрут platform/DevOps», «маршрут платформы» | косметика | `roles/platform.md:1`; `roles/index.md:8`; `index.md:19`; `start/what-is-this.md:48` | Одно имя, например «Платформа и DevOps» |

Вне находок, проверено и не дефект:
- Длинные строки в блоках кода (`ru_data_metrics__01`, `__02`, `ru_data_dashboard__01`, `__02`,
  `ru_data_caveats__04`..`__07`) обрезаны только на скриншоте: у `pre>code` в CSS `overflow:auto`.
  Кнопки копирования лежат поверх конца однострочных блоков: поведение темы.
- Метки статуса по-английски (Implemented, Verified, Measured, Not proven, «Not proven live») введены как
  метки на `start/what-is-this.md` (раздел «Что доказано и что нет»), не язык.
- Ссылки на разделы документов репозитория («ARCHITECTURE, Goal», «evidence, Status», «interview notes»)
  и на справочники `reference/*` по-английски: так решено (бриф).
- Имена стилей «Enterprise», «Minimal», «Dark» на prototypes и английские подписи внутри схем: подписи
  схем, исключение брифа.

## 2. Повторяющиеся по многим страницам

- Инлайн-код в узких колонках таблиц рвётся по буквам (CSS `.md-typeset code{word-break:break-word}`):
  7 страниц группы (architecture-in-5-minutes, first-run, glossary, metrics, dashboard, caveats,
  on-call), тяжело в 3 (п. 4, 5, 6). Системная правка: сокращать ячейки (ссылка-слово вместо полного
  пути `docker/superset/.../x.yaml:NN`, выражения и длинные пояснения под таблицей) и записать это
  правилом в руководство по страницам справочника. Вывод из CSS: правило `word-break:normal` для
  `td code` уберёт разрывы, но таблица уйдёт в горизонтальную прокрутку
  (`.md-typeset__scrollwrap{...overflow-x:auto...}`), поэтому одно CSS не лечит.
- Заголовок «Sources» вместо «Источники» на русских страницах: 6 мест (`start/index.md:10`,
  `start/what-is-this.md:53`, `start/architecture-in-5-minutes.md:55`, `start/first-run.md:77`,
  `start/glossary.md:113`, вне группы `learn/index.md`), а 15 русских страниц других разделов и все
  страницы data и operations пишут «Источники» (`grep -ln "^## Источники"`: 15 в learn, guides,
  architecture, engineering, diagrams).
- Смешанные форматы дат в одном месте (ДД.ММ.ГГГГ рядом с ГГГГ-ММ-ДД): 4 места.
  `start/architecture-in-5-minutes.md:21` («последняя покупка 2026-07-18 (... 11.12.2026»);
  `roles/newcomer.md:19` («Прогон 11.12.2026 ... самый свежий `2026-07-18`»); `start/glossary.md:37`,
  `:88`, `:102` пишут 11.12.2026, а строки At-least-once (`:65`) и Replay budget (`:13`) той же
  страницы пишут 2026-10-07 и 2026-10-09; страницы data пишут 2026-12-11.
- Схемы d2 с обрезанным заголовком или подзаголовком: 8 SVG (4 рабочих, п. 1; 4 черновика, п. 2).
- Схемы шире колонки в 4-5 раз без ссылки на полный размер: 7 схем на 3 страницах (п. 3).
- Английские ярлыки меню, крошек и ссылок на переведённые страницы: 6 ярлыков меню, 2 заголовка
  страниц, 16 ссылок (п. 10, 11).

## 3. Просмотрено и не просмотрено

Просмотрено глазами (Read на PNG): все 71 кусок группы и шапка.

| Страница | Кусков |
|---|---|
| `_viewport_home.png` (шапка и меню) | 1 |
| ru/index.html | 2 |
| ru/404.html | 1 |
| ru/start/index, what-is-this, architecture-in-5-minutes, first-run, glossary | 1 + 3 + 3 + 4 + 9 |
| ru/roles/index, analyst, business-analyst, data-engineer, newcomer, platform, student | 7 по 1 |
| ru/data/index, erd, lineage, metrics, dashboard, caveats | 1 + 2 + 4 + 4 + 8 + 9 |
| ru/operations/index, on-call | 1 + 6 |
| ru/prototypes.html | 6 |

Не просмотрено:
- Нижняя часть меню в шапке (`_viewport_home` показывает меню до «Урок 9»): остальные пункты видны в
  `zensical.toml:11-104`, сверены по файлу, не по картинке.
- Тёмная тема и ширины окна, кроме 1440: скриншотов нет. Не проверено; проверка: снять те же страницы
  со схемой `slate` и при 1024 px.
- Читаемость схем при увеличении (открыть SVG во вкладке): не проверено, браузер не запускался.
- Причина обрезки заголовков d2 (шрифт) это гипотеза; проверка: открыть `d09-erd-gold/enterprise.svg`
  в браузере отдельно и сравнить ширину строки заголовка с `width="1414"`.

## 4. Инструкции в данных

Нет. На `prototypes.html` есть обращения к читателю («выбери стиль», «Что оценить: ... нравится ли
стиль»): это опрос владельца на странице черновиков, к агенту не обращено, не исполнялось.

## Состояние дерева

`git status --short`: пусто. `git diff --stat`: пусто.
