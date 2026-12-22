# Процесс изменений { #change-process }

## Когда применять { #when-to-use }

У вас есть идея изменения в этом репозитории (колонка, модель, DAG, алерт, проверка, документ), и вы хотите знать, в каком порядке она становится принятым изменением: что прочитать, какие проверки запускать и когда, нужна ли запись о решении и кто должен сказать «да» до того, как что-то запишет данные. Читайте это руководство первым, если ещё не меняли репозиторий. Руководства по конкретным изменениям (например, [Добавить модель dbt, метрику или колонку gold](add-dbt-model.md)) ссылаются сюда и не повторяют порядок.

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: базовый. Чтобы следовать порядку, знать Spark или Airflow не нужно; что нужно для каждого вида изменений, сказано в отдельных руководствах.

Прочитайте сначала:

- [Что это за платформа и для кого](../start/what-is-this.md) и [Архитектура за 5 минут](../start/architecture-in-5-minutes.md): какие слои может затронуть изменение.
- [Качество](../architecture/quality.md): что смотрят проверки и где они запускаются.
- [Архитектура, Метки статуса](../architecture/index.md#status-labels): четыре метки, которые стоят в каждом руководстве.
- [Маршруты по ролям](../roles/index.md): какое руководство подходит вашей роли.

## Файлы в порядке правки { #files-in-edit-order }

Изменение затрагивает файлы одних и тех же видов в одном и том же порядке, на каком бы слое оно ни было.

1. Код или конфигурация, ради которых делается изменение. Выберите руководство в разделе [Руководства](index.md); первый файл этого руководства и есть место старта.
2. Тест, который фиксирует изменение, в `tests/unit/`. Юнит-тесты запускает `make test` в `Makefile:154` (`test`). Откройте [Makefile](../../../Makefile).
3. `DECISIONS.md:3` (`decision`): новая запись, только если изменение это решение, которое кто-то может оспорить (шаг 3 ниже). Откройте [файл](../../../DECISIONS.md).
4. Документы, в которых записан изменённый факт: `README.md:144` (`Quality`) и [OPERATIONS](../../../OPERATIONS.md), когда меняется число, команда или процедура. Откройте [README](../../../README.md).
5. Описание CI `.github/workflows/ci.yml:160` (`minio-images`), только если изменение добавляет проверку, которая должна идти на каждом pull request; таблица задач лежит в [OPERATIONS, CI](../../../OPERATIONS.md#ci). Откройте [описание CI](../../../.github/workflows/ci.yml).

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](change-process.md#status) и в [разобранном примере](change-process.md#worked-example).

1. Назовите слой, который меняете: источник, bronze, silver, gold, оркестрация, наблюдаемость или документы. Проверка: вы можете указать одно руководство в разделе [Руководства](index.md). Если ни одно не подходит, изменение сначала решение: переходите к шагу 3.
2. Прочитайте инварианты данных в разделе [Инварианты данных, которые изменение обязано сохранить](change-process.md#data-invariants-a-change-must-keep). Проверка: вы можете сказать, какой из пяти ваше изменение может нарушить. Not proven: список это подсказка для чтения, ни один тест не проверяет, что вы его прочитали. Проверьте на копии: назовите инвариант прошлого коммита, например смену отпечатка в [разобранном примере](change-process.md#worked-example).
3. Решите, нужна ли запись о решении. `DECISIONS.md:3` (`decision`) говорит «One entry per decision that someone might question». Пишите её, когда изменение выбирает между вариантами, которые остаются разумными (инструмент, устройство таблицы, гарантия, принятый риск), меняет то, что сказано в прежней записи, или что-то отключает. Не пишите её для исправления или переименования. Изменение контракта требует её всегда: `contracts/README.md:3` (`contract`) говорит «Changing one is a contract change: record it in `DECISIONS.md`». Проверка: в новой записи пять частей: `DECISIONS.md:457` (`Status`), `DECISIONS.md:460` (`Context`), `DECISIONS.md:465` (`Decision`), `DECISIONS.md:474` (`Alternatives`) и `DECISIONS.md:478` (`Consequences`), строка в таблице вверху и, если запись заменяет часть старой, пометка в строке старой записи (см. `DECISIONS.md:455` (`ADR-026`)).
4. Пишите изменение и его тест вместе, в одном коммите, как сделали `6e114af` и `8164afe`. Писать тест первым и видеть, как он падает, это рекомендация руководства, а не правило, которое проверяет репозиторий. Проверка: `uv run pytest tests/unit/<file> -q` проходит с изменением и падает без него. Not proven: git хранит один коммит, поэтому порядок внутри него по истории не прочитать. Проверьте на копии: уберите код через stash и запустите тест.
5. Запустите `make lint`, затем `make check` (`make lint` и `make test`). Они запускают не всё, что запускает CI: `dbt parse` и gitleaks не входят в `make check` (они идут в CI; `make dbt-parse` запускает dbt parse локально), а задачи Spark, DAG и алертов имеют свои цели ([OPERATIONS, CI](../../../OPERATIONS.md#ci), `OPERATIONS.md:871` (`locally`)). `make hooks` (`Makefile:16` (`hooks`)) ставит pre-commit-хуки в `.git`, среди них gitleaks (`.pre-commit-config.yaml:30` (`gitleaks`)), поэтому поиск секретов идёт и перед коммитом. Запустите цель слоя, который меняли: `make dbt-parse` (`Makefile:205` (`dbt-parse`)), `make dags-check` (`Makefile:175` (`dags-check`)), `make alerts-test` (`Makefile:150` (`alerts-test`)) или `make test-spark` (`Makefile:167` (`test-spark`)). Проверка: код выхода 0 у каждой. Зелёный `make check` при красном прогоне CI возможен.
6. Если изменение затрагивает `streaming/` или `contracts/`, пересоберите образ Spark, затем запустите полный `make verify`. Полный запуск вызывает `make silver` (`scripts/chaos/lib.sh:124` (`run_silver`)), а тот запускает `spark-silver` (`Makefile:113` (`spark-silver`)) на локальном образе `lakehouse/spark:dev`, тег которого compose никогда не скачивает (`docker/compose.yaml:400` (`pull_policy`)); задания и контракты скопированы в этот образ (`streaming/Dockerfile:33` (`spark_jobs`), `streaming/Dockerfile:36` (`contracts`)). Без пересборки `verify ok` ничего не говорит об изменении. Полный прогон проверяет только MERGE silver и контракты: изменение bronze требует пересоздать долгоживущий контейнер `spark-bronze` (`make start`, `Makefile:37` (`spark-bronze`)), это действие на стенде с согласия владельца платформы данных, а `orders_per_minute` и задачи обслуживания держат только `make test-spark` и CI. Пересборка: `docker compose --env-file .env -f docker/compose.yaml --profile core build spark-bronze` (`OPERATIONS.md:808` (`build`)). Работающий `silver_upsert` подхватывает новый образ сразу, поэтому сначала поставьте его на паузу, с согласием владельца платформы данных, как в руководстве [Добавить таблицу источника до silver](add-source-table.md) и [Добавить или изменить колонку](add-column.md). `make verify-fast` пропускает MERGE (`scripts/verify.sh:15` (`merge`), `scripts/verify.sh:65` (`full`)) и достаточен только для изменения, которое не меняет то, что пишет MERGE. Полный запуск пишет в silver; см. [Что пишет данные и кто согласует](change-process.md#what-writes-data-and-who-approves). Проверка: последняя строка `verify ok`. Если `make verify` отказывается, потому что работает планировщик Airflow, не обходите отказ: остановка планировщика это действие на стенде, см. [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow).
7. Правки в `airflow/dags/` и `dbt/` доходят до работающего стенда: оба каталога смонтированы в Airflow (`docker/compose.yaml:571` (`dags`), `docker/compose.yaml:572` (`dbt`)), и следующий `dbt_build` собирает `lake.gold` из изменённой модели. Сначала поставьте DAG на паузу, как в руководстве [Добавить DAG или задачу](add-dag.md#steps) и [Добавить модель dbt, метрику или колонку gold](add-dbt-model.md#steps). Проверка: в интерфейсе Airflow DAG показан как приостановленный. Not proven: ни один коммит не фиксирует паузу. Проверьте на копии стенда.
8. Обновите документы, в которых записан изменённый факт, в том же коммите. `tests/unit/test_docs_hygiene.py:218` (`test_relative_links_and_anchors_resolve`) падает на битой относительной ссылке или якоре, а `tests/unit/test_docs_hygiene.py:165` (`test_no_long_dash_in_tracked_text`) на длинном тире. Проверка: `make check` проходит (он запускает оба теста).
9. Откройте pull request. CI запускает задачи из [OPERATIONS, CI](../../../OPERATIONS.md#ci) на каждом pull request и каждом push в main. Проверка: все задачи зелёные. Not proven: для этого руководства pull request не открывали, и для `6e114af` нет записи о прогоне CI. Проверьте на форке: запушьте ветку с тривиальной правкой документа.

### Инварианты данных, которые изменение обязано сохранить { #data-invariants-a-change-must-keep }

Сохраните эти пять. Изменение, которое нарушает один из них, требует записи о решении и согласия владельца платформы данных.

| Инвариант | Где записан | Что проверяет |
|---|---|---|
| Повторный запуск ничего не меняет: повторный батч, MERGE или сборка дают тот же результат | `ARCHITECTURE.md:89` (`Re-running`) | `tests/unit/test_silver_upsert.py:321` (`test_replaying_a_batch_changes_nothing`); [Architecture, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once) |
| Silver равен источнику по всем семи таблицам: число строк, набор первичных ключей, суммы decimal, отпечаток каждой колонки | `OPERATIONS.md:108` (`seven`), `Makefile:68` (`reconcile`) | `make reconcile`, внутри `make verify` в `scripts/verify.sh:69` (`reconcile`); тест `tests/unit/test_reconcile_sql.py:159` (`test_contracts_directory_of_the_repo_is_the_seven_tables_reconcile_knows`) фиксирует семь |
| Деньги это decimal, никогда не float: колонка `numeric(p, s)` приходит как `decimal(p,s)` | `contracts/README.md:29` (`decimal`) | тесты контрактов в `tests/unit/test_contracts.py`; сверка суммирует каждую колонку decimal |
| Удаления мягкие: `_is_deleted = true` оставляет строку, фильтрует потребитель | `ARCHITECTURE.md:88` (`soft`), `DECISIONS.md:17` (`Soft`) | `tests/unit/test_silver_upsert.py` (тесты MERGE); dbt фильтрует флаг |
| Даты в витринах берутся из `order_purchase_timestamp`, а не из времени обработки `_updated_at` | `dbt/models/docs.md:5` (`purchase`) | блок документации и код модели; отдельного теста здесь не названо, `Not proven` |

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает | Нужен ли стенд |
|---|---|---|---|
| `make lint` | код выхода 0; последняя строка не записана, `Not proven` | стиль и типы: ruff, mypy, yamllint, sqlfluff, `compose config`, синтаксис shell. Цель: `Makefile:138` (`lint`) | нужны docker и `.env`, работающий стенд не нужен |
| `make test` | код выхода 0; итог pytest не записан, `Not proven`; тесты Spark пропускаются без Java 17 | юнит-тесты всего репозитория, среди них `tests/unit/test_docs_hygiene.py` (ссылки, якоря и длинные тире отслеживаемого Markdown, страницы справочника тоже). Цель: `Makefile:154` (`test`) | нет |
| `make check` | код выхода 0; последняя строка не записана, `Not proven` | `lint` и `test`; не `dbt parse`, gitleaks, `dags-check`, `alerts-test` и не `test-spark`. Цель: `Makefile:157` (`check`) | нужны docker и `.env` |
| `make verify-fast` | `verify ok` | bronze не брал ни один offset Kafka дважды и пропусков нет, а silver равен Postgres по семи таблицам; только чтение, в озеро ничего не пишет. Цель: `Makefile:65` (`verify-fast`) | да |
| `make verify` | `verify ok` | то же после одного MERGE в silver; пишет в silver. Цель: `Makefile:62` (`verify`) | да |
| `make reconcile` | код выхода 0 | Postgres против silver по семи таблицам, та часть `verify`, что сравнивает значения. Цель: `Makefile:68` (`reconcile`) | да |
| CI, [OPERATIONS, CI](../../../OPERATIONS.md#ci) | все задачи зелёные | lint и юнит-тесты на чистом раннере, плюс задачи образов, алертов и Spark | нет |

Что доказывает каждая, одной строкой: `make check` доказывает, что код и тесты согласны; `make verify-fast` доказывает, что стенд хранит те данные, которые сейчас хранит источник; `make verify` доказывает то же после MERGE, но только с пересобранным образом Spark (шаг 6). Ни одна из целей `verify` не доказывает, что изменение верно, только что оно не нарушило инварианты на данных стенда. Текст `verify` лежит в [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) и в `README.md:144` (`Quality`).

`make verify` отказывается (код выхода 2), пока работает планировщик Airflow или пока на порту 8000 отвечает replayer ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) и `scripts/verify.sh:7` (`verify`)); не обходите отказ.

### Где проверять: копия стенда { #where-to-check-a-copy-of-the-stand }

Во многих шагах сказано «проверьте на копии». Копия стенда это чистый клон репозитория на другой машине или ВМ. Это не второй стенд рядом с работающим, и данных работающего стенда в ней нет.

- Путь: клон, `make secrets`, в `.env` значение `REPLAY_DATA=sample` (`README.md:90` (`REPLAY_DATA`)), `make bootstrap`; хосту нужны 12 GB памяти и 20 GB диска (`README.md:84` (`12 GB`)). Тем же путём идёт CI (`.github/workflows/smoke.yml:43` (`configuration`), `.github/workflows/smoke.yml:51` (`bootstrap`)). Свой патч переносите обычным git. Measured: прогоны smoke с датами лежат в [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke); путь на вашей машине Not proven.
- Workflow smoke это узкая копия. Он запускает `make bootstrap` и два круга `make replay-burst` и `make verify` на выборке (`.github/workflows/smoke.yml:56` (`replay-burst`)), на той ветке, на которой вы его запустили (`workflow_dispatch`, `.github/workflows/smoke.yml:8` (`workflow_dispatch`)), поэтому ветку сначала отправьте. Шаг руками, например `ALTER` или паузу DAG, в нём не выполнить.
- Чего нет: второго стенда на том же хосте рядом с работающим. Номера портов зашиты в `docker/compose.yaml:74` (`BIND_IP`), меняется только адрес. У контейнера merge одно имя на весь хост, `airflow/dags/silver_upsert.py:54` (`lakehouse-silver-merge`), и второй стек на нём столкнётся (`OPERATIONS.md:627` (`global`)). Теги образов `lakehouse/*` (`:dev`, а также `lakehouse/superset:6.1.0` и `lakehouse/minio:<release>`) общие, поэтому сборка клона заменит образ работающего стенда (`docker/compose.yaml:275` (`lakehouse/spark:dev`), `docker/compose.yaml:760` (`lakehouse/superset:6.1.0`)). Копии данных работающего стенда (клона его томов) в репозитории тоже нет: копия работает на выборке.
- Поэтому «проверьте на копии» значит проверку на таком чистом стенде. Если его нет, шаг остаётся Not proven. На работающем стенде его выполняйте только с согласия владельца платформы данных.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Правки тестов и документов ничего не пишут на стенд, как и `make lint`, `make test`, `make check` и `make verify-fast`. Пересборка образа Spark это действие на стенде: работающий `silver_upsert` и DAG обслуживания сразу берут новый образ (шаг 6). Правки в `airflow/dags/` и `dbt/` другое дело: они смонтированы в работающий Airflow (`docker/compose.yaml:571` (`dags`), `docker/compose.yaml:572` (`dbt`), `docker/compose.yaml:597` (`dags`)), поэтому сохранённая правка сразу действует; см. шаг 7.
- Согласуют две роли. Владелец платформы данных согласует всё, что делается со стендом и с данными: записи в источник, bronze, silver и gold, смену настроек источника, паузу DAG и любую разрушающую операцию. Одно исключение: дежурный может сам снять паузу `dq_checks`, если пауза не нужна идущей работе (хаос-сценарий, правка DAG); сначала спросите того, кто её поставил. `dq_checks` не пишет в таблицы: он читает bronze, silver, gold и Postgres, хранит свои счётчики в Variables Airflow и шлёт метрики (`airflow/dags/dq_checks.py:16` (`statsd`), `airflow/dags/dq_checks.py:66` (`Variable.set`)). Владелец данных согласует, что данные и метрики значат: изменённое определение метрики, колонку с новым смыслом. Остальные руководства используют эти два названия.
- Записи в silver: полный `make verify` (один MERGE в silver) и `make silver`. Записи в `lake.gold`: `make dbt-build` и запуск `dbt_build` на изменённой модели. Записи в источник: `make migrate` (`Makefile:22` (`migrate`)), `make replay-load` (`Makefile:25` (`replay-load`)), `make replay-start` (`Makefile:28` (`replay-start`)), `make replay-live` (`Makefile:77` (`replay-live`)), `make replay-burst` и `make cdc-snapshot` (`Makefile:115` (`cdc-snapshot`)); см. [Добавить таблицу источника до silver](add-source-table.md) и [Добавить или изменить колонку](add-column.md).
- Настройки базы-источника или коннектора и изменение контракта, которое добавляет колонку, это изменения источника данных. [OPERATIONS](../../../OPERATIONS.md) называет изменение контракта воротами владельца (`OPERATIONS.md:254` (`gate`)).
- Разрушающие операции каждый раз требуют явного «да»: `make nuke` (`OPERATIONS.md:141` (`nuke`)), `make replay-reset` (`Makefile:31` (`replay-reset`)), снятие защиты с таблицы (`OPERATIONS.md:423` (`owner`)), сброс checkpoint (`OPERATIONS.md:785` (`Reset`)), ручное исправление удаления в карантине (`OPERATIONS.md:248` (`approves`)). Удаление таблицы в Lakekeeper удаляет её файлы; см. [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog).
- Открытие pull request ничего не пишет на стенд. Кто его сливает, в файлах репозитория, которые читает это руководство, не записано. Not proven: спросите владельца платформы данных, прежде чем вливать первый pull request.

## Откат { #rollback }

1. Изменение, которое не дошло до стенда: сделайте `git revert` коммита. CI и `make check` снова пройдут на откате.
2. Изменение, которое дошло до silver или gold: откатите код, затем верните данные по руководству этого слоя; gold пересобирается из silver через dbt, см. [Добавить модель dbt, метрику или колонку gold, Откат](add-dbt-model.md#rollback).
3. Запись о решении не удаляют. Напишите новую запись, которая её заменяет, и пометьте старую строку, как ADR-026 сделала для источника образа из ADR-004 (`DECISIONS.md:455` (`ADR-026`)).

Not proven: ни один откат изменения, дошедшего до silver, не записан. Проверьте на копии стенда.

## Разобранный пример { #worked-example }

Коммит `6e114af` заменил образы MinIO и `mc` на образы, собранные из закреплённого исходника (ADR-026). Это изменение с тестами, задачей CI, записью о решении и документами. `git show --stat 6e114af` перечисляет 10 файлов:

| Файл | Изменение | Место в руководстве |
|---|---|---|
| `docker/minio/Dockerfile` | новый, 72 строки: сборка | шаг 1 |
| `docker/compose.yaml` | 20 строк: `build:` вместо `image:` | шаг 1 |
| `tests/unit/test_minio_image.py` | новый, 144 строки, например `tests/unit/test_minio_image.py:36` (`test_minio_and_mc_are_built_from_the_dockerfile_not_pulled`) | шаг 4 |
| `tests/unit/test_workflows.py` | 27 строк, `tests/unit/test_workflows.py:148` (`test_the_minio_images_are_built_through_the_layer_cache_in_ci`) | шаг 4 |
| `scripts/check-minio-images.sh` | новый, 102 строки: проверка, которую запускает задача CI | порядок правки, пункт 5 |
| `.github/workflows/ci.yml` | 29 строк: задача `minio-images` | порядок правки, пункт 5 |
| `.github/workflows/smoke.yml` | 6 строк | порядок правки, пункт 5 |
| `DECISIONS.md` | 70 строк: запись `DECISIONS.md:455` (`ADR-026`) с пятью частями, строка таблицы, пометка у ADR-004 | шаг 3 |
| `OPERATIONS.md`, `README.md` | 42 и 18 строк: процедура и факты о CI | шаг 8 |

Коммит показывает шаги 1, 3 и 8 и файлы из порядка правки: код, запись с пятью частями, тесты, задача CI и документы попали в один коммит, и тесты шага 4 лежат в нём. Второй коммит показывает изменение инварианта: `8164afe` заставил `make reconcile` и `make verify` сравнивать отпечаток каждой колонки, с `tests/unit/test_reconcile_sql.py:137` (`test_table_the_fingerprint_does_not_know_fails_loudly`) и `tests/unit/test_reconcile_shell.py:83` (`test_changed_value_under_equal_counts_and_keys_is_a_difference`), правкой формулировки в `DECISIONS.md` и соответствующими строками в `OPERATIONS.md`, `README.md` и `docs/evidence.md`.

Ни один из двух коммитов не доказывает:

- шаг 5 и целевые проверки шага 5: вывод не записан. Not proven.
- шаги 6 и 7, живой `verify` и паузу: в коммитах нет их вывода. Датированные прогоны лежат в [evidence](../../../docs/evidence.md).
- шаг 9: для `6e114af` нет записи о прогоне CI. Not proven.
- порядок «тест первым» из шага 4 и согласования: коммит не записывает ни то, ни другое.
- изменение, которому нужна новая запись, потому что оно нарушает инвариант: ни один из коммитов таким не был.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы, команды и якоря строк | Implemented: код есть |
| Шаги 1, 3 и 8 и файлы `6e114af` | Verified для тестов, которые несёт образец (`test_minio_image.py`, `test_workflows.py`), и для ссылок и длинных тире в документах (`test_docs_hygiene.py`); `DECISIONS.md` ни один тест не читает, поэтому сама запись только Implemented |
| `make verify` и `make verify-fast` | Measured по датированным прогонам в [evidence](../../../docs/evidence.md); для этого руководства не запускались |
| Шаги 2, 4 (порядок), 5, 6, 7, 9, откат данных и правила согласования | Not proven: нет записанного вывода или образца, проверка дана в шаге |

Руководство Implemented в части порядка изменений, Verified в части тестов и проверок документов, названных выше, и Not proven в части живых проверок и согласований. Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
