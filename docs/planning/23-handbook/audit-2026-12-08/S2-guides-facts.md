# S2. Факты по коду для руководств «добавить колонку», «добавить таблицу», «копия стенда»

Режим: только чтение, HEAD ветки study/handbook. Стенд не трогался, `.env` не читался. Ничего не запускал, кроме `git show --stat`, `rg`, `sed`, `grep`. Инструкций, адресованных агенту, в прочитанных файлах не встретил.
Обозначения: Ф факт, В вывод, Г гипотеза.

## 1. Миграции источника

Ф
- `Makefile:22-23`: `migrate:` `PYTHONPATH=oltp uv run python -m replayer.migrations`.
- `oltp/replayer/migrations.py:1-6`: «Apply numbered SQL migrations from `oltp/migrations` exactly once. Bookkeeping lives in `public.schema_migrations`, outside schema `shop`»; каждый файл в своей транзакции, упавший не записывается.
- `migrations.py:30-36` (`pending`): `sorted(directory.glob("*.sql"))` минус записанные в `schema_migrations`. `glob` не рекурсивный, `evolution/` не виден.
- `migrations.py:39-43` (`apply`): `cur.execute(path.read_text())` и `insert into public.schema_migrations`.
- `oltp/migrations/` содержит `001_schema.sql`, `002_debezium_signal.sql`, `evolution/003_orders_sales_channel.sql`.
- `evolution/003...sql:1-2`: «`make migrate` does not see this directory: the replayer applies the file when its virtual clock reaches REPLAY_SCHEMA_EVOLUTION_AT». Тест `tests/unit/test_replay_evolution.py:48` `test_migration_lives_outside_make_migrate`.
- `oltp/replayer/replay.py:23` `EVOLUTION = migrations.migrations_dir() / "evolution" / "003_orders_sales_channel.sql"`; `:138` `self.channel = has_column(conn, "orders", "sales_channel")`; `:111-112` `evolution_due(at, now, applied)`: `at is not None and not applied and now >= at`; `:188-189` `migrations.apply(self.conn, EVOLUTION)` и `self.channel = True`. Применяет только процесс `replayer start`/контейнер реплеера, и только при заданном `replay_schema_evolution_at`.
- Публикация: `oltp/init/01-debezium.sh:21` `create publication shop_publication for tables in schema shop`, комментарий выше «tables created by later migrations are captured without touching the connector». Коннектор: `connect/shop-connector.json` `"table.include.list": "shop.customers,...,shop.reviews"` (новая таблица в список не попадает сама), `"snapshot.mode": "initial"`.
- Тест Postgres в CI применяет только верхний уровень: `tests/unit/test_reconcile_postgres.py:169` `for path in pending(connection, migrations_dir()): apply(...)`, вставка по колонкам `TABLES` (`:171-178`).
- Тест контрактов: `ADD_COLUMN` (`test_contracts.py:26-28`) знает `varchar|text|integer|timestamp` и читает только папку `EVOLUTION` (`:69-75`); `source_tables()` читает только `001_schema.sql` (`:44-66`, `SCHEMA_SQL` `:17`). Проверка `:92-96`: `columns[: len(base)] == base` и `columns[len(base):] == [c for c in evolution_columns().get(table, []) if c in columns]`.
- `test_every_source_check_is_parsed_into_a_domain` (`:129-136`): считает `check (` во ВСЕХ файлах верхнего уровня, разбирает только `001` (`source_domains` `:109`, `:111-119`); `:139-141` `assert contract_domains() == source_domains()`.

