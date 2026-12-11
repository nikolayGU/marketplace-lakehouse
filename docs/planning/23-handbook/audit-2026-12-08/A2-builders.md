# A2. Справочник для тех, кто меняет и эксплуатирует платформу

Аудит 08.12.2026, только чтение. Репо `marketplace-lakehouse`, ветка `study/handbook`, HEAD `ffdebbd`, `git status --short` на старте пуст. Сайт читался по `handbook/.cache/stage/en` (сборка 08.12 14:03), исходники `handbook/docs/guides`. Отчёт записан по сделанному после сигнала оркестратора о лимите ходов: часть проверок не выполнена, они в разделе «Не проверено». Находки приёмки 04.12 (Р-1...Р-6, Б-1...Б-12) не повторяются; Б-12 (`add-dag.md:92`) на дереве не исправлен, только ссылка.

Инструкций, адресованных агенту, в прочитанных файлах и выводе не встретилось.

## Оценки

| Что | Оценка | Одна строка |
|---|---|---|
| G2 add-source-table | 2 из 3 | все 60+ якорей верны, порядок и согласования есть; встанет на типах колонок и на источнике строк для новой таблицы (smoke CI) |
| G3 add-column | 1 из 3 | путь `evolution/` в руководстве работает только для образца `sales_channel`; движок и тип `ALTER` оставлены открытыми |
| G4-G7 связность и якоря | без замечаний по якорям | 120+ проверенных `file:line` стоят на месте; две мелкие неточности текста (A2-10, A2-19) |
| Вопросы data engineer | 3, 1, 3, 2, 2, 1 | изменения и откат по руководствам да; backfill и проверка модели без записи в gold нет |
| Вопросы platform | 3, 3, 3, 2, 1, 1 | стенд, алерт, стрим да; обновление версий и смена секретов без процедуры |

## 1. Проба G2: добавить `shop.coupons` до silver

Задание (придумано до чтения кода): справочная таблица `shop.coupons (coupon_id varchar(32) primary key, code varchar(32) not null, discount_type varchar(8) not null check (discount_type in ('percent','fixed')), discount_value numeric(10,2) not null, valid_from timestamp not null, valid_to timestamp, is_active boolean not null)`, без связи с заказами.

Что назвало руководство (`handbook/docs/guides/add-source-table.md`):
- файлы по порядку `:22-33`: миграция `oltp/migrations/00N_<name>.sql` с `replica identity full`; публикация не меняется; `connect/shop-connector.json:16`; контракт `contracts/silver/<table>.json`; `PARTITIONS`/`PROPERTIES` по нужде; `SILVER_KEYS` (`settings.py:30`); `TABLES` (`reconcile.py:52`); литерал `scripts/verify.sh:70-74`; dbt `_sources.yml` по нужде; `make cdc-snapshot`; писатель в реплеере (`load.py`, `state.py`, `replay.py`, `__main__.py`); `protect.sh`;
- тесты с числом семь `:37-44` (test_contracts, test_reconcile, test_dags, test_reconcile_sql, test_verify_script с фейком `echo 7`, test_chaos_silver_kill, test_reconcile_postgres);
- 16 шагов `:52-67` с порядком (образ до регистрации коннектора, пауза `dq_checks`, verify последним), проверки `:73-78`, таблица согласований `:86-97`, откат `:103-107`.

