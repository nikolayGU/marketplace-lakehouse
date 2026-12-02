# Добавить таблицу источника до silver { #add-a-source-table-up-to-silver }

## Когда применять { #when-to-use }

В базе-источнике (схема `shop`) появилась новая таблица, и её строки должны дойти до silver, с типами и со сверкой с источником. Руководство заканчивается на silver. Staging и витрины над новой таблицей это изменение dbt: см. [Add a dbt model, metric or gold column](add-dbt-model.md). Новая колонка в таблице, которая уже идёт в поток, это другая задача: см. [Add or change a column](add-column.md).

Ни один коммит ещё не добавлял восьмую таблицу. Каждый шаг, который не покрыт частичным образцом, помечен `Not proven` и несёт строку о том, как проверить его на копии стенда.

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: продвинутый. Вы пишете SQL-миграции, контракты JSON Schema и немного Python и знаете, какие ваши действия пишут в источник и в озеро.

Прочитайте сначала:

- [Architecture, Building blocks](../architecture/building-blocks.md) и [Architecture, Runtime](../architecture/runtime.md): путь источник, Debezium, Kafka, bronze, silver.
- [Data contracts](../reference/contracts.md): что хранит контракт silver.
- [Data Reference, ERD](../data/erd.md): семь существующих таблиц.
- [Change process](change-process.md): порядок проверок и когда нужна запись о решении.

## Файлы в порядке правки { #files-in-edit-order }

1. `oltp/migrations/001_schema.sql:98` (`replica`): образец для новой таблицы, включая `replica identity full`. Новая таблица идёт в новый пронумерованный файл `oltp/migrations/00N_<name>.sql` (существующий второй файл это `oltp/migrations/002_debezium_signal.sql:1` (`Debezium`)). Откройте [the model](../../../oltp/migrations/001_schema.sql).
2. `oltp/init/01-debezium.sh:21` (`shop_publication`): публикация охватывает всю схему `shop`, поэтому новая таблица попадает в захват без правки. Менять нечего. Откройте [the file](../../../oltp/init/01-debezium.sh).
3. `connect/shop-connector.json:16` (`table.include.list`): добавьте `shop.<table>` в список. Затем зарегистрируйте заново через `connect/register.sh`. Откройте [the file](../../../connect/shop-connector.json) и [the script](../../../connect/register.sh).
4. `contracts/silver/<table>.json`: новый контракт, написанный как `contracts/silver/orders.json:7` (`x-primary-key`). Silver создаёт таблицу из него, `streaming/spark_jobs/silver_upsert.py:192` (`ensure_table`). Откройте [the example](../../../contracts/silver/orders.json) и [the contract rules](../../../contracts/README.md).
5. `streaming/spark_jobs/silver_upsert.py:41` (`PARTITIONS`) и `streaming/spark_jobs/silver_upsert.py:43` (`PROPERTIES`): только для таблицы, которой нужна особая раскладка. Откройте [the file](../../../streaming/spark_jobs/silver_upsert.py).
6. `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`): первичный ключ новой таблицы. `SOURCE_TABLES` в `airflow/dags/lakehouse/settings.py:40` (`SOURCE_TABLES`) и `MAINTENANCE_TABLES` в `airflow/dags/lakehouse/settings.py:44` (`MAINTENANCE_TABLES`) выводятся из него. Откройте [the file](../../../airflow/dags/lakehouse/settings.py).
7. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): ключи и колонки новой таблицы, как их объявляет контракт. Откройте [the file](../../../airflow/dags/lakehouse/reconcile.py).
8. `scripts/verify.sh:70-74` (`tables`): литерал из семи имён таблиц и проверка `[ "$tables" = 7 ]`. Откройте [the file](../../../scripts/verify.sh).
9. `dbt/models/staging/_sources.yml:24` (`sellers`) и новый файл вроде `dbt/models/staging/stg_sellers.sql:8` (`source`): только если таблица нужна gold. Откройте [the sources](../../../dbt/models/staging/_sources.yml).
10. Строки, которые уже лежат в таблице источника: начальный снимок коннектора давно сделан, поэтому нужен инкрементальный снимок, `Makefile:115` (`cdc-snapshot`), см. [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table). Он пишет в источник.
11. Писатель для новой таблицы. На стенде писатель это replayer: `oltp/replayer/load.py:25-30` (`HISTORY`), список файлов истории, и `oltp/replayer/state.py:25-28` (`replay`), промежуточные таблицы `replay.*`. Таблице истории нужна ещё вставка в `oltp/replayer/replay.py:62` (`order_items`) и строка в списке сброса `oltp/replayer/__main__.py:13` (`truncate`); справочные данные идут в `oltp/replayer/load.py:20` (`REFERENCE`). Откройте [load.py](../../../oltp/replayer/load.py) и [state.py](../../../oltp/replayer/state.py).
12. `scripts/lakekeeper/protect.sh:2` (`protected`): запустите заново для новой таблицы silver, см. `OPERATIONS.md:405` (`protect.sh`). Откройте [the script](../../../scripts/lakekeeper/protect.sh).