В
- Реальный путь добавить колонку в источник сегодня: новый файл верхнего уровня `oltp/migrations/00N_<name>.sql` и `make migrate` (в `bootstrap.sh:16` так и делается на свежем стенде; на живом применит все неприменённые файлы к работающему источнику). Папка `evolution/` не механизм общего назначения: это один зашитый файл демонстрации `sales_channel`. Положить туда свой файл бессмысленно: реплеер применит `003_orders_sales_channel.sql`, а не его (A2-01 подтверждена).
- Что требует `make migrate`: в AGENTS.md он не в списке запретов и не в списке «можно»; это запись в источник (DDL `oltp/migrations` разрешён как «источник только `oltp/migrations`»). Остановка реплея кодом не требуется (нет проверки), но `alter table ... add column` берёт `ACCESS EXCLUSIVE` ненадолго (Г, поведение Postgres, не проверялось). Нужен ли «ок»: решает владелец, правило в AGENTS.md прямо не названо; в `add-column.md:75` руководство требует двух согласующих. Не проверено.
- Что подхватится само: публикация (схема целиком); событие с новым полем Debezium отдаёт, bronze хранит `after` как текст (`contracts/README.md:37-39` «Bronze needs nothing, `after` is text»), silver логирует «payloads carry fields ... does not declare» и мерджит строку (`OPERATIONS.md:~250`, Spark-тесты `test_silver_upsert.py`). Снимок не нужен.
- Что не подхватится: контракт `contracts/silver/<t>.json`, `TABLES` (`airflow/dags/lakehouse/reconcile.py:52`), колонка silver (нужен `ALTER`), gold-модель, `INSERT_*` реплеера (если пишет таблицу).
- Что краснеет: (а) контракт с колонкой из `00N_*.sql` краснит `test_contract_matches_the_source_table` на `:96` (колонка есть в контракте, нет в `evolution_columns`), пока тест не научат читать верхний уровень; (б) любой `check (` в новой миграции краснит `:129-136` и, с `enum` в контракте, `:141` (A2-06, A2-07 подтверждены: `add-column.md:37` «not guarded by the test» неверно для `enum`); (в) колонка типа `numeric`/`boolean`/`date` не распознаётся `ADD_COLUMN`/`COLUMN`.
- Г: порядок «источник первым» безопасен только потому, что лишнее поле игнорируется (`contracts/README.md:39`); Debezium подхватывает новую колонку по relation-сообщению pgoutput без перезапуска. Не проверено живьём (в `OPERATIONS.md` сказано, что 003 на стенде не применялась).

Не проверено: `uv run pytest tests/unit/test_contracts.py -q` на мутации; `make migrate` живьём; блокировка `ALTER`.

## 2. Типы

Ф
- `streaming/spark_jobs/contracts.py:19-23` `WIRE_TYPES = {string: StringType, integer: LongType, number: DoubleType}`; `:24` `SILVER_TYPES = re.compile(r"string|int|bigint|timestamp_ntz|decimal\(\d+,\d+\)")`.
- `contracts.py:78-83` (`parse_contract`): `unsupported wire type ...` / `unsupported silver type ...` (`ValueError`). Вызывается из `load_contracts` (`:99-108`) в `main()` `silver_upsert.py:335`, до старта Spark-сессии: падает весь job `silver_upsert` (все 7 таблиц, не одна). Тест `test_contracts.py:187` `test_unsupported_types_are_rejected`: `boolean` как wire type и `varchar(32)` как silver type отклоняются.
- `contracts/README.md:25-30`: 4 пары «in use»: varchar/char/text -> string/string; integer/smallint -> integer/int; numeric(p,s) -> number/decimal(p,s); timestamp -> integer/timestamp_ntz. `README.md:37-39` про `decimal.handling.mode=double`, `time.precision.mode=connect`.
- Коннектор: `shop-connector.json` `"decimal.handling.mode": "double"`, `"time.precision.mode": "connect"`.
- Приведение: `contracts.py:61-72` `_cast`: `timestamp_ntz` из epoch ms, остальное `try_cast(... as <silver_type>)`.
- Reconcile: `airflow/dags/lakehouse/reconcile.py:214-224` `row_hash_sql_postgres`: особые только `timestamp_ntz` и `decimal`, иначе `(col)::text`; `:226-235` Trino: иначе `cast(col as varchar)`.
- Тестовый разбор источника: `test_contracts.py:33-41` `silver_types()` для неизвестного типа возвращает `("string","string")`; `COLUMN` (`:22-25`) не знает `boolean`, `date`, `timestamptz`, `bigint`: такая строка в `001` пропускается и колонка не попадёт в `base`.
- ALTER в silver: код его не делает. `silver_upsert.py:192-215` `ensure_table`: `create table if not exists`, затем сверка `actual != expected` (`:208`), при расхождении `RuntimeError` «missing [...], unexpected [...]. Align the contract and the table (ALTER TABLE ... ADD COLUMN) first.» (`:209-213`). Только `bronze_cdc_ingest.py:83` сам делает `alter table ... add column` (для bronze, не silver). `contracts/README.md:37` «run ALTER TABLE lake.silver.<table> ADD COLUMN» (вручную). Инструмент для ручной команды: `make trino` (`Makefile:86-87`: `trino --catalog lake`); правила Trino `docker/trino/etc/rules.json:5-18` дают пользователю CLI все права на каталог `lake` (`OPERATIONS.md:319`).