Сверка с кодом (факты):
- Все якоря G2 верны: проверено построчно `sed -n <line>p` по 40 ссылкам (например `test_verify_script.py:61` `echo 7; exit 0 ;;`, `streaming/Dockerfile:36` `COPY --from=contracts silver/ ...`, `docker/trino/etc/rules.json:12`, `alerts.yml:114` `DqChecksStale`).
- Автоматически подхватывается, руководство верно не требует правок: публикация по схеме (`oltp/init/01-debezium.sh:21` `create publication shop_publication for tables in schema shop`); топики создаёт `connect/register.sh:16-22,35-41` из `table.include.list`; bronze по шаблону (`streaming/spark_jobs/settings.py:24` `oltp\.shop\..*`); `protect.sh` обходит все таблицы (`scripts/lakekeeper/protect.sh:2,6`); `scripts/reconcile_sql.py:1,96-116` строит запросы из контрактов и `TABLES`; метрики свежести и обслуживание берут `SILVER_KEYS`/`SOURCE_TABLES` (`dq_checks.py:84,145,442-447`, `iceberg_maintenance.py:88`); `SILVER_DATA_CHANGED` строится по `TABLES` (`reconcile.py:188-194`); `make migrate` читает только верхний уровень (`oltp/replayer/migrations.py:37`), а миграции идут от `OLTP_USER`, он же `POSTGRES_USER` (`docker/compose.yaml:66`), поэтому default privileges для Debezium из `01-debezium.sh` сработают.
- Образцы: `d8b00cd` (27 файлов, в том числе envelope-фикстуры на каждую таблицу и `tests/unit/test_envelope.py`), `1ec9df4` (10 файлов), `1029e48` (12 файлов); `git show --stat` совпал с таблицей `:113-117`.

Чего руководство не назвало (новичок встанет):
1. Поддерживаемые типы. Провод только `string|integer|number`, silver только `string|int|bigint|timestamp_ntz|decimal(p,s)` (`streaming/spark_jobs/contracts.py:19-24`); иное падает в `parse_contract` с `unsupported wire type` (`contracts.py:80-83`). `is_active boolean` из задания не выразить; reconcile знает особо только `timestamp_ntz` и `decimal` (`airflow/dags/lakehouse/reconcile.py:214-235`). Таблица в `contracts/README.md:25-30` называет 4 пары «in use», но не говорит, что других нет (A2-03).
2. Откуда строки. Реплеер грузит только CSV Olist (`oltp/replayer/load.py:20-30`), список файлов Kaggle фиксирован (`scripts/fetch_data.py:14-24`); для таблицы вне Olist данных нет. Smoke CI идёт на закоммиченной выборке (`.github/workflows/smoke.yml:43-57`: `REPLAY_DATA=sample`, `make bootstrap`, `make replay-burst`, `make verify`), а verify требует события всех таблиц в bronze (`scripts/verify.sh:70-74`). Без строк новой таблицы в `data/sample` smoke краснеет. Не названы `scripts/make_sample.py:18-29`, `data/sample/`, `SHIFTED_COLUMNS` (`load.py:31-41`) для истории с датами, `smoke.yml` (A2-04).
3. CHECK в новой миграции. `test_every_source_check_is_parsed_into_a_domain` считает `check (` во всех файлах верхнего уровня (`tests/unit/test_contracts.py:129-136`), а разбирает только `001` (`:109`); домен контракта обязан совпасть (`:139-141`, `contracts/README.md:41-44`). Руководство называет только пределы `source_tables`/`COLUMN` (`add-source-table.md:53`) (A2-06).
4. Документы с «seven tables»: `scripts/verify.sh:6`, `OPERATIONS.md:107-108`, `observability/README.md:31`, страницы сайта (ERD, D02, инвариант `change-process.md:49`). G2 их не перечисляет, команды поиска, как в G5 и G6, нет (A2-05).
5. Неявное: на тихом стенде шаг 8 (`:59`) не наступит, пока нет нового снимка bronze, а heartbeat-топик `__debezium-heartbeat.oltp` (`connect/register.sh:33`) под шаблон bronze не попадает; `make silver` вызывает `ensure_table` для всех контрактов без условий (`streaming/spark_jobs/silver_upsert.py:314-315`), но руководство не называет его способом создать таблицу (A2-18, вывод по коду).
6. Мелочь: `d8b00cd` добавил реальную envelope-фикстуру на каждую таблицу, шаги G2 этого не предлагают; тесты не требуют (`test_envelope.py:18` берёт что есть).

Оценка G2: 2. Порядок, согласования и места с числом семь даны лучше, чем обычно бывает в компаниях; без коллеги не решить вопрос типов и данных для smoke.

## 2. Проба G3: добавить `shop.products.product_brand varchar(64)` до gold

Задание: nullable колонка без default, должна дойти до `dim_products` (пара silver-gold строится из `TABLES`, `reconcile.py:150-156`).