Тесты, которые несут число или имена семи таблиц, правятся в том же изменении:

- `tests/unit/test_contracts.py:78` (`test_every_source_table_has_exactly_one_contract`), `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) и `tests/unit/test_contracts.py:144` (`test_contracts_cover_the_connector_table_list`).
- `tests/unit/test_reconcile.py:36` (`test_all_seven_source_tables_are_covered`).
- `tests/unit/test_dags.py:94` (`test_silver_keys_are_the_primary_keys_of_the_contracts`).
- `tests/unit/test_reconcile_sql.py:159` (`test_contracts_directory_of_the_repo_is_the_seven_tables_reconcile_knows`) и `tests/unit/test_reconcile_sql.py:174` (`test_cli_refuses_a_contract_set_that_is_not_the_seven_tables`).
- `tests/unit/test_reconcile_sql.py:98` (`test_cli_prints_one_tab_separated_line_per_silver_contract`): литеральный список из семи имён.
- `tests/unit/test_verify_script.py:388` (`test_verify_script_table_literal_is_the_seven_contracts`) и подставной стек в `tests/unit/test_verify_script.py:61` (`echo`), который отвечает 7.
- `tests/unit/test_chaos_silver_kill.py:17` (`TABLES`) и `tests/unit/test_chaos_silver_kill.py:313` (`test_the_tables_of_the_fake_are_the_contracts`).
- `tests/unit/test_reconcile_postgres.py:46` (`ROWS`), `tests/unit/test_reconcile_postgres.py:102` (`LOAD_ORDER`) и `tests/unit/test_reconcile_postgres.py:206` (`test_the_seed_covers_every_table_reconcile_knows`). Им нужен Postgres, и они идут только в CI.

Имена и числа «семь» в этих тестах и в `verify.sh` это места для правки, а не проверки, которые надо ослабить. Они сравнивают один список с другим (контракты с коннектором, с `TABLES`, с `SILVER_KEYS`, с литералом в `verify.sh`). Когда вы добавляете контракт, список с одной стороны растёт, и другая сторона должна за ним последовать. Тест падает первым, и в этом смысл: он показывает, какое место вы забыли. Не ослабляйте утверждение, чтобы тест прошёл.

## Шаги { #steps }

Метка каждого шага есть в разделе [Status](add-source-table.md#status) и в [worked example](add-source-table.md#worked-example). Порядок важен в трёх местах: таблица silver должна существовать раньше, чем настройки Airflow её назовут; образ с контрактом должен существовать раньше, чем коннектор начнёт слать события новой таблицы; DAG, которые читают настройки, остаются на паузе, пока не станет зелёной первая сверка.

1. Сначала напишите тест. Начните с места, которое считает таблицы, например `tests/unit/test_reconcile.py:36` (`test_all_seven_source_tables_are_covered`): переименуйте его и заставьте ждать новый контракт. Запустите `uv run pytest tests/unit/test_reconcile.py -q` и убедитесь, что он падает. Not proven: ни один коммит не добавляет таблицу, поэтому красного прогона такого рода нет. Проверьте на копии: добавьте `contracts/silver/<table>.json` и прочитайте, какие тесты из списка выше покраснели.
2. Напишите миграцию `oltp/migrations/00N_<name>.sql` по образцу `oltp/migrations/001_schema.sql:98` (`replica`): `create table shop.<table>`, первичный ключ, `alter table shop.<table> replica identity full`. Not proven: ни один коммит не добавляет таблицу источника через миграцию. Учтите, что `tests/unit/test_contracts.py:18` (`SCHEMA_SQL`) читает только `001_schema.sql`, а `source_tables()` в `tests/unit/test_contracts.py:44` (`source_tables`) узнаёт только те типы, которые знает его регулярное выражение (`tests/unit/test_contracts.py:22` (`COLUMN`)). Таблица из более позднего файла невидима для `tests/unit/test_contracts.py:78` (`test_every_source_table_has_exactly_one_contract`) и `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`), поэтому тест надо научить читать более поздние миграции. Расширить его значит усилить, а не ослабить. Проверьте на копии: добавьте миграцию и запустите `uv run pytest tests/unit/test_contracts.py -q`.
3. Примените её: `make migrate` (`Makefile:22` (`migrate`)); строка, которую он печатает для файла, это `applied <file>` (`oltp/replayer/migrations.py:59` (`applied`)). Он пишет в базу-источник и требует согласия, см. [What writes data and who approves](add-source-table.md#what-writes-data-and-who-approves). Not proven: прогона для новой таблицы нет. Проверьте на копии базы-источника: `psql` показывает таблицу в `shop`.
4. Напишите `contracts/silver/<table>.json`: `x-source-table`, `x-primary-key`, `required` и для каждой колонки `type` и `x-silver-type` по таблице в [contracts/README.md](../../../contracts/README.md). Добавьте `shop.<table>` в `table.include.list` в `connect/shop-connector.json:16` (`table.include.list`) только в файле; она ещё не зарегистрирована. Проверка: `uv run pytest tests/unit/test_contracts.py -q`; `tests/unit/test_contracts.py:144` (`test_contracts_cover_the_connector_table_list`) сравнивает эти два. Изменение контракта записывается в `DECISIONS.md` (`contracts/README.md:3` (`DECISIONS.md`)); запись пишется в том же изменении. Not proven: семь контрактов пришли с `d8b00cd`, поэтому формат доказан, а добавление нет. Проверьте на копии: добавьте файл и запустите тест.
5. Только для таблицы со своей раскладкой: `streaming/spark_jobs/silver_upsert.py:41` (`PARTITIONS`) и `streaming/spark_jobs/silver_upsert.py:43` (`PROPERTIES`); сегодня она есть только у `orders`. Проверка: `make test-spark SPARK_TESTS=test_silver_upsert.py`. Not proven: ни один образец не добавляет таблицу с раскладкой.
6. Исправьте литерал и число в `scripts/verify.sh:70-74` (`tables`): новое имя, `[ "$tables" = 8 ]` и текст `of the 8 source tables`, который тоже читает `tests/unit/test_verify_script.py:388` (`test_verify_script_table_literal_is_the_seven_contracts`). Затем остальные места с семью именами, перечисленные выше. Проверка: `uv run pytest tests/unit -q -k "verify_script or reconcile_sql or reconcile or chaos_silver_kill"`. Not proven: ни один образец не правит эти места. Риск, из чтения кода, не запускался: подставной стек в `tests/unit/test_verify_script.py:61` (`echo`) отвечает 7 на подсчёт таблиц, поэтому тестам здорового стека может понадобиться, чтобы подставной стек отвечал 8. Проверьте на копии.
7. Пересоберите образ Spark, потому что контракты копируются в него (`streaming/Dockerfile:36` (`contracts`), именованный контекст сборки в `docker/compose.yaml:308` (`contracts`)). Записанная команда: `docker compose ... --profile core build spark-bronze` (`OPERATIONS.md:777` (`build`), в [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)); `make start` тоже пересобирает его (`Makefile:37` (`spark-bronze`)). Сделайте это до регистрации коннектора: silver отправляет события таблицы без контракта в карантин как `no_contract` (`streaming/spark_jobs/silver_upsert.py:294` (`no_contract`)), а события из карантина не повторяются ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). Not proven: пересборка под новый контракт не записана. Проверьте на копии: после шага 12 выполните в Trino `select source_table, reason, count(*) from silver.quarantine group by 1, 2` и убедитесь, что для новой таблицы нет строки `no_contract`.
8. Создайте таблицу silver. `ensure_table` создаёт её для каждого контракта в начале MERGE (`streaming/spark_jobs/silver_upsert.py:315` (`ensure_table`)). DAG пропускает MERGE, если в bronze нет снимка, который silver ещё не вливал (`airflow/dags/silver_upsert.py:44` (`bronze_has_new_snapshot`), `airflow/dags/lakehouse/checks.py:14` (`remembered`)), поэтому таблица появляется с первым MERGE после нового снимка bronze, а не при простом запуске DAG. Проверка, только чтение: `select count(*) from lake_ro.silver.<table>` в каталоге только для чтения, подключение как в [Connect and query gold](query-gold.md#steps), но без `--user superset` и с `--catalog lake_ro --schema silver`: `superset` читает только витрины gold (`docker/trino/etc/rules.json:12` (`superset`)), а для пользователя CLI по умолчанию `lake_ro` тоже только для чтения (`OPERATIONS.md:319` (`everyone`)); до прихода строк возвращает 0. Not proven: прогона для нового контракта нет.
9. Поставьте `dq_checks` на паузу до следующей правки. `airflow/dags` смонтирован в работающий Airflow (`docker/compose.yaml:571` (`airflow`) для планировщика и `docker/compose.yaml:597` (`airflow`) для обработчика DAG), поэтому сохранённая правка сразу действует. `dq_checks` читает `SILVER_KEYS` и `TABLES`; пока в новой таблице нет строк или в источнике есть строки, которых нет в silver, его сверка может упасть (вывод из кода, не запускалось). `iceberg_maintenance` читает те же настройки для своего `optimize`; когда таблица из шага 8 на месте, падать ему не на чем. Пауза и для него требует согласия владельца платформы данных (ADR-025, [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)). Пауза `dq_checks` дольше 30 минут запускает `DqChecksStale` (`observability/prometheus/alerts.yml:114` (`DqChecksStale`)), поэтому держите её короткой и ждите алерт. Проверка: в интерфейсе Airflow DAG показан как приостановленный. Not proven: пауза при изменении таблицы не записана.
10. Правьте `SILVER_KEYS` в `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`) и `TABLES` в `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`). Проверка: `uv run pytest tests/unit/test_dags.py::test_silver_keys_are_the_primary_keys_of_the_contracts tests/unit/test_reconcile.py -q`, последняя строка заканчивается на `passed`. Not proven: ни один образец не добавляет запись ни в один из них. Если таблица питает gold, `GOLD_PAIRS` строится из `TABLES` (`airflow/dags/lakehouse/reconcile.py:142` (`GOLD_PAIRS`)); сторона gold это шаг 16.
11. Зарегистрируйте коннектор с новым списком: `bash connect/register.sh`. Он создаёт топик Kafka для таблицы из `table.include.list` (`connect/register.sh:20` (`table.include.list`)); bronze читает каждый топик, который подходит под `streaming/spark_jobs/settings.py:24` (`bronze_topic_pattern`), поэтому берёт новый топик без правки кода. Это меняет коннектор Debezium и требует согласия. Проверка: `make connector-status` (`Makefile:118` (`connector-status`)) показывает `RUNNING`. Not proven: повторная регистрация с изменённым списком не записана. Проверьте на копии: зарегистрируйте и запустите `make kafka-topics` (`Makefile:89` (`kafka-topics`)).
12. Дайте таблице писателя. Без него она остаётся пустой, а `make reconcile` сравнивает ничто с ничем, поэтому зелёный результат ничего не доказывает. Справочные данные без временных меток идут в `oltp/replayer/load.py:20` (`REFERENCE`) и прямо в `shop`. Таблица истории идёт в `oltp/replayer/load.py:25-30` (`HISTORY`), получает промежуточную таблицу в `oltp/replayer/state.py:25-28` (`replay`), вставку в `oltp/replayer/replay.py:62` (`order_items`) как дочерние таблицы заказа и строку в списке сброса `oltp/replayer/__main__.py:13` (`truncate`), который использует `make replay-reset`. Запуск replayer пишет в источник и тратит бюджет реплея, поэтому требует согласия. Not proven: в replayer таблицу ещё не добавляли. Проверьте на копии: загрузите короткий файл истории и проверьте, что строки есть в `shop.<table>`, затем в silver, прежде чем доверять сверке.
13. Загрузите строки, которые уже лежат в таблице источника, командой `make cdc-snapshot TABLES="shop.<table>"` (`Makefile:115` (`cdc-snapshot`); скрипт `connect/snapshot.sh:2` (`snapshot`)). Она вставляет строку в сигнальную таблицу, поэтому пишет в источник и требует согласия. Для новой таблицы silver не хранит потоковой позиции ни для одного ключа, поэтому снимок её заполняет; ключ, который silver уже получил из потока, снимок никогда не меняет ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)). Путь доказан `1029e48`; новая таблица на этом пути `Not proven`. Проверьте на копии: `select count(*)` таблицы в Trino равен числу строк в источнике.
14. Защитите новую таблицу. OPERATIONS велит снова запускать `scripts/lakekeeper/protect.sh`, когда появляется новая таблица silver (`OPERATIONS.md:405` (`protect.sh`)); он только ставит флаг `protected` в каталоге и читает его обратно, и требует согласия. Not proven: для новой таблицы не записано. Проверьте на копии: запустите его и прочитайте флаг новой таблицы.
15. Проверьте, затем снимите паузу. Полный `make verify` отказывается с кодом выхода 2, пока работает `airflow-scheduler` (`scripts/verify.sh:43` (`scheduler`)), поэтому сначала нужно поставить `silver_upsert` на паузу и остановить планировщик. Это действие на стенде, оно требует согласия владельца платформы данных ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). Без этого согласия запустите `make verify-fast`; он только читает и не запускает MERGE, поэтому новый контракт им не проверяется. Последняя строка `verify ok`. Затем запустите планировщик, снимите паузу с `silver_upsert` и последним с `dq_checks` (и с `iceberg_maintenance`, если ставили его на паузу). Not proven: прогона на 8 таблицах нет.
16. Если таблица нужна gold: `dbt/models/staging/_sources.yml:24` (`sellers`) и `stg_<table>.sql` вроде `dbt/models/staging/stg_sellers.sql:8` (`source`), затем шаги из [Add a dbt model, metric or gold column](add-dbt-model.md). Not proven: ни один образец не добавляет источник или staging-модель для новой таблицы silver.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `make lint` `Makefile:138` (`lint`) | код выхода 0, последняя строка не записана, `Not proven` | стиль изменённых Python, SQL и YAML |
| `make test` `Makefile:154` (`test`) | код выхода 0, итог pytest `<n> passed` | юнит-тесты выше, включая те, что несут семь таблиц; тесты `tests/unit/test_reconcile_postgres.py` требуют Postgres и идут только в CI ([CI](../../../OPERATIONS.md#ci)) |
| `make check` `Makefile:157` (`check`) | код выхода 0 | `lint` и `test` вместе |
| `make test-spark SPARK_TESTS=test_silver_upsert.py` `Makefile:167` (`test-spark`) | код выхода 0 | `ensure_table` и MERGE с новым контрактом, в образе Spark |
| `make verify` `Makefile:62` (`verify`) | `verify ok` ([OPERATIONS](../../../OPERATIONS.md#daily-commands)) | bronze хранит каждую запись Kafka один раз, silver совпадает с Postgres по 8 таблицам, литерал `scripts/verify.sh:70-74` (`tables`) совпадает |
| `make verify-fast` `Makefile:65` (`verify-fast`) | `verify ok` | то же, только чтение, без MERGE |

Изменение в `contracts/` или `streaming/` доказывает полный `make verify` только после пересборки образа на шаге 7, потому что код и контракты запечены в образ, а MERGE bronze в silver с ними делает только полный запуск; `make verify-fast` этого не делает. Полный verify пишет в озеро и отказывается, пока работает планировщик, см. шаг 15.

Результат `reconcile` пустое свидетельство, пока в таблице нет строк ни с одной стороны. Проверьте число строк новой таблицы в источнике, прежде чем читать `verify ok` как доказательство. Это шаг 12.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

| Действие | Куда пишет | Кто согласует |
|---|---|---|
| Правки файлов в `contracts/`, `streaming/`, `tests/`, `scripts/` и `make check` | рабочее дерево | никто, кроме ревью |
| Сохранённая правка в `airflow/dags` | сразу в работающий Airflow: монтирование живое | владелец платформы данных, DAG сначала на паузе (шаги 9 и 10) |
| `make migrate` | база-источник: новая таблица | владелец платформы данных и владелец данных |
| `bash connect/register.sh` | конфигурация коннектора Debezium и топики Kafka | владелец платформы данных |
| `make cdc-snapshot` | сигнальная таблица в источнике, затем поток CDC | владелец платформы данных и владелец данных |
| Пересборка образа Spark, пауза и снятие паузы DAG, остановка планировщика | стенд | владелец платформы данных |
| Первый запуск `silver_upsert` | создаёт `lake.silver.<table>` через `ensure_table` | владелец платформы данных |
| `scripts/lakekeeper/protect.sh` | флаг `protected` в каталоге | владелец платформы данных |
| Запуск replayer, который грузит новую таблицу | база-источник, бюджет реплея | владелец платформы данных и владелец данных |
| `make verify` (полный) | silver, если bronze новее | владелец платформы данных |

Запись в источник это действие за воротами. Владелец платформы данных и владелец данных согласуют его до запуска. Настройки коннектора в том же списке. Silver создаётся только из контракта через `ensure_table`; создавать или менять таблицу silver руками в это руководство не входит.

## Откат { #rollback }

1. Поставьте `dq_checks` и `silver_upsert` на паузу, затем сделайте `git revert` коммита с миграцией, контрактом, настройками, `TABLES`, `verify.sh` и тестами и пересоберите образ. Снимите паузу с обоих, когда таблицы не будет в настройках.
2. Таблица, созданная в источнике, там остаётся: исполнитель миграций записывает файлы и не имеет шага отката. Удаление таблицы в источнике или в silver это разрушающее действие, оно требует согласия владельца платформы данных. В Lakekeeper удаление таблицы silver стирает её файлы после 7 дней мягкого удаления, а с `PURGE` сразу; защищённая таблица удаление отклоняет (шаг 14). См. [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog).
3. Уберите `shop.<table>` из `connect/shop-connector.json` и зарегистрируйте заново, с согласием.

Not proven: ни один откат таблицы источника не записан. Проверьте его на копии стенда, а не на живом.

## Разобранный пример { #worked-example }

Ни один коммит не добавил восьмую таблицу. Три коммита сделали части, которые повторяет это руководство. Они доказывают форму каждой части, а не само добавление.

| Коммит | `git show --stat` | Шаги руководства |
|---|---|---|
| `d8b00cd` | 7 файлов в `contracts/silver/`, `contracts/README.md`, `streaming/spark_jobs/contracts.py`, `tests/unit/test_contracts.py` (219 строк), фикстуры конвертов | 4: формат контракта и тесты, которые сравнивают его с источником |
| `1ec9df4` | `streaming/spark_jobs/silver_upsert.py` (184 строки), `streaming/Dockerfile` (строка `COPY --from=contracts`), `tests/unit/test_silver_upsert.py` (338 строк), `OPERATIONS.md`, `docker/compose.yaml` | 8: `ensure_table` создаёт таблицы silver из контрактов, а образ получает контракты (`COPY --from=contracts`, факт шага 7) |
| `1029e48` | `connect/snapshot.sh`, `oltp/migrations/002_debezium_signal.sql`, `connect/register.sh`, `connect/shop-connector.json` (1 строка), `DECISIONS.md` (ADR-019) | 2, 11, 13: форма файла миграции в `oltp/migrations`, `connect/register.sh` со строкой коннектора и инкрементальный снимок |

Что не доказано, по шагам:

- Шаги с 1 по 3: миграция новой таблицы `shop`. `002` создаёт сигнальную таблицу вне `shop`, а не захватываемую таблицу.
- Шаги с 5 по 7: раскладка таблицы, литерал `verify.sh` и другие места с семью именами, пересборка образа под новый контракт.
- Шаги с 8 по 10: первый запуск для нового контракта, пауза `dq_checks`, записи в `SILVER_KEYS` и `TABLES`.
- Шаг 11: повторная регистрация с изменённым списком.
- Шаг 12: replayer для новой таблицы. Этот шаг легче всего забыть, а сверка его скрывает.
- Шаги с 14 по 16: `protect.sh`, verify на 8 таблицах, dbt над новой таблицей.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код есть |
| Формат контракта, `ensure_table` для семи контрактов, сигнальная таблица и инкрементальный снимок (шаги 4 и 13) | Verified: их покрывают тесты, образцы это `d8b00cd`, `1ec9df4`, `1029e48`; новая таблица на этом пути Not proven |
| Тесты, которые считают семь таблиц | Verified: они есть; это места для правки, для восьмой таблицы не менялись |
| Шаги 1-3, 5-12, 14-16 | Not proven: ни один коммит не добавляет таблицу, проверка дана в шаге |
| Откат | Not proven: образца нет |

Метки определены в [Architecture, Status labels](../architecture/index.md#status-labels). Руководство в целом Not proven для добавления новой таблицы.