В
- `boolean` в источнике: `parse_contract` не принимает `type: boolean` (ошибка при старте job, `contracts.py:81`); если записать `string`, то «работает» только в Г: JSON-boolean в `StringType` поле `from_json` Spark даёт "true"/"false" (Г, не проверено). Нужна правка кода (`WIRE_TYPES`/`SILVER_TYPES`, `reconcile.py` row_hash, `test_contracts.py` `COLUMN`/`silver_types`).
- `date` при `time.precision.mode=connect`: Г, Debezium отдаёт целое число суток от эпохи (Connect `Date`); контракт `integer` -> `int` загрузит число, а не дату; нужен новый `x-silver-type` и ветка в `_cast`. Не проверено (context7/Debezium доку не открывал).
- `numeric(p,s)`: поддержан (`number` -> `decimal(p,s)`), но через `double`, как и сказано в README; `ADD_COLUMN` в тесте `numeric` не знает (`:26-28`), значит для колонки из миграции тест надо расширять.
- Соответствие для `ALTER` в silver (Spark simpleString, который сверяет `:206-207`) и Trino-типов: в коде нигде не записано (A2-08 подтверждена). Предложение из аудита (string -> varchar, int -> integer, decimal(p,s) -> decimal(p,s), timestamp_ntz -> timestamp(6)) основано на документации Trino/Iceberg, мной по коду не проверено. Г: тип `timestamp(6)` в Trino для Iceberg `timestamp_ntz` даёт `timestamp` без пояса; расхождение обнаружит `ensure_table` на следующем запуске (`:208`).
- Кто делает ALTER: человек вручную (Trino CLI или Spark SQL); автоматизации нет. Права: ручной `ALTER` silver без «ок» запрещён по AGENTS.md (DDL silver только контракт и `ensure_table`); то есть `ALTER` сам по себе противоречит букве правила, и это решение владельца.

Не проверено: поведение `from_json` для boolean/date; `ALTER ... ADD COLUMN` через Trino на защищённой (`protected`) таблице Lakekeeper (`scripts/lakekeeper/protect.sh`).

## 3. Новая таблица: откуда строки, «7 таблиц»