Что назвало руководство (`handbook/docs/guides/add-column.md`): миграция (новый файл или `evolution/003...`) `:22`; реплеер `:23`; контракт `:24`; `TABLES` и gold-модель в той же правке `:25`; `ALTER TABLE` руками с согласованием `:26`; dbt `:27`; тесты `:31-35`; пределы теста контрактов `:37`; шаги `:43-54` (пауза трёх DAG `:46`, пересборка образа `:49`, `ALTER` `:50`, снятие паузы и ручной trigger `dbt_build` `:52`, старые строки и backfill через `UPDATE` `:53`); откат `:85-91`. Все якоря верны (`sed`: `test_contracts.py:153`, `test_replay_evolution.py:48,116`, `test_reconcile.py:27,41`, `test_reconcile_postgres.py:169,172`, `silver_upsert.py:206,208,211,212`, `003_orders_sales_channel.sql:6`, `OPERATIONS.md:572`).

Образец `db3e27f`: 9 файлов (`003_orders_sales_channel.sql`, `replay.py` +41, `settings.py`, `test_contracts.py`, `test_replay_evolution.py`, `test_settings.py`, `oltp/README.md`, `.env.example`, план), только сторона источника; руководство честно это пишет (`:106-110`).

Разница с кодом:
1. Путь `evolution/` зашит на один файл и одну колонку: `EVOLUTION = migrations.migrations_dir() / "evolution" / "003_orders_sales_channel.sql"` (`oltp/replayer/replay.py:23`), признак применения `has_column(conn, "orders", "sales_channel")` (`:138`), применение `migrations.apply(self.conn, EVOLUTION)` (`:188-189`). Читатель, который по шагам 2-3 (`add-column.md:44-45`) положит свою миграцию в `evolution/` и выставит `REPLAY_SCHEMA_EVOLUTION_AT`, применит к источнику чужую `sales_channel`, а свою не применит ничем: `make migrate` эту папку не видит (A2-01, высокая).
2. Неверное утверждение о доменах: `:37` говорит, что домен контракта для колонки с CHECK вне `001` «не охраняется тестом». На деле `assert contract_domains() == source_domains()` (`test_contracts.py:141`), а `source_domains` читает только `001` (`:109`): добавленный по правилу `contracts/README.md:41` `enum` сделает тест красным (A2-07; вывод по коду, тест не запускался).
3. `ALTER` оставлен открытым: «The engine and the type name are open» (`:50`). Соответствие известно: Trino Iceberg `VARCHAR`↔`STRING`, `INTEGER`↔`INT`, `DECIMAL(p,s)`↔`DECIMAL(p,s)`, `TIMESTAMP(6)`↔`TIMESTAMP` (context7, trino.io current, Iceberg type mapping), а `ensure_table` сравнивает Spark `simpleString` (`silver_upsert.py:206-207`). На проверку на копии нужен стенд (A2-08).
4. Цепочка dbt. `:25,48` называют только `fct_orders.sql:3`; для `products` колонку надо добавить в `stg_products.sql` (явный список, `dbt/models/staging/stg_products.sql:2-14`) и в `dim_products.sql`; для `orders` ещё `int_orders_enriched` (A2-09).
5. Учтено верно: сид CI `ROWS` надо дополнить, вставка идёт по колонкам `TABLES` (`test_reconcile_postgres.py:171-178`); `COPY` реплеера по заголовку CSV (`load.py:149-156`), так что nullable колонка `replay-load` не ломает (руководство этого не говорит, но и не нужно).

Оценка G3: 1. Без вопроса коллеге не решить, как применить миграцию и каким `ALTER` добавить колонку в silver.

## 3. G4-G7: связность и проверенные ссылки

Все проверенные ссылки стоят на названной строке (`sed -n <line>p`, вывод в сессии). Выборка:

