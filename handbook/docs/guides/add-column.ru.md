# Добавить или изменить колонку { #add-or-change-a-column }

## Когда применять { #when-to-use }

Таблица, которая уже идёт в silver, получает в источнике новую колонку, и колонка должна дойти до silver (а может быть, и до gold). Колонка только в gold, посчитанная из silver, это изменение dbt: см. [Add a dbt model, metric or gold column](add-dbt-model.md). Целая новая таблица это другая задача: см. [Add a source table up to silver](add-source-table.md).

Пример есть только для части изменения в источнике и в replayer. Всё после источника (контракт, silver, dbt) помечено `Not proven`, и руководство говорит об этом на каждом шаге.

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: продвинутый. Вы правите миграцию источника, контракт silver и порядок, в котором работающий конвейер принимает новую схему.

Сначала прочитайте:

- [Data contracts](../reference/contracts.md): что хранит контракт silver и как сопоставляются типы.
- [Architecture, Runtime](../architecture/runtime.md) и [Architecture, Cross-cutting concepts](../architecture/concepts.md): как событие доходит до silver и что такое карантин.
- [Add a dbt model, metric or gold column](add-dbt-model.md): всё, что идёт после silver.
- [Change process](change-process.md): порядок проверок и когда нужна запись решения.

## Файлы в порядке правки { #files-in-edit-order }