Ф
- `oltp/replayer/load.py:20-30`: `REFERENCE` (customers, sellers, products) и `HISTORY` (orders, order_items, payments, reviews) жёстко привязаны к CSV Olist; `:31-41` `SHIFTED_COLUMNS` для сдвига дат (orders 5 колонок, order_items `shipping_limit_date`, reviews 2).
- `scripts/fetch_data.py:14-24` список файлов Kaggle; `scripts/make_sample.py:1-29`: срез 2000 заказов, `SEED = 20260919`, `PARENTS`/`CHILDREN` по ключам Olist; результат в `data/sample/` (8 CSV: 7 таблиц + `product_category_name_translation.csv`, закоммичены).
- `REPLAY_DATA`: `.env.example` `REPLAY_DATA=raw` («raw is the full Olist download; sample is the committed slice»), `DECISIONS.md:48`, `tests/unit/test_load.py:30-47`.
- Smoke: `.github/workflows/smoke.yml:42-57`: `make secrets`, `sed ... REPLAY_DATA=sample`, `make bootstrap` (+ `grep -qx 'verify ok'`), `make replay-burst SECONDS=60`, `make verify`, повторный `make bootstrap` (ждёт `replay state exists, load skipped`).
- `scripts/verify.sh:70-74`: `count(distinct source_table) from bronze.cdc_events where source_table in ('customers','sellers','products','orders','order_items','payments','reviews')`, `[ "$tables" = 7 ] || fail "bronze holds events of $tables of the 7 source tables"`. Литерал, не вычисляется из контрактов; страж `tests/unit/test_verify_script.py:388` `test_verify_script_table_literal_is_the_seven_contracts` и фейк `echo 7` (`:61`).
- `scripts/bootstrap.sh:18-21`: `replayer status` ок -> «replay state exists, load skipped»; иначе `replay-load`.
- Места с «7/семь» вне `docs/planning` и `handbook` (`rg`, не исчерпывающе):
  код: `scripts/verify.sh:6,74`; `streaming/spark_jobs/bronze_cdc_ingest.py:145` (комментарий);
  тесты: `tests/unit/test_verify_script.py:61,388`; `test_reconcile.py:36` (`test_all_seven_source_tables_are_covered`); `test_reconcile_sql.py:159,174`; `test_chaos_silver_kill.py:225,425,448,455` («N of 7 tables»); `test_reconcile_postgres.py` (перечень таблиц, `ROWS`);
  документы: `README.md:6,18,29`; `OPERATIONS.md:107-108`; `DECISIONS.md:128,239`; `dbt/README.md:13`; `tests/README.md:19`; `scripts/README.md:7`; `observability/README.md:31`; `docs/evidence.md:23,77,102,135,602,681,737`; `docs/interview-notes.md:25,67,83,332,338,341`; `docs/failure-scenarios.md:108,137,190,310,334`; `docs/runbooks/dq-checks.md:79,94`.
  Перечни имён: `connect/shop-connector.json` (`table.include.list`), `dbt/models/staging/_sources.yml`, `oltp/replayer/load.py`, `scripts/verify.sh`, `airflow/dags/lakehouse/reconcile.py` (`TABLES`). Также `KAFKA_PARTITIONS=3` x 7 = 21 партиция (`docs/interview-notes.md:25`, `docs/evidence.md`).
  Справочник: `rg -c` дал 50+ файлов в `handbook/` (ERD, D01-D18, learn/, guides/, architecture/, data/ и `.ru` версии).

В
- У новой таблицы вне Olist нет источника строк в коде: реплеер знает только CSV Olist, `make_sample.py` режет только их. Нужны: (1) своя загрузка в `load.py` или писатель в реплее, (2) строки в `data/sample` (правка `make_sample.py` и пересборка с данными Kaggle, либо ручной CSV), (3) правка литерала `verify.sh:70-74` и теста `:388`, иначе smoke и `make verify` красные: «of the 7» (A2-04 подтверждена).
- Если у новой таблицы нет событий (нет писателя), `verify.sh:74` падает в любом случае после добавления в список; если не добавлять в список, `reconcile` (Postgres против silver) всё равно её сверит через `TABLES`/контракты.

Не проверено: полнота списка выше (rg ограничен словами «seven/7 tables/семь»); тесты с перечнем имён без числа.

## 4. Цепочка dbt для новой колонки