| Руководство | Ссылка | В строке | Итог |
|---|---|---|---|
| G4 | `tests/unit/test_superset_bundle.py:151` (`EXPECTED_METRICS`) | `EXPECTED_METRICS = {` | верно |
| G4 | `handbook/tests/test_gen_reference.py:187` (`headings`) | `assert len(headings) == 9 and headings[0] == "## Summary"` | верно |
| G4 | `dbt/models/marts/mart_daily_sales.sql:8` (`on_schema_change`) | `on_schema_change='fail'` | верно |
| G4 | `handbook/tools/gen_reference.py:859`, `:810`; `OPERATIONS.md:467`; `scripts/chaos/silver-kill.sh:45,49,78` | текст ошибки ref, `no model ... in the yml`, `--force-recreate ... superset-init`, unpause, trigger, pause | верно |
| G5 | `tests/unit/test_dags.py:1133` (`DAG_FILES`) | `DAG_FILES = sorted(... glob("*.py"))` | верно |
| G5 | `docker/airflow/airflow.env:9` | `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True` | верно |
| G5 | `Makefile:197` (`dags import`) | `print(len(b.dags), 'dags import, ...'` | верно |
| G5 | связность: «all five import lakehouse.settings, three import spark_task» | `grep '^from lakehouse' airflow/dags/*.py`: 5 и 3 (`iceberg_orphans.py:24`, `iceberg_maintenance.py:30`, `silver_upsert.py:24`) | верно |
| G6 | `tests/unit/test_alerts.py:53` | `def test_sixteen_rules()` | верно |
| G6 | `OPERATIONS.md:661` | `13 alerts in 16 rules ...` | верно |
| G6 | `handbook/tests/test_gen_reference.py:182` | `assert g.count_alert_rules(REAL) == 16` | верно |
| G6 | связность «5 of the 16 rules carry page» | `grep severity alerts.yml`: 5 page, 11 warn | верно |
| G6 | шаг 8, шаблон поиска | английский; русские `quality.ru.md:41`, `tests.ru.md:19`, `operations/index.ru.md:6` им не находятся | неполно (A2-10) |
| G7 | `airflow/dags/dq_checks.py:478` | `silver_keys_unique(),` | верно |
| G7 | `scripts/chaos/lib.sh:264` | `reconcile() {` | верно |
| G7 | `tests/unit/test_reconcile.py:293` | `def test_gold_is_stale_only_when_silver_changed_after_the_last_rebuild()` | верно |
| G7 | «Kind C is also the first step of a new silver table» (`add-quality-check.md:58` по подсчёту вывода `sed`, отдельно не сверено) | в G2 `TABLES` это шаг 10, первый шаг это тест | неточность (A2-19) |

Всего сверено: G4 22, G5 52, G6 39, G7 33 ссылки; несовпадений строки нет.

## 4. Рабочие вопросы ролей

Пути: кратчайшие по ссылкам `handbook/.cache/stage/en`, скрипт BFS `scratchpad/a2_bfs.py`.

