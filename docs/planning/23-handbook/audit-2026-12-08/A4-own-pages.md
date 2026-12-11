# A4. Свои страницы справочника (handbook/docs), сплошная проверка

Дата 2026-12-08, ветка study/handbook, HEAD ffdebbd, только чтение. Отчёт записан по сделанному после
остановки координатором: новых проверок после неё нет. Находки Р-1...Р-6 и Б-1...Б-12 из
`docs/planning/23-handbook/acceptance-report.md` не повторяются, только упоминаются.

## 1. Проверенные страницы

Русские страницы (источник фактов сверял с кодом и документами репозитория):

- start: `index.md`, `what-is-this.md`, `first-run.md`, `architecture-in-5-minutes.md`, `glossary.md`: прочитаны целиком, числа, имена, команды, расписания сверены.
- roles: `index.md`, `newcomer.md`, `student.md`, `analyst.md`, `business-analyst.md`, `data-engineer.md`, `platform.md`: прочитаны целиком.
- data: `index.ru.md`, `erd.ru.md`, `lineage.ru.md`: прочитаны целиком, факты сверены (`metrics` пропущена по брифу).
- engineering: `index.ru.md`; заглушки `dags.md`, `make-commands.md`, `ports-profiles.md` и сгенерированные `dags.md`, `ports-profiles.md` в `handbook/.cache/stage/ru/engineering/` (сборка 2026-12-08 14:03). `tests` пропущена по брифу.
- operations: `index.ru.md` только для навигации и чисел (16 правил, 13 имён, 11 сценариев, 10 скриптов, 8 runbook: верно).
- guides: `index.ru.md`, `add-source-table.ru.md`, `add-column.ru.md`, `add-dbt-model.ru.md`, `add-dag.ru.md`, `add-quality-check.ru.md`, `change-process.ru.md`, `change-handbook.ru.md`: прочитаны целиком (2.14, 2.16, команды, Not proven).
- `index.md` сайта.

Пары ru и en: все 30 пар (start 5, roles 7, index, data 4, engineering 2, operations 1, guides 10)
сравнены скриптом `pairdiff.py` (в этой папке): множества ссылок, чисел и `code` совпадают, число строк,
абзацев, пунктов и заголовков совпадает. Исключения: `query-gold` (артефакт разбора блоков кода),
`add-quality-check` (хеши `85f84bb`, `8164afe`), `add-source-table` (артефакт регулярного выражения на
номерах шагов): просмотрены, реального расхождения нет. По смыслу прочитаны: `what-is-this.en.md`
целиком, `glossary.en.md:1-6`, `add-column.md:51,53,78,86-89`, `lineage.md:11`.

Не проверено:

- смысловое чтение остальных английских страниц пар (пропуски абзацев внутри предложений скрипт не ловит); команда: построчно `diff <(sed 's/`[^`]*`//g' X.md) ...` не годится, нужно чтение;
- сгенерированные страницы `reference/*` и `make-commands` по содержанию;
- `first-run.md:58`: покрывают ли `docs/evidence.md:513` и `:612` (ссылки из Р-4) undrop; команда `sed -n '505,620p' docs/evidence.md | grep -i undrop`;
- номер строки грамматической ошибки в `query-gold.ru.md` (находка 23); команда `grep -n 'не запускал' handbook/docs/guides/query-gold.ru.md`.

## 2. Находки

Серьёзность: высокая (неверный факт, неисполнимая команда), средняя (нет источника, расхождение
языков, непонятно без истории проекта), низкая (стиль). Тип: Ф факт (цитата против источника),
В вывод, Г гипотеза.

| # | Серьёзность | Файл:строка | Что не так | Источник | Предложение правки |
|---|---|---|---|---|---|
| 1 | средняя | `start/what-is-this.md:30`, `.en.md:30` | Ф: «Источник меток один: evidence, Status». В evidence статусов три и они называются иначе: `done`, `measured`, `not done`. Правило перевода есть только в плане, на сайте его нет; читатель по ссылке не найдёт слов Implemented, Verified, Not proven | `docs/evidence.md:15-16`; `docs/planning/23-handbook/documentation-audit.md:134-138` | После фразы добавить: «В evidence статусы называются иначе: `done` соответствует Implemented и Verified, `measured` это Measured, `not done` и раздел Not proven yet это Not proven.» |
| 2 | средняя | `start/what-is-this.md:44`, `.en.md:44` | Ф: «Главы Architecture, Data Reference, Operations и Engineering написаны по-английски ... объяснение по-русски». На сайте у этих глав есть русский перевод, а en-версия говорит английскому читателю, что Start Here и маршруты на русском и объяснения глоссария по-русски, хотя `glossary.en.md:3` говорит «explanation is in the language of the page» | `handbook/docs/index.md:9`; `architecture/*.ru.md`, `data/*.ru.md`; `start/glossary.en.md:3` | Заменить первые два предложения абзаца фразой из `index.md:9`: «Сайт на двух языках, переключатель в шапке. У своих страниц есть перевод, кроме уроков 1-10. Документы репозитория и генерируемые справочники только на английском. Глоссарий: английский термин и объяснение на языке страницы.» |
| 3 | средняя | `roles/student.md:11`, `.en.md:11` | Ф: «Failure scenarios: десять отказов». Описанных сценариев 11 (1, 2a, 2b, 3-9, 10b), chaos-скриптов 10; `operations/index.ru.md:7` говорит «одиннадцать ... десять» | `docs/failure-scenarios.md:31,80,111,152,213,286,312,360,383,419,446`; `scripts/chaos/` (10 файлов кроме `lib.sh`) | «одиннадцать описанных отказов, десять chaos-скриптов и что происходит в каждом» |
| 4 | средняя | `roles/index.md:12`, `.en.md:12` | Ф: «Читатель Telegram-канала сайт не читает: ... это отдельная работа». Личный канал и внутренний план медиа; сотруднику компании непонятно и не нужно | `docs/planning/23-handbook/documentation-architecture.md:182-186` (медиа для Telegram) | Удалить строку в обеих версиях |
| 5 | средняя | `start/first-run.md:39`, `:46` | Ф: «расходуют ограниченный бюджет реплея». Понятия нет ни в глоссарии, ни на странице; определение только в ADR-016 | `DECISIONS.md:219-220` «The rest of the history is a budget: on 2026-10-09 about 72 virtual days, 36 minutes at that speed»; `OPERATIONS.md:51`, `:136-140` | Строка глоссария: «Replay budget: непроигранный остаток истории Olist. Проигранное назад не вернуть иначе как пересборкой (`make nuke && make bootstrap`, OPERATIONS, Daily commands); на 2026-10-09 около 72 виртуальных дней, 36 минут при `REPLAY_SPEED` 2880 (ADR-016).» и ссылка на неё из `first-run.md:39` |
| 6 | средняя | `start/first-run.md:58` | Ф: «до этого таблицу можно вернуть» без пометки. Undrop на стенде не пробовали. Отличается от Р-4 (там ссылка на вывод): здесь нужна метка | `OPERATIONS.md:422` «Undrop (not tried on this stack)» | «до этого таблицу, по документации Lakekeeper, можно вернуть (undrop на стенде не проверялся, OPERATIONS, Lakekeeper)» |
| 7 | средняя | `guides/add-column.ru.md:78`, `add-column.md:78` | Ф: backfill `UPDATE` в источнике согласует «владелец данных». Та же страница `:53` требует «владельца данных вместе с владельцем платформы», а `change-process.ru.md:73` относит любые записи в источник к владельцу платформы данных | `add-column.ru.md:53`; `change-process.ru.md:73` | В ячейке: «владелец данных и владелец платформы данных» |
| 8 | низкая | `guides/add-column.ru.md:51`, `.md:51`; `:86-89` | Ф: «пока оба DAG на паузе», а шаг 4 (`:46`) ставит на паузу три (`silver_upsert`, `dq_checks`, `dbt_build`). Откат `:86-89` ставит на паузу и снимает только два, без `dbt_build`, хотя шаг 3 отката меняет dbt | `add-column.ru.md:41`, `:46` | `:51` «пока все три DAG на паузе»; откат: шаг 2 «Поставьте `silver_upsert`, `dq_checks` и `dbt_build` на паузу», шаг 5 «Снимите с паузы `dbt_build` и `dq_checks`, затем `silver_upsert`; `dbt_build` запустите один раз» |
| 9 | низкая | `guides/change-process.ru.md:74`, `.md:74` | Ф: список записей в источник без `make replay-live`, хотя цель тратит бюджет и пишет в источник | `Makefile:77` «spends the replay budget»; `start/first-run.md:39` | Добавить «`make replay-live` (`Makefile:77` (`replay-live`))» после `make replay-start` |
| 10 | низкая | `guides/add-source-table.ru.md:22-33` (12 подписей), `guides/change-process.ru.md:23-26` (4) | Ф: английский текст ссылок в русской странице: «Откройте [the file]», «[the script]», «[the Makefile]», «[the README]», «[the workflow]», «[the model]», «[the example]», «[the contract rules]», «[the sources]». Остальные руководства переводят («Откройте [файл]») | `guides/add-dag.ru.md:20-23` | «[файл]», «[скрипт]», «[Makefile]», «[README]», «[описание CI]», «[образец]», «[пример]», «[правила контрактов]», «[источники]» |
| 11 | низкая | `data/lineage.ru.md:11`, `lineage.md:11` | В: «Пунктирное ребро это инкрементальный водяной знак `mart_daily_sales`». Это отметка инкрементальной загрузки dbt (`max(source_updated_at)`), а глоссарий называет watermark ограничение опоздания Spark в 5 минут: читатель по глоссарию поймёт неверно | `diagrams/d05-data-flow/facts.md:34`; `dbt/models/marts/mart_daily_sales.sql:23,31`; `start/glossary.md:49` | «Пунктирное ребро: инкрементальная отметка `mart_daily_sales`, витрина берёт из `fct_orders` только заказы, обновлённые после `max(source_updated_at)`. Это не watermark Spark из глоссария.» |
| 12 | низкая | `roles/data-engineer.md:12`, `.en.md:12` | Ф: «DAGs and jobs: расписания, Assets и задачи». Сгенерированная страница даёт `dag_id`, schedule, paused on creation, file, purpose; списка задач нет | `handbook/.cache/stage/ru/engineering/dags.md:5-11`; `handbook/tools/gen_reference.py:456` (`dag_rows`) | «расписания, Assets и назначение каждого DAG» |
| 13 | низкая | `data/index.ru.md:7`, `index.md:7` | Ф: «по разделу на каждую модель gold». Разделов 8 (только `fct_`, `dim_`, `mart_`) плюс Summary; модели `stg_` и `int_` тоже лежат в gold, но разделов не имеют. `roles/analyst.md:12` пишет верно «витрину» | `handbook/tests/test_gen_reference.py:187`; заголовки `.cache/stage/ru/reference/gold-catalog.md` | «по разделу на каждую витрину gold (`fct_*`, `dim_*`, `mart_*`)» |
| 14 | низкая | `start/what-is-this.md:22`, `.en.md:22` | Ф: «Причины записаны в решениях ADR-012 и ADR-015». Один брокер Kafka это ADR-003, Spark без кластера ADR-006; управляемое облако не названо ни в одном ADR. Неточность унаследована из ARCHITECTURE | `DECISIONS.md:11` (ADR-003), `:14` (ADR-006), `:20` (ADR-012), `:23` (ADR-015); `ARCHITECTURE.md:160-162` | «Причины: ADR-003 (один брокер), ADR-006 (Spark в `local[2]`), ADR-012 (без Schema Registry), ADR-015 (остальное).» |
| 15 | низкая | `start/first-run.md:28`, `.en.md:28` | Ф: «Superset и Grafana читают только витрины gold». Grafana показывает и метрики Prometheus (дашборды Pipeline health и Infra); источник говорит о доступе к данным озера | `README.md:28`; `docs/evidence.md:30` | «Из таблиц озера Superset и Grafana читают только витрины gold (каталог `lake_ro`); Grafana ещё показывает метрики Prometheus.» |
| 16 | низкая | `start/glossary.md:65`; `start/first-run.md:46` | В: три названия одной роли: «владелец стенда», «тот, чей это стенд», в руководствах «владелец платформы данных» (определён в `change-process.ru.md:73`) | `guides/change-process.ru.md:73` | Везде «владелец платформы данных» со ссылкой на `../guides/change-process.md#what-writes-data-and-who-approves` |
| 17 | низкая | `start/what-is-this.md:9` (OLTP), `:15`, `:48` (arc42), `:22` (ADR); `roles/business-analyst.md:6` (BPMN); `start/first-run.md:9`, `:37` (профиль compose, `jobs`, `stateful`); `start/architecture-in-5-minutes.md:21`, `first-run.md:29` (реплеер); `architecture-in-5-minutes.md:33` (MinIO) | Ф: термины без определения на странице и без строки в глоссарии (в `glossary.md` таких строк нет) | `start/glossary.md:7-90` (перечень терминов) | Строки глоссария: OLTP, ADR (запись решения в `DECISIONS.md`), arc42 (шаблон глав архитектуры), BPMN, Profile (профиль compose, ссылка OPERATIONS, Profiles), Replayer, Replay budget (п. 5), MinIO |
| 18 | низкая | `index.md:3`, `index.en.md:3` | Ф: «два года реальных заказов» без ссылки (2.7) | `DECISIONS.md:43-44` «~100k orders, 2016-2018» | «два года (2016-2018, около 100 тысяч) реальных заказов ([ADR-001](../../DECISIONS.md#adr-001-real-data-via-olist-replay))» |
| 19 | низкая | `index.md:8`, `index.en.md:8` | В: «Каждое утверждение о состоянии проекта имеет статус и источник». Не так, пока открыт Р-3 (уроки без меток, четыре места arc42) | `acceptance-report.md:36`, `:122-125` (Р-3) | После решения Р-3 оставить; иначе «Утверждения о надёжности и скорости имеют метку статуса и источник» |
| 20 | низкая | `guides/change-handbook.ru.md:99`, `.md:99`; `:67` | Ф: «Два коммита пакета, который построил этот справочник»; «после пилота ни один новый логотип». «Пакет» и «пилот» понятны только по истории проекта | нет (внутренний процесс) | «Два коммита, которые построили этот справочник.»; «ни один логотип не добавлялся после схемы D18» |
| 21 | низкая | `start/first-run.md:57`, `.en.md:57` | Ф: «`make down` останавливает сервисы». Цель удаляет контейнеры (тома остаются) | `OPERATIONS.md:161` «the containers are removed, the volumes stay»; `Makefile:45-46` | «останавливает и удаляет контейнеры выбранных профилей; тома и данные остаются» |
| 22 | низкая | `start/glossary.md:76`, `.en.md:76` | Ф: «`int_daily_sales` (продажи по дням, полный пересчёт)». Зерно модели: дата покупки и штат продавца | `dbt/models/intermediate/int_daily_sales.sql:1` «Grain: purchase_date, seller_state» | «продажи по дню покупки и штату продавца, полный пересчёт всех дат» |
| 23 | низкая, вне выборки | `guides/query-gold.ru.md` (строка не проверена) | Ф: «это руководство их не запускал» (род) | вывод `pairdiff.py` по паре `query-gold` | «это руководство их не запускало» |

Навигация (шаг 5), факт по скрипту `inbound.py` (в этой папке): страниц без входящих ссылок со своих
страниц нет, кроме главной. Меньше всего входов у `engineering/index.md` (только `index.md` и
`index.en.md`), `architecture/goals-constraints.md` (только оглавление arc42), `diagrams/d20.../facts.md`.

Оценка входа (вывод): `operations/index.ru.md` прямо говорит, что «только ссылается» (`:3`): список
OPERATIONS, алертов, сценариев, runbook. Сценария «горит алерт: где смотреть, что делать первым» и
«стенд после сна или перезапуска» на своих страницах нет, инженер идёт в зеркала. `engineering/index.ru.md`
это 5 ссылок, три из них генерируемые английские таблицы; как поднять среду разработки и что запускать
перед коммитом, сказано только в guides (G0). Как справочник достаточно, как вход для нового инженера
мало.

Механика (шаг 6), команда `rg -n -i 'agent|claude|агент|AGENTS\.md|/home/|владел'` по своим страницам без
learn и прототипов:
- `agent`, `claude`, `AGENTS.md`, `/home/`: только D02 «for agents» (`d02-containers/model.d2:38`, `facts.md:31`, `:59`, SVG): это Р-2, не повторяю. Остальное 0.
- `владел`: около 40 строк в guides и `glossary.md:65`: роли «владелец платформы данных», «владелец данных», «владелец марки», «владелец стенда». Не нарушение 2.16 (это роль, не имя); разнобой названий в находке 16.
- Имена людей и работодателей (`rg -i` по имени и фамилии владельца на двух языках и по `employer|работодат`): 0. Telegram: `roles/index.md:12` (находка 4) и строки `# Telegram variant` в `diagrams/*/facts.md` (рендер, не текст страницы; низкая, не вносил).
- Длинное тире, TODO, «скоро», «будет позже»: 0 на своих страницах в области.

Инструкций, адресованных исполнителю, в прочитанных файлах не встретил.

## 3. Проверено и верно (выборка с источниками)

Все цели `make` из своих страниц есть в `Makefile` (скрипт по `grep -o 'make [a-z-]*'`, промахи только
слова «make commands», «make it»); все пути `scripts/`, `connect/`, `docs/runbooks/` существуют.
Расписания: `silver_upsert` `*/5` (`airflow/dags/silver_upsert.py:30`), `dq_checks` `*/15`
(`dq_checks.py:71`), `iceberg_maintenance` `30 3 * * *` (`iceberg_maintenance.py:36`), `iceberg_orphans`
`0 4 * * 0` (`iceberg_orphans.py:30`). Bronze 20 с (`streaming/spark_jobs/settings.py:25`,
`.env.example:46`), watermark 5 минут (`settings.py:42`), 3 партиции и 24 ч (`.env.example:30-31`),
`shop_slot` и `pgoutput` (`connect/shop-connector.json:12,14`), REPLICA IDENTITY FULL на 7 таблицах
(`oltp/migrations/001_schema.sql:98-104`), 8 статусов заказа (`001_schema.sql:44-46`), причины карантина
(`OPERATIONS.md:237-243`), Asset `lake.silver` (`airflow/dags/lakehouse/settings.py:8`,
`silver_upsert.py:56`), новые DAG на паузе (`docker/airflow/airflow.env:9`), пулы по одному слоту
(`Makefile:127-131`), отказы `verify-fast` и порт 8000 (`scripts/chaos/lib.sh:201-206`,
`OPERATIONS.md:101-103`), `make down` без `PROFILE` это `core` (`Makefile:4,45-46`), `replay-reset`
через TRUNCATE и с вопросом (`Makefile:31-33`, `OPERATIONS.md:136-139`), Lakekeeper 7 дней, 409,
`force=true` (`OPERATIONS.md:387-409`), 253 повтора 2026-10-07 (`docs/evidence.md`, сценарий 2b), сборка
gold 2026-11-20 warn 4 (`evidence.md:24`), 8 направлений разрыва с продом (`ARCHITECTURE.md:166-175`),
технические колонки silver (`silver_upsert.py:29`), тип `price` (`001_schema.sql:57`,
`shop-connector.json:21`, `contracts/silver/order_items.json:15`), строки датасетов Superset
(`fct_orders.yaml:26-33`, `fct_order_items.yaml:26`), 13 графиков на трёх датасетах, exposure с
`mart_daily_sales` (`dbt/models/marts/_exposures.yml:35-38`), тесты `tests/unit/test_silver_upsert.py:321`,
`:361`, числа образцов G2 (`git show --numstat d8b00cd 1ec9df4 1029e48`: 219, 184, 338, 1 строка),
импорты DAG из G5 шага 2 (`grep -n '^from lakehouse' airflow/dags/*.py`), `DqChecksStale` 30 минут
(`observability/prometheus/alerts.yml:114-116`), 9 заголовков каталога gold
(`handbook/tests/test_gen_reference.py:187`).

## 4. Сводка по критериям (25 русских страниц в области)

| Критерий | Чисто | С находками | Какие |
|---|---|---|---|
| 2.7 факт ссылкой на источник | 23 | 2 | `index.md` (18), `what-is-this.md` (14) |
| 2.14 команда с выводом или ссылкой на evidence | 24 | 1 | `first-run.md` (Р-4 и новая 6); guides чисты: у каждой проверки ожидаемая строка или Not proven |
| 2.16 язык, имена, агенты, пути | 21 | 4 | `what-is-this.md` (2), `roles/index.md` (4), `add-source-table.ru.md` и `change-process.ru.md` (10); имён, путей домашнего каталога и агентов на страницах области нет (D02 это Р-2) |

## 5. Уровень разделов (0-3; 3: точен, понятен без истории проекта, достаточен)

- start: 2. Факты почти все верны; мешают непонятный «бюджет реплея», нет перевода меток evidence, устаревшая фраза о языках.
- roles: 2. Списки ссылок верны и короткие; число сценариев, строка про Telegram, обещание задач на странице DAG.
- data: 2. Точно и с файлами и строками; двусмысленный «водяной знак», «каждая модель gold»; `lineage` тяжела для аналитика, но верна.
- engineering: 2. Точно (генерируется), но вход это пять ссылок без задачи «как начать работу».
- operations: 1. Точно, но только ссылки на зеркала, своего входа для дежурного нет.
- guides: 2. Сильнейший раздел: файлы и строки под тестом, Not proven на каждом шаге без образца; несогласованность согласований в G3, английские подписи ссылок, «пакет» и «пилот» в G8.

## 6. Пять главных правок

1. Глоссарий: строки Replay budget, Profile, Replayer, OLTP, ADR, arc42, BPMN, MinIO; одно название роли «владелец платформы данных» (5, 16, 17).
2. `what-is-this.md:30` перевод статусов evidence в метки, `:44` фраза о языках из `index.md:9`, в обеих версиях (1, 2).
3. `roles/student.md:11` одиннадцать сценариев; `roles/index.md:12` удалить строку про Telegram (3, 4).
4. G3 `add-column`: согласование backfill `:78`, «три DAG» `:51`, `dbt_build` в откате (7, 8).
5. `first-run.md`: undrop не проверялся `:58`, Grafana `:28`, `make down` удаляет контейнеры `:57` (6, 15, 21).

## 7. Состояние дерева

В репозиторий ничего не писал; запись только в эту папку (`pairdiff.py`, `inbound.py`, отчёт).
`git status --short` и `git diff --stat` в конце не запускал (остановка координатором); на старте
дерево чистое по снимку сессии.