Ф
- Образец из «Worked example» `add-column.md:95`: коммит `db3e27f` «oltp: schema evolution at a virtual time, orders gain sales_channel mid-stream»; `git show --stat`: 9 файлов, 301 вставка, 20 удалений: `.env.example`, `docs/planning/04-w2-spec.md`, `oltp/README.md`, `oltp/migrations/evolution/003_orders_sales_channel.sql` (+7), `oltp/replayer/replay.py` (+41), `oltp/replayer/settings.py` (+12), `tests/unit/test_contracts.py` (+45), `tests/unit/test_replay_evolution.py` (+157), `tests/unit/test_settings.py` (+30). Ни контракта, ни dbt, ни silver: образец покрывает только сторону источника.
- Staging: `dbt/models/staging/stg_products.sql:2-14` перечисляет колонки явно (`product_weight_g` и т.д.), `from {{ source('silver','products') }}`; для orders `stg_orders.sql:4` (`order_status`). `_sources.yml:23-25` перечисляет таблицы без колонок.
- Intermediate: `int_orders_enriched.sql:5-17` явный список колонок orders из `stg_orders`.
- Marts: `fct_orders.sql` выбирает из `int_orders_enriched` (`:3` начало select, список `:3-33`); `dim_products.sql:2-13` явный список из `stg_products` + join `category_translation`.
- yml: описания колонок `_staging.yml` (stg_orders `:8`, stg_products `:158`), `_core.yml` (fct_orders `:2`, dim_products `:117`); `_marts.yml`. `int_orders_enriched` в `_intermediate.yml`.
- Тесты: `tests/unit/test_reconcile.py:41` `test_gold_columns_exist_in_the_model` (колонка в `GOLD_PAIRS` должна быть в `select` модели), `:27` `test_columns_follow_the_contract`.

В
- Минимальная цепочка:
  - products: `stg_products.sql` -> `dim_products.sql` (+ описание в `_staging.yml`/`_core.yml`, по желанию).
  - orders: `stg_orders.sql` -> `int_orders_enriched.sql` -> `fct_orders.sql` (+ `int_daily_sales`/`mart_*` только если колонка нужна витрине).
  - order_items: `stg_order_items.sql` -> `fct_order_items.sql` (Г, файл не открывал: `fct_order_items.sql:13` берёт `o.order_status`, то есть join с orders).
  - sellers: `stg_sellers.sql` -> `dim_sellers.sql` (Г, по образцу products).
  - customers, payments, reviews: `GOLD_PAIRS` их не охраняет, колонка в gold только если модель её берёт (A2-09 подтверждена).
- Обязательность yml для колонки: тест, требующий описания каждой колонки, мной не найден (Г); не проверено.
- `mart_daily_sales` с `on_schema_change='fail'` (аудит A2, `mart_daily_sales.sql:8`) упадёт, если изменится набор колонок самой витрины; для колонок `fct_*`/`dim_*` (`+on_table_exists: replace`, `dbt_project.yml`) нет.

Не проверено: `fct_order_items.sql`, `dim_sellers.sql` полностью; `dbt parse` с изменением.

## 5. Цели dbt

Ф
- `dbt/profiles.yml`: `target: dev` (`:3`); `dev`: `database: lake`, `schema: gold`, host `TRINO_HOST` (по умолчанию 127.0.0.1), port `TRINO_PORT` (8080); `ci`: те же `database: lake`, `schema: gold`, комментарий «dbt parse in CI: never connects».
- Макроса `generate_schema_name` нет (`grep` по `dbt/`), `+schema` в `dbt_project.yml` не задан: все модели пишутся в `lake.gold`. Переменных, меняющих схему, нет.
- `dbt/README.md:3` «writing every model to `lake.gold`»; `:7-11` «a saved model edit reaches `lake.gold` with the next run. Pause `dbt_build` before editing models, and run `make dbt-build` by hand only while it is paused and no `iceberg_maintenance` run is in flight»; `:29-30` «`ci` (parse only)». `Makefile:205-212`: `dbt-parse` (`--target ci`, без хранилища), `dbt-build` (`--target dev`), `dbt-docs`.
- `OPERATIONS.md:565`: `dbt_build` запускает `dbt build` для `lake.gold`; `:154`: песочница есть только у `make iceberg-demo` (`lake.demo.orders`), не у dbt.
- Права: `docker/trino/etc/rules.json`: `dbt` как «everyone else» имеет все права на каталог `lake` и владение схемами, т.е. создать другую схему может.