| Роль | Вопрос | Путь по сайту | Оценка | Сверка | Замечание |
|---|---|---|---|---|---|
| Platform | Стенд с нуля на новой машине: что поставить, какие команды, сколько диска | `index` → `repo/README.md` Quick start (1) или → `repo/OPERATIONS.md` Daily commands (1) | 3 | `README.md:73-74` (инструменты, WSL2 12 GB, 20 GB диска), `OPERATIONS.md:87-99`; `.env.example:9` `REPLAY_DATA=raw`, README меняет на sample | минимальная версия Docker Compose не названа, а `compose.yaml:359,362` использует `required: false` (гипотеза: нужен Compose 2.20+, не проверено) |
| Platform | Горит `SlotWalRetainedHigh`: что делать и чего не делать | `index` → `operations/index` → `slot-wal-growth.md` (2) | 3 | пороги runbook (`slot-wal-growth.md:11-15`) равны правилу (`alerts.yml:21-31`); `max_slot_wal_keep_size` не задан (`compose.yaml:62`); `make chaos-connect-pause` есть (`Makefile:134-135`) | метрика идёт от postgres-exporter, он стоит (Б-11, известно) |
| Platform | Упал `spark-bronze`: как поднять без потери данных | `index` → `OPERATIONS.md` Bronze ingest (1) | 3 | `OPERATIONS.md:194-206`; `restart: unless-stopped` (`compose.yaml:19`) у `spark-bronze` через `<<: *common` (`:302-303`) | |
| Platform | Где логи: контейнер, задача Airflow, Connect | `index` → `start/...` → `first-run.md` уровень 1 (2); `OPERATIONS.md:144`, `:533` | 2 | `make logs S=` (`OPERATIONS.md:144`), логи задач требуют `AIRFLOW_API_SECRET_KEY` (`:533`), ротация `json-file` только в `disk-full.md:23` | раздела «Логи» нет (A2-15) |
| Platform | Обновить версию компонента (Trino, Kafka): как и что проверить | `index` → `README` → `docs/supply-chain.md` (2); `OPERATIONS.md:844-848` | 1 | механика tag и digest верна, `test_pinning.py` ловит тег без digest | нет процедуры: какие проверки, пересоздание, связка Spark, Iceberg jar, kafka-clients, откат (A2-12) |
| Platform | Где секреты и как сменить пароль (например ключи MinIO) | `index` → `README` Security model (1); `OPERATIONS.md:905-907` | 1 | `README.md:143-158`, `.env` и копия вне репо (`OPERATIONS.md:905-907`); `evidence.md:520-528`: ключ шифрования Lakekeeper не меняется | смены секрета нет нигде; ключи S3 хранит warehouse Lakekeeper в зашифрованном виде, смена в `.env` без правки каталога не описана (A2-11) |
| Data engineer | Откатить неудачный деплой DAG или модели dbt | `index` → `roles/data-engineer` → `add-dag.md#rollback`, `add-dbt-model.md#rollback` (2) | 3 | пауза, `git revert`, монтирование подхватывает (`compose.yaml:571,597`), `dbt-build`, trigger после unpause (`OPERATIONS.md:579`) | помечено Not proven, это честно |
| Data engineer | Backfill: дозалить таблицу или период в silver или gold | нет страницы; «backfill» на сайте только в `guides/add-column.md` и `repo/DECISIONS.md` (`grep -rli backfill stage/en`) | 1 | ответ разбросан: `OPERATIONS.md:204-206` (`cdc-snapshot`), `:244-247` (карантин не повторяется, снимок не бьёт потоковый LSN), G4 шаг 9 (full refresh) | A2-14 |
| Data engineer | Что запускать перед коммитом и как устроен CI | `index` → `roles/data-engineer` → `change-process.md` шаг 5 или `engineering/tests.md` (2) | 3 | `Makefile:138-145` (lint), `.github/workflows/ci.yml:74` (gitleaks), `OPERATIONS.md:809-842` | `make hooks` назван в `engineering/tests.md:21`, но не в G0 (A2-20) |
| Data engineer | Прогнать один тест, в том числе Spark | `engineering/tests.md` (2) → `repo/tests/README.md` (3) | 2 | `tests/README.md:8-40`, `Makefile:160-172` | `make test-spark SPARK_TESTS=<файл>` есть только в таблицах G2 и G3 (`add-source-table.md:76`); синтаксис `pytest file::test` не дан |
| Data engineer | `dq_checks` красный (`silver_matches_postgres`): что делать на дежурстве | `index` → `operations/index` → `dq-checks.md` (2) | 2 | `dq-checks.md:118-140` разбирает каждую задачу | пункт 2 (`:122-125`) советует `make verify` «with the scheduler stopped» без слова о согласовании; у пункта 3 нет действия (A2-16) |
| Data engineer | Проверить новую модель, не задев gold, который читает Superset | G4 (2) | 1 | `dbt/profiles.yml:5-12` и `:15-22`: обе цели `database: lake`, `schema: gold`; G4 шаг 8 пишет в `lake.gold` | песочницы нет, «on a copy» не определено (A2-13, A2-02) |

## 5. Чек-лист базы знаний департамента