1. Миграция в источнике: новый нумерованный файл в `oltp/migrations/` или, для изменения посреди потока, `oltp/migrations/evolution/003_orders_sales_channel.sql:4` (`sales_channel`). Откройте [пример](../../../oltp/migrations/evolution/003_orders_sales_channel.sql).
2. Replayer, если он пишет в таблицу: `oltp/replayer/replay.py:50` (`INSERT_ORDER_WITH_CHANNEL`) и настройка `oltp/replayer/settings.py:40` (`replay_schema_evolution_at`). Откройте [replay.py](../../../oltp/replayer/replay.py).
3. Контракт silver `contracts/silver/<table>.json`: новое свойство с `type` и `x-silver-type`, правила описаны в `contracts/README.md:37` (`ALTER`). Колонки `sales_channel` в `contracts/silver/orders.json` сегодня нет. Откройте [контракт orders](../../../contracts/silver/orders.json) и [правила](../../../contracts/README.md).
4. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): колонка таблицы так, как её объявляет контракт. Для `orders`, `order_items`, `products` и `sellers` пары для gold строятся из `TABLES`, `airflow/dags/lakehouse/reconcile.py:142` (`GOLD_PAIRS`), поэтому модель gold должна выбирать колонку в том же изменении: для orders это `dbt/models/marts/fct_orders.sql:3` (`select`). Откройте [файл](../../../airflow/dags/lakehouse/reconcile.py).
5. Сама таблица silver: `ALTER TABLE lake.silver.<table> ADD COLUMN`. Это не файл. Это команда, которую утверждает владелец платформы данных, см. [What writes data and who approves](add-column.md#what-writes-data-and-who-approves).
6. Слой dbt: staging и marts, как в [Add a dbt model, metric or gold column](add-dbt-model.md). Обязателен, когда таблица питает gold (см. шаг 6 в разделе «Шаги»); необязателен только для `customers`, `payments` и `reviews`, которых нет в `GOLD_PAIRS`.

Тесты, которые охраняют изменение:

- `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) и `tests/unit/test_contracts.py:153` (`test_evolution_migration_adds_sales_channel`).
- `tests/unit/test_replay_evolution.py:116` (`test_mark_behind_the_clock_applies_once_then_orders_carry_a_channel`): тест части replayer.
- `tests/unit/test_reconcile.py:27` (`test_columns_follow_the_contract`): колонки в `TABLES` следуют контракту.
- `tests/unit/test_reconcile.py:41` (`test_gold_columns_exist_in_the_model`): колонку из `GOLD_PAIRS` должна выбирать модель gold.
- `tests/unit/test_reconcile_postgres.py:46` (`ROWS`): начальные данные задачи CI с Postgres. Она строит `shop` только из верхнего уровня `oltp/migrations` (`tests/unit/test_reconcile_postgres.py:169` (`pending`)) и вставляет колонки из `TABLES` (`tests/unit/test_reconcile_postgres.py:172` (`columns`)). Риск, по чтению кода, не запускалось: колонки из `TABLES`, чья миграция лежит в `evolution/`, нет в этой базе, и задача CI падает. Тест работает только в CI ([CI](../../../OPERATIONS.md#ci)).

Два ограничения теста контракта, оба из `tests/unit/test_contracts.py`. Он читает источник из `oltp/migrations/001_schema.sql` и из папки `evolution/` регулярным выражением, которое знает только `varchar`, `text`, `integer` и `timestamp` (`tests/unit/test_contracts.py:26` (`ADD_COLUMN`)). Колонка из обычного `00N_*.sql` или колонка `numeric` роняет `test_contract_matches_the_source_table`, пока тест этому не научили. Расширить тест значит усилить его. `enum` контракта сравнивается только с ограничениями CHECK из `001_schema.sql` (`tests/unit/test_contracts.py:106` (`source_domains`)); пример миграции добавляет свой CHECK (`oltp/migrations/evolution/003_orders_sales_channel.sql:6` (`constraint`)), поэтому домен в контракте для такой колонки тест не охраняет.

## Шаги { #steps }

У каждого шага есть метка в [Status](add-column.md#status) и в [worked example](add-column.md#worked-example). DAG `silver_upsert`, `dq_checks` и `dbt_build` стоят на паузе с шага 4 до шага 10: `airflow/dags` смонтирован в работающий Airflow (`docker/compose.yaml:571` (`airflow`) для планировщика и `docker/compose.yaml:597` (`airflow`) для обработчика DAG), поэтому правка `TABLES` попадает в `dq_checks` сразу после сохранения, а `dq_checks` сравнивает колонку с silver и с источником.

1. Сначала напишите тест. Для новой колонки в существующей таблице расширьте проверку миграции источника, как это делает `tests/unit/test_contracts.py:153` (`test_evolution_migration_adds_sales_channel`) для `sales_channel`. Запустите его и увидите отказ. Проверка: `uv run pytest tests/unit/test_contracts.py -q` падает на новой колонке. Verified для части источника: такой тест добавил `db3e27f`.
2. Напишите миграцию источника, `oltp/migrations/evolution/003_orders_sales_channel.sql:4` (`sales_channel`): `alter table ... add column`, nullable и без значения по умолчанию, чтобы строки, записанные раньше, остались null. Колонка, которая есть в источнике, но ещё не известна контракту, игнорируется и не считается ошибкой (`contracts/README.md:39` (`ignored`)), поэтому источник может идти первым. Проверка: `uv run pytest tests/unit/test_contracts.py -q`, последняя строка заканчивается на `passed`. Verified для пути evolution коммитом `db3e27f`. Обычная нумерованная миграция существующей таблицы это `Not proven`: ни один коммит её не делает, а ограничения теста контракта см. выше. Проверка на копии: добавьте файл, выполните `make migrate` на копии базы источника и запустите тест.
3. Примените её к источнику. На пути примера replayer применяет файл, когда его виртуальные часы доходят до `REPLAY_SCHEMA_EVOLUTION_AT` (`oltp/replayer/settings.py:40` (`replay_schema_evolution_at`)); `make migrate` эту папку не видит (`tests/unit/test_replay_evolution.py:48` (`test_migration_lives_outside_make_migrate`)). Поэтому задайте переменную и запустите replayer; запуск replayer пишет в источник и тратит бюджет реплея, для него нужно утверждение. Not proven на стенде: миграция 003 там не выполнялась (`OPERATIONS.md:252-253` (`003_orders_sales_channel`)). Проверка на копии: задайте время, которое уже прошло, и прочитайте `applied` в логе replayer.
4. Поставьте `silver_upsert`, `dq_checks` и `dbt_build` на паузу до любой правки контракта, `TABLES` или модели gold: `airflow dags pause <dag_id>` в контейнере планировщика (`OPERATIONS.md:572` (`pause`)), и дождитесь конца выполняющегося `merge`. Причина: с момента, когда образ Spark содержит новый контракт, а в таблице silver такой колонки нет, каждый запуск падает на проверке схемы в `streaming/spark_jobs/silver_upsert.py:206-213` (`actual`); а `dq_checks` выбирает новую колонку из silver и из источника. Пауза требует утверждения владельца платформы данных. Пауза `dq_checks` дольше 30 минут запускает `DqChecksStale` (`observability/prometheus/alerts.yml:114` (`DqChecksStale`)), поэтому держите её короткой и ждите алерт. Проверка: все три DAG в интерфейсе Airflow показаны на паузе. Not proven: пауза как часть изменения колонки нигде не записана.
5. Добавьте свойство в `contracts/silver/<table>.json`. Изменение контракта записывается в `DECISIONS.md` (`contracts/README.md:3` (`DECISIONS.md`)); запись пишется в том же изменении. Проверка: `uv run pytest tests/unit/test_contracts.py -q`; `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) сравнивает контракт с таблицей источника. Not proven: `sales_channel` нет в `contracts/silver/orders.json`, значит ни один коммит не добавляет колонку в контракт. Проверка на копии: добавьте свойство в копию контракта и запустите тест.
6. Добавьте колонку в `TABLES` в `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`) и, для таблицы из `GOLD_PAIRS`, в модель gold в том же изменении, потому что `tests/unit/test_reconcile.py:41` (`test_gold_columns_exist_in_the_model`) падает, пока модель её не выбирает, и сравнение silver с gold в `dq_checks` её требует. Для `orders` это `dbt/models/marts/fct_orders.sql:3` (`select`) вместе с её YAML, по шагам [Add a dbt model, metric or gold column](add-dbt-model.md); `make dbt-build` для неё пишет в `lake.gold`, поэтому порядок такой: контракт, `TABLES`, модель, затем `ALTER TABLE` (шаг 8), затем сборка после того, как колонка в silver появилась. Проверка: `uv run pytest tests/unit/test_reconcile.py -q`; `tests/unit/test_reconcile.py:27` (`test_columns_follow_the_contract`) краснеет, пока контракт и `TABLES` не совпадут. Not proven: ни один пример не правит `TABLES` или модель gold ради новой колонки.
7. Пересоберите образ Spark, потому что контракты копируются в него (`streaming/Dockerfile:36` (`contracts`)). Записанная команда: `docker compose ... --profile core build spark-bronze` (`OPERATIONS.md:777` (`build`), [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)); `make start` тоже пересобирает его (`Makefile:37` (`spark-bronze`)). Not proven: пересборка для изменённого контракта нигде не записана. Проверка на копии: при DAG на паузе остановите планировщик и запустите `make silver`, для него нужно утверждение; он должен упасть с текстом шага 8, пока колонки нет.
8. Добавьте колонку в таблицу silver. Руками это `ALTER TABLE lake.silver.<table> ADD COLUMN <name> <type>` ([contracts/README.md](../../../contracts/README.md)). Движок и имя типа остаются открытыми: контракт говорит типами Spark (`string`, `timestamp_ntz`), `make trino` (`Makefile:86` (`trino`)) говорит типами Trino, а соответствие ни один коммит не записывает. `ensure_table` колонку не добавляет: он поднимает `RuntimeError` с текстом `Align the contract and the table (ALTER TABLE ... ADD COLUMN) first.` в `streaming/spark_jobs/silver_upsert.py:212` (`Align`), когда наборы различаются (`streaming/spark_jobs/silver_upsert.py:208` (`actual`)). `ALTER TABLE` руками запрещён без утверждения владельца платформы данных: не запускайте его, пока утверждение не записано. Not proven: запуск этого ALTER нигде не записан. Проверка на копии: выполните его на копии стенда, затем дождитесь следующего MERGE после нового снимка bronze (без него DAG пропускает MERGE, `airflow/dags/silver_upsert.py:44` (`bronze_has_new_snapshot`)) и прочитайте колонку через `select` в `lake_ro.silver.<table>`, подключившись как в [Connect and query gold](query-gold.md#steps), но без `--user superset`: этот пользователь читает только витрины gold.
9. Пауза держится на шагах 7 и 8: со старым образом и новой колонкой проверка тоже падает на `unexpected` (`streaming/spark_jobs/silver_upsert.py:211` (`unexpected`)), поэтому порядок этих двух шагов не важен, пока все три DAG на паузе.
10. Снимите с паузы `dbt_build` и `dq_checks`, затем `silver_upsert`: `airflow dags unpause <dag_id>`; запустите `dbt_build` один раз вручную, потому что Airflow не ставит в очередь событие Asset для DAG на паузе (шаг 10 руководства «Модель dbt, метрика или колонка gold»). Проверка: следующий запуск каждого заканчивается зелёным. Not proven: не записано.
11. Старые строки. Новые события заполняют колонку, старые строки остаются null (`contracts/README.md:37` (`ALTER`)). Не ждите, что инкрементальный snapshot их заполнит: ключ, для которого в silver уже есть потоковая позиция, snapshot никогда не меняет ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)). Backfill это `UPDATE` в источнике: он идёт через CDC со своей позицией и доходит до silver; он пишет в источник и требует утверждения владельца данных и владельца платформы данных. Колонка, заполненная `DEFAULT` в существующих строках, для таких ключей snapshot не переносит, и тогда `make reconcile` сообщает расхождение (чтение ADR-019, не запускалось). Not proven для колонки. Проверка на копии: сделайте backfill одной строки, запустите merge и прочитайте строку в silver.
12. dbt для таблиц вне `GOLD_PAIRS` и для marts, построенных на новой колонке: шаги [Add a dbt model, metric or gold column](add-dbt-model.md). Not proven: ни один коммит не проводит колонку от источника до gold.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `uv run pytest tests/unit/test_contracts.py tests/unit/test_replay_evolution.py tests/unit/test_reconcile.py -q` | последняя строка заканчивается на `passed` | контракт против источника, evolution replayer, `TABLES` против контракта, колонки gold против модели |
| `make check` `Makefile:157` (`check`) | код выхода 0 | `lint` и unit-тесты; задача с Postgres из `tests/unit/test_reconcile_postgres.py` работает только в CI |
| `make test-spark SPARK_TESTS=test_silver_upsert.py` `Makefile:167` (`test-spark`) | код выхода 0 | `ensure_table` и merge в образе Spark |
| `make verify` `Makefile:62` (`verify`) | `verify ok` ([OPERATIONS](../../../OPERATIONS.md#daily-commands)) | bronze, silver и источник совпадают по строкам, ключам, суммам и значениям |
| `make verify-fast` `Makefile:65` (`verify-fast`) | `verify ok` | то же, только чтение, без merge |

Изменение в `contracts/` доказывает полный `make verify` только после пересборки образа на шаге 7, потому что код и контракты запечены в образ, а MERGE bronze в silver с ними делает только полный запуск; `make verify-fast` этого не делает. Полный verify пишет в silver и отказывает с кодом 2, пока работает `airflow-scheduler` (`scripts/verify.sh:43` (`scheduler`)): сначала остановите планировщик, поставив `silver_upsert` на паузу, для чего нужно утверждение владельца платформы данных ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

| Действие | Куда пишет | Кто утверждает |
|---|---|---|
| Правки файлов вне `airflow/dags`, `make check` | рабочее дерево | никто, кроме ревью |
| Сохранённая правка в `airflow/dags` (`TABLES`) | сразу в работающий Airflow: монтирование живое | владелец платформы данных, при этом `dq_checks` сначала на паузе |
| Сохранённая правка в `dbt/` (`docker/compose.yaml:572` (`dbt`)) | сразу в работающий Airflow: монтирование живое | владелец платформы данных; поставьте `dbt_build` на паузу как на шаге 1 [Add a dbt model, metric or gold column](add-dbt-model.md#steps), снимите паузу и запустите его как на шаге 10 |
| Миграция источника (`make migrate` или файл evolution через replayer) | база источника; replayer тратит бюджет реплея | владелец платформы данных и владелец данных |
| Пауза и снятие паузы `silver_upsert`, `dq_checks` и `dbt_build`, пересборка образа Spark, остановка планировщика | стенд | владелец платформы данных |
| `ALTER TABLE lake.silver.<table> ADD COLUMN` | таблица silver | владелец платформы данных; без него руками запрещено |
| Backfill `UPDATE` в источнике | база источника и поток CDC | владелец данных и владелец платформы данных |
| `make verify` (полный) | silver, если bronze новее | владелец платформы данных |

Изменение контракта это отдельные ворота: `OPERATIONS.md:252-253` (`003_orders_sales_channel`) записывает, что изменение контракта ждёт владельца. Между пересборкой образа с новым контрактом и `ALTER TABLE` каждый запуск `silver_upsert` падает на проверке схемы, поэтому DAG сначала ставят на паузу.

## Откат { #rollback }

1. Сначала решите: оставить колонку в silver или убрать. Проверка схемы падает и на лишней колонке (`streaming/spark_jobs/silver_upsert.py:211` (`unexpected`)), поэтому откатанный контракт при колонке, оставшейся в silver, роняет каждый запуск. Удаление колонки разрушающее действие, для него нужно утверждение владельца платформы данных.
2. Поставьте `silver_upsert`, `dq_checks` и `dbt_build` на паузу.
3. Сделайте `git revert` коммита с контрактом, `TABLES`, моделью gold и тестами и пересоберите образ. Для таблицы из `GOLD_PAIRS` откатите изменение dbt в том же шаге и пересоберите gold по шагам [Add a dbt model, metric or gold column](add-dbt-model.md#rollback).
4. Колонка источника убирается новой миграцией, а не удалением старого файла; старый файл остаётся в записи применённых файлов.
5. Снимите с паузы `dbt_build` и `dq_checks`, затем `silver_upsert`; `dbt_build` запустите один раз вручную.

Not proven: откат колонки нигде не записан. Проверьте его на копии стенда.

## Разобранный пример { #worked-example }

Коммит `db3e27f` добавил в `orders` колонку `sales_channel` посреди реплея. `git show --stat db3e27f` перечисляет 9 файлов:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `oltp/migrations/evolution/003_orders_sales_channel.sql` | новый файл, 7 строк | 2 |
| `oltp/replayer/replay.py` | 41 строка: применить файл в виртуальное время, вставка с каналом | 3 |
| `oltp/replayer/settings.py` | 12 строк: `replay_schema_evolution_at` | 3 |
| `tests/unit/test_contracts.py` | 45 строк, среди них проверка миграции evolution | 1, 2 |
| `tests/unit/test_replay_evolution.py` | новый файл, 157 строк | 1, 3 |
| `tests/unit/test_settings.py`, `oltp/README.md`, `.env.example` и одна заметка планирования | тест настроек и документация | 3 |

Коммит доказывает сторону источника: миграцию, replayer, который применяет её один раз, и тесты. В нём нет изменений контракта, silver и dbt. Что не доказано, как факт из репозитория:

- Шаги 4 и 10 включительно: пауза, свойство контракта, `TABLES` с моделью gold, образ, `ALTER TABLE` и снятие паузы. В `contracts/silver/orders.json` нет `sales_channel`, а `OPERATIONS.md:252-253` (`003_orders_sales_channel`) говорит, что миграция 003 на стенде не выполнялась.
- Шаг 11: старые строки.
- Шаг 12: dbt.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код существует |
| Миграция источника и replayer (шаги 1 до 3, путь evolution) | Verified: их покрывают тесты, образец `db3e27f`; на стенде не запускалось (шаг 3 на стенде: Not proven) |
| Обычная нумерованная миграция, тест контракта для неё, задача Postgres в CI | Not proven: образца нет, проверка дана в шаге |
| Пауза, контракт, `TABLES` с моделью gold, образ, `ALTER TABLE`, снятие паузы (шаги 4 до 10) | Not proven: образца нет, проверка дана в шаге |
| Старые строки, dbt (шаги 11 и 12), откат | Not proven |

Метки определены в [Architecture, Status labels](../architecture/index.md#status-labels). Всё после источника Not proven.