В
- Собрать модель, не трогая `lake.gold`, нельзя без правки кода: новая цель в `profiles.yml` с другим `schema` (например `gold_sandbox`) потребует, чтобы модели читали `source('silver', ...)` (читают, схема silver задана в `_sources.yml`) и чтобы Superset/Grafana не видели схему (`rules.json`: читают только `lake_ro.gold` по шаблону `(fct|dim|mart)_.*`). `ref()` в такой схеме резолвится на модели той же схемы, значит `dbt build` в песочнице строит все зависимые модели заново. Решение владельца (правка `profiles.yml`, A2-13).
- Без записи: `make dbt-parse` (проверяет синтаксис и `ref`, не данные); `dbt compile` Г требует подключения для `run_query`/introspection, не проверено.
- Любой `dbt build` на живом стенде пишет в `lake.gold` потребителей.

## 6. «Копия стенда»

Ф
- Определение: `change-process.md` (хэндбук) и `add-alert.md:11` (по аудиту A2) дают только фразу; в репо слово «копия» не определено. `OPERATIONS.md:605-606`: «The name is global to the Docker host: a second stack of this repo would collide on it» (имя контейнера `lakehouse-silver-merge`, `airflow/dags/silver_upsert.py:54`, `Makefile:104`).
- Первая проверка чистого клона: `docs/planning/08-w3-plan/T00-clean-clone.md:589-596` и `docs/planning/07-w3-spec.md:93`: клон в соседнем каталоге `../lakehouse-fresh`, живой стек перед этим остановлен `make down PROFILE=core,query` (тома целы), в `.env` клона `COMPOSE_PROJECT_NAME=lakehouse-fresh` и `REPLAY_DATA=sample`, затем `make bootstrap`; `archive/HANDOFF-2026-10-24...:165` «`lakehouse-fresh` удалён вместе с томами, с «ок» владельца».
- `.env.example:3` `COMPOSE_PROJECT_NAME=lakehouse`; `airflow/dags/lakehouse/settings.py:87-88` сеть `<project>_lake`; `docker/compose.yaml:41-52` сеть `lake` и тома `postgres_oltp, postgres_meta, kafka, minio, prometheus, grafana, superset` без явных `name:` (т.е. с префиксом проекта, Г по поведению compose); `container_name` в compose не используется (0 совпадений).
- Порты: `compose.yaml` публикует `"${BIND_IP:?...}:5432:5432"`, 9092, 8083, 9000/9001, 8181, 4040-4043, 8000, 8080, 5433, 8090, 9090, 3000, 8088, 5008, 8085 (строки 74-877): меняется только IP (`.env.example` `BIND_IP=127.0.0.1`), номера портов зашиты, параметров портов нет.
- Образы: `compose.yaml:126,275,309,353,398,429,528,559,588,734` теги `lakehouse/spark:dev`, `lakehouse/airflow:dev`, `lakehouse/connect:dev`, `lakehouse/replayer:dev`, `lakehouse/container-exporter:dev` одинаковы у любого проекта; `pull_policy: never` (`:277` комментарий).
- Адреса 127.0.0.1 зашиты: `Makefile:119,208-209` (connector-status), `connect/register.sh:12` (`CONNECT_URL` переопределяется), `dbt/profiles.yml` (`TRINO_HOST/PORT` переопределяются), `oltp/replayer/settings.py:24` (`oltp_host` из `BIND_IP`) и `:47` `http_host`; `scripts/chaos/lib.sh` 6 раз, `scripts/chaos/{spark-kill,connect-pause,postgres-restart}.sh` по разу.
- Скрипты, ищущие контейнеры по имени `lakehouse-<service>-1`, в другом проекте не работают: `docs/planning/07-w3-spec.md:102` (`spark-kill.sh`, `connect-restart.sh`, `late.sh`); `scripts/chaos/lib.sh:155-169` исправлено на поиск через compose.
- `bootstrap.sh:18-21`: при существующем replay state загрузка пропускается. Том `postgres_oltp` хранит и `replay.state`.
- Ресурсы: `README.md:74` «WSL2 with 12 GB; 20 GB disk».