| Пункт | Статус | Где | Что дописать |
|---|---|---|---|
| Карта репозитория | частично | `README.md` раздел Documentation (`:161`), блок «Repository:» из трёх строк | таблица «папка: что внутри, README папки» на странице Start Here или Engineering; страницы сайта целиком не проверены |
| Локальный запуск и требования | есть | `README.md:71-90`, `OPERATIONS.md:21-37`, `:87-99`, `start/first-run.md` | версия Docker и Compose (A2-17) |
| Команды make | есть | `engineering/make-commands.md` (генерируется), `OPERATIONS.md:85-185` | |
| Тесты, точечный запуск | частично | `engineering/tests.md`, `tests/README.md:8-40` | строка с `pytest file::test` и `make test-spark SPARK_TESTS=<файл>` |
| CI | есть | `OPERATIONS.md:809-842`, `engineering/tests.md` | |
| Соглашения кода и ревью | частично | G0 `change-process.md` (порядок, тесты, ADR, документы) | стиль кода и кто ревьюит не описаны; «Who merges it is not recorded» (`change-process.md:77`) |
| Порядок изменения и кто согласует | есть | `change-process.md:70-77` (две роли согласования) | |
| Runbook на каждый алерт | есть | 13 имён в `alerts.yml`, у каждого `runbook_url` на существующий файл, имя алерта в тексте (скрипт по `alerts.yml`: 13 из 13 `True True`); таблица `OPERATIONS.md:876-886`; `disk-full.md` без алерта | `runbook_url` относительный путь, в UI не кликается (вывод, не проверено в UI) |
| Troubleshooting частых отказов | есть | 8 runbooks, `failure-scenarios.md`, `OPERATIONS.md:854-872` | |
| Бэкап и восстановление | есть (честно: бэкапа нет) | `OPERATIONS.md:888-914` | |
| Обновление версий, закреплённые образы | частично | `OPERATIONS.md:844-852`, `docs/supply-chain.md` | процедура обновления (A2-12) |
| Секреты и доступы | частично | `README.md:143-158`, `OPERATIONS.md:300-349` (Access control), `:905-907` | смена секретов (A2-11) |
| Мониторинг, дашборды Grafana | частично, не проверено по содержанию | `OPERATIONS.md:706` (`### Dashboards`), три файла `observability/grafana/dashboards/{infra,marketplace,pipeline-health}.json` | раздел не прочитан |
| Обслуживание Iceberg | есть | `OPERATIONS.md:767-807`, ADR-025 | |
| Сценарии отказов | есть | `OPERATIONS.md:854-872`, `docs/failure-scenarios.md` | |
| ADR и как добавить | есть | `change-process.md:34` (пять частей `DECISIONS.md:447-468`) | |
| Ограничения и риски | есть | `architecture/risks.md`, `README.md:131-141`, evidence «Not proven yet» | |
| Глоссарий | есть | `start/glossary.md` | нет «backfill» (A2-14) |
| Логи | частично | `OPERATIONS.md:144`, `:533`, `disk-full.md:23` | A2-15 |

## 6. Находки