Таблица вариантов

| Вариант | Что сделать | Что уже поддержано кодом | Что сломается или чего нет | Риск для основного стенда |
|---|---|---|---|---|
| (а) второй клон на том же хосте, оба стенда запущены | клон, `make secrets`, `COMPOSE_PROJECT_NAME=<другое>`, `REPLAY_DATA=sample`, `make bootstrap` | имя проекта через `.env` (сеть `<project>_lake` в DAG, `lib.sh` без имён контейнеров, T00 так делали), тома и сеть с префиксом проекта (Г) | все 16 опубликованных портов на одном `BIND_IP` заняты: старт упадёт или (Г) второй `up` не поднимет сервис; `BIND_IP=127.0.0.2` (Г, на WSL2 loopback 127/8) обходит порты, но `Makefile:119,208`, `register.sh:12`, `lib.sh` держат 127.0.0.1 и ходят к основному стенду; `lakehouse-silver-merge` уникален на хосте, merge клона получит 409 или основной откажет (`OPERATIONS.md:605-606`); общие теги образов `lakehouse/*:dev` перезаписываются сборкой клона: следующая пересоздание контейнеров основного стенда возьмёт образ из кода клона; память: 2 стенда не влезут в 12 GB WSL2 (Г) | ВЫСОКИЙ: порты, имя merge, теги образов; нет поддержки в коде. Не рекомендовать |
| (б) тот же клон, основной стенд остановлен (`make down`, без `-v`), `REPLAY_DATA=sample` | `make down`, смена `.env` | процедура T00 (стек остановлен, тома целы) | тома основного стенда НЕ чистые: `bootstrap.sh:18-19` видит `replay state` и пропускает загрузку, данные остаются от `raw`; `sample` вступит в силу только на пустых томах (`make nuke`, `down -v`: класс blast radius, нужен отдельный «ок»); смена проекта (`COMPOSE_PROJECT_NAME`) даёт новые пустые тома и оставляет старые целыми, но образы `lakehouse/*:dev` всё равно общие, и перед остановкой надо дождаться `bronze_caught_up` (Kafka retention 24 ч, `.env.example` `KAFKA_RETENTION_HOURS=24`, T00 `07-w3-spec.md:108`) | СРЕДНИЙ при другом `COMPOSE_PROJECT_NAME` (старые тома нетронуты, простой стенда на время проверки, образ `:dev` перетёрт), ВЫСОКИЙ при том же имени проекта (проверка идёт на данных основного стенда) |
| (в) другая машина или ВМ | клон, `make secrets`, `sed REPLAY_DATA=sample`, `make bootstrap`, `make replay-burst SECONDS=60`, `make verify` | точно этот путь описан в `README.md:74-82` и доказан smoke | нужны 12 GB RAM, 20 GB диска, Docker; нет автоматизации «развернуть и применить мой патч»; патч руками (`git diff --binary | git apply`, как в T00) | НИЗКИЙ (основной стенд не затронут) |
| (г) CI smoke | `gh workflow run smoke.yml --ref <ветка>` (класс C, нужен «ок» вне рутины) | `smoke.yml:42-57` на `data/sample`; 9-11 мин, до 45 | запускается на закоммиченном и запушенном коде (ветку надо запушить: `git push` вне рутины требует «ок»); не интерактивна: нельзя выполнить `ALTER`, паузы DAG, шаги руководства; проверяет только `bootstrap`, `replay-burst`, `verify`; для новой таблицы без строк в `data/sample` покраснеет (`verify.sh:74`) | НИЗКИЙ для стенда, но запись в GitHub |

В
- «Копия стенда» нигде не определена. Реально работает вариант (в) (и (г) для узкого вида проверок). На одном хосте при работающем основном стенде копия невозможна без правок кода (порты зашиты, имя merge глобально, теги образов общие). Вариант (б) возможен только при остановленном основном стенде и под другим `COMPOSE_PROJECT_NAME`, и тогда это уже не «копия» его данных, а чистый стенд на `sample`. Копии данных (клон томов) нет ни в коде, ни в документах.
- 46 мест «on a copy» (A2-02) нужно либо отнести к определению (в) + (г), либо поправить на «на чистом стенде после `make bootstrap` на `REPLAY_DATA=sample`».

Не проверено: `docker ps`, занятость портов, версию Compose; ограничение памяти; число 46 (взято из аудита, не пересчитывал); поведение `BIND_IP=127.0.0.2` на этом хосте.

## 7. Новая таблица silver на тихом стенде

Ф
- `silver_upsert.py:304-315` (`run`): `create namespace if not exists`, `QUARANTINE_DDL`, затем `for contract in contracts.values(): ensure_table(spark, contract)` ДО чтения bronze: таблица создаётся при любом запуске job, даже без новых событий. `ensure_table` `:192-203` `create table if not exists ... using iceberg`.
- `Makefile:95-111` `make silver`: отказывает при работающем `airflow-scheduler` и контейнере `lakehouse-silver-merge`, иначе `$(COMPOSE) --profile core run --rm --no-deps spark-silver` (`compose.yaml:~397-412`, `command: ["silver_upsert"]`).
- DAG: `airflow/dags/silver_upsert.py:44-48` `bronze_has_new_snapshot` (short_circuit); `lakehouse/checks.py:12-16` `new_bronze_snapshot` возвращает None, если последний снимок bronze уже слит (`str(latest) == remembered`), и `merge` пропускается. На тихом стенде (нет новых коммитов bronze) DAG не доходит до `merge`, значит `ensure_table` не выполняется.
- События новой таблицы до появления контракта: `silver_upsert.py:284-297` `no_contract` уходят в `silver.quarantine`, батч считается обработанным.
- Тема-heartbeat `__debezium-heartbeat.oltp` в bronze не попадает (аудит A2, `connect/register.sh:33`, `settings.py:24` шаблон `oltp\.shop\..*`).

В
- Таблицу silver создаёт `ensure_table` в начале любого запуска `silver_upsert`. На тихом стенде это (1) ручной `make silver` (запись в silver: «ок» владельца; `make silver` в списке жёстких запретов AGENTS.md); (2) запуск DAG, но только когда bronze получил новый снимок: на тихом стенде после шага 8 руководства снимка нет, пока не пришло событие (`make cdc-snapshot` по новой таблице даёт события и снимок, `connect/snapshot.sh`) или не пошёл реплей. Ручной `trigger` DAG при `short_circuit` пустой не создаст таблицу (Г по `checks.py:14`, `remembered` совпадёт с последним снимком; не запускалось).
- Порядок: образ со Spark-контрактом (`streaming/Dockerfile:36`) должен быть готов раньше, чем придут события новой таблицы, иначе они уйдут в `no_contract`-карантин; после этого повторная доставка не делается (checkpoint). `make cdc-snapshot` для таблицы восстановит историю (ADR-019).

Не проверено: `trigger` DAG на тихом стенде; содержимое `connect/snapshot.sh`; `streaming/Dockerfile:36`.

## Итоги по находкам аудита

Подтверждены кодом: A2-01, A2-03 (с оговоркой про boolean/date: ошибка при старте job, `contracts.py:81`), A2-04, A2-05, A2-06, A2-07 (вывод по коду, `pytest` не запускался), A2-08 (соответствие типов в коде отсутствует), A2-09, A2-13, A2-18 (уточнение: `short_circuit` в `checks.py:14`, а не только отсутствие снимка).
Опровергнуто: ничего.
Новое: (1) `make silver` и ручной `trigger` DAG различаются: `make silver` создаёт таблицу всегда, DAG только при новом снимке bronze; (2) события таблицы без контракта уходят в `no_contract`-карантин и не доставляются повторно; (3) общие теги образов `lakehouse/*:dev` и порты без параметров делают второй стенд на хосте небезопасным для основного; (4) `bootstrap.sh:18-19` не переключит старый том с `raw` на `sample`.