| # | Серьёзность | Файл:строка | Что не так | Предложение правки | Стенд или решение владельца |
|---|---|---|---|---|---|
| A2-01 | высокая | `handbook/docs/guides/add-column.md:22-23,44-45` против `oltp/replayer/replay.py:23,138,188-189` | путь `evolution/` с `REPLAY_SCHEMA_EVOLUTION_AT` применяет только `003_orders_sales_channel.sql`; читатель применит чужую колонку к источнику | G3, шаги 2-3 и файл 1: «evolution-механизм реплеера обслуживает только образец 003; для своей колонки новый файл верхнего уровня и `make migrate`, затем расширить `source_tables`/`ADD_COLUMN` в `test_contracts.py`»; 4-6 строк на язык | нет |
| A2-02 | высокая | 46 мест «on a copy» в `handbook/docs/guides/add-*.md` и `change-process.md` (12, 9, 7, 6, 5, 4, 3); определение `add-alert.md:11`; `OPERATIONS.md:605-606` «a second stack of this repo would collide» | проверка «на копии стенда» нигде не описана и на том же хосте невозможна; читатель пропустит проверку или сделает её на живом стенде | раздел в G0 «Что такое копия стенда»: другая машина или ВМ, чистый клон, `make secrets` с `REPLAY_DATA=sample`, `make bootstrap`; либо честная строка, что на одном хосте такие проверки невыполнимы; 10-15 строк | решение владельца (что считать копией) |
| A2-03 | средняя | `add-source-table.md:55`, `add-column.md:47` против `streaming/spark_jobs/contracts.py:19-24,80-83`, `reconcile.py:214-235` | не сказано, что типы ограничены четырьмя парами; `boolean`, `date`, `timestamptz` падают в `parse_contract` | G2 шаг 4 и G3 шаг 5: список поддерживаемых типов и что новый тип это правка кода (`contracts.py`, `reconcile.py` `row_hash_sql_*`, `test_contracts.py` `COLUMN`/`silver_types`); 3-4 строки | нет |
| A2-04 | средняя | `add-source-table.md:63` против `oltp/replayer/load.py:20-41`, `scripts/fetch_data.py:14-24`, `scripts/make_sample.py:18-29`, `.github/workflows/smoke.yml:43-57`, `scripts/verify.sh:70-74` | нет источника строк для таблицы вне Olist; smoke CI на выборке покраснеет на проверке числа таблиц | G2 шаг 12: абзац «откуда строки» и список `make_sample.py`, `data/sample`, `SHIFTED_COLUMNS`, `smoke.yml`; 4-6 строк | решение владельца: генератор данных для таблицы вне Olist |
| A2-05 | средняя | `add-source-table.md` (нет), `change-process.md:39` (общий шаг 8) | не перечислены документы с «seven tables» (`verify.sh:6`, `OPERATIONS.md:107-108`, `observability/README.md:31`, ERD, D02, `change-process.md:49` и др.) | команда поиска в G2, как в G5 и G6: `git grep -nE 'seven\|7 (source )?tables\|семь' -- ':!docs/planning'` и перерисовка ERD; 3 строки | нет |
| A2-06 | низкая | `add-source-table.md:53` против `tests/unit/test_contracts.py:129-141` | не назван тест разбора CHECK; CHECK в новой миграции его краснит | одна-две строки в шаге 2 | нет |
| A2-07 | средняя | `add-column.md:37` против `tests/unit/test_contracts.py:109,141` | «not guarded by the test» неверно: `enum` для CHECK вне `001` краснит равенство доменов | переписать: «тест покраснеет, пока `source_domains` не читает поздние миграции; расширить его можно»; 2 строки на язык | нет; вывод по коду, `pytest` на мутации не запускался |
| A2-08 | средняя | `add-column.md:50` | движок и тип `ALTER` открыты | таблица Spark-тип → Trino-тип (string→varchar, int→integer, decimal→decimal, timestamp_ntz→timestamp(6)) и форма команды через `make trino`; 4-5 строк | стенд или копия для проверки; `ALTER` руками только с «ок» владельца |
| A2-09 | низкая | `add-column.md:25,48` против `dbt/models/staging/stg_products.sql:2-14` | названа только `fct_orders.sql:3`; staging и intermediate с явным списком колонок не названы | по таблице: `stg_<t>.sql` → (`int_orders_enriched.sql`) → модель gold; 3 строки | нет |
| A2-10 | низкая | `add-alert.md:48`, `add-alert.ru.md:48` против `handbook/docs/architecture/quality.ru.md:41`, `engineering/tests.ru.md:19`, `operations/index.ru.md:6` | шаблон поиска только английский; проверка шага 8 проходит при устаревших русских страницах | добавить `\|16 правил\|13 алерт` в шаблон; по строке на язык | нет |
| A2-11 | средняя | `README.md:143-158`, `OPERATIONS.md:905-907`, `docs/evidence.md:520-528` | смены секретов нет; смена ключей MinIO в `.env` без правки warehouse Lakekeeper не описана | подраздел OPERATIONS «Смена секрета» или честное «не поддерживается, не проверено»; 5-10 строк | решение владельца и стенд |
| A2-12 | средняя | `OPERATIONS.md:844-848`, `docs/supply-chain.md` (раздел Pinned images) | есть механика пина, нет процедуры обновления версии | руководство G9 или подраздел OPERATIONS: правка тега и digest, проверки (`test_pinning`, `make check`, `test-spark`, smoke), пересоздание контейнера, связки версий, откат; образец `6e114af`; 15-20 строк | решение владельца об объёме |
| A2-13 | средняя | `dbt/profiles.yml:5-12,15-22`, `add-dbt-model.md` (шаг 8) | нет изолированной цели dbt; руководство не говорит, что любой `dbt build` пишет в gold потребителей | абзац в G4 «Уровень и подготовка»; 2-3 строки | решение владельца, если нужна цель-песочница (правка кода) |
| A2-14 | низкая | сайт: `grep -rli backfill stage/en` → только `guides/add-column.md`, `repo/DECISIONS.md` | backfill не находится; ответ в `OPERATIONS.md:204-206,244-247` и G4 шаг 9 | термин в глоссарии со ссылками на три места; 5-8 строк | нет |
| A2-15 | низкая | `OPERATIONS.md:144,533`, `docs/runbooks/disk-full.md:23` | нет раздела «Где логи» | 5 строк в OPERATIONS или ссылки на `operations/index` | нет |
| A2-16 | низкая | `docs/runbooks/dq-checks.md:122-125` | `make verify` «with the scheduler stopped» без слова о согласовании; у пункта 3 нет действия | 2-3 строки | нет |
| A2-17 | низкая | `README.md:73` против `docker/compose.yaml:359,362` | минимальная версия Docker Compose не названа | одна строка после проверки версии | не проверено, нужна сверка с документацией Compose |
| A2-18 | низкая | `add-source-table.md:59` против `connect/register.sh:33`, `streaming/spark_jobs/settings.py:24`, `silver_upsert.py:314-315` | на тихом стенде таблица не появится; `make silver` как способ не назван | 2 строки | `make silver` требует «ок» |
| A2-19 | низкая | `add-quality-check.md:58` (номер по подсчёту, не сверен) | «Kind C is also the first step of a new silver table»: в G2 это шаг 10 | «one of the steps» | нет |
| A2-20 | низкая | `change-process.md:36` против `handbook/docs/engineering/tests.md:21` | G0 не называет `make hooks` (pre-commit с gitleaks) | одна строка | нет |

## 7. Итог

Уровень ролей:
- Data / analytics engineer: может планировать и делать изменения gold, DAG, проверок и откатывать их по G4-G7 без коллеги; новую таблицу источника (G2) доведёт с одним-двумя вопросами, новую колонку (G3) без коллеги не доведёт; backfill и проверка модели вне боевого gold не описаны.
- Platform / DevOps: поднимает стенд, работает по алерту и runbook, перезапускает стрим без потери данных сам; обновление версий, смена секретов и сбор логов требуют коллеги.

Пять главных правок по убыванию пользы:
1. A2-01: G3, путь применения миграции колонки (дёшево, иначе неверное действие на источнике).
2. A2-02: определить «копию стенда» или честно снять эти проверки (46 мест; решение владельца).
3. A2-03 и A2-04: G2, поддерживаемые типы и источник строк с выборкой для smoke.
4. A2-12 и A2-11: процедуры обновления версии и смены секрета для platform.
5. A2-07 и A2-08: G3, исправить утверждение о доменах и дать соответствие типов для `ALTER`.

## Не проверено

- Ни одно утверждение G2 и G3 о красных тестах не запущено (`uv run pytest tests/unit/test_contracts.py -q` на копии с мутацией не делался); A2-07 вывод по коду.
- Минимальная версия Compose для `required: false` (context7 ответа не дал).
- Содержимое раздела Dashboards (`OPERATIONS.md:706-739`) и дашбордов Grafana.
- Русская сборка сайта: пути считались только по `stage/en`; тексты G4-G7 на русском не читались.
- Runbooks кроме `slot-wal-growth.md` и `dq-checks.md` целиком не читались; `engineering/tests.md` раздел «What CI runs» не дочитан.
- Наличие отдельной карты репозитория на своих страницах сайта (проверен только README).
- Номер строки `add-quality-check.md:58` взят подсчётом вывода `sed`.
- Кликабельность `runbook_url` в UI Prometheus.

## Состояние дерева

`git status --short` на старте сессии: пусто; запись в репозиторий не велась (Write только в `scratchpad/`: этот отчёт и `a2_bfs.py`). `git diff --stat` после работы не запускался по запрету оркестратора на новые команды.
