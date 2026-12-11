# Урок 7. Silver: MERGE по LSN, quarantine, обслуживание

Уровень: продвинутый

Вид: глубокий

Нужно знать: [урок 3](03-cdc.md) (LSN в событии), [урок 5](05-spark-bronze.md) (checkpoint, микропакет, bronze), [урок 6](06-iceberg.md) (снимок, манифест, файлы данных)

Цель: объяснить, как пакет событий из bronze превращается в точное текущее состояние `silver.orders`, почему повтор и опоздавшее событие ничего не портят, почему писатель один и что именно делает обслуживание таблиц и почему его запускают только с согласия владельца.

## Что происходит и почему так

Bronze хранит все события как они пришли, с повторами и в любом порядке (at-least-once). Silver хранит одну актуальную строку на ключ. Между ними работает одно задание Spark, которое Airflow запускает раз в 5 минут:

1. Читает из bronze всё, что появилось после checkpoint, и останавливается (`availableNow`).
2. Для каждой таблицы в пакете разбирает событие по контракту. Что разобрать нельзя, уходит в `silver.quarantine`, а не роняет пакет.
3. Оставляет по ключу одно, самое новое событие: старший LSN. Kafka offset только разрешает ничью между точными дубликатами.
4. Делает `MERGE INTO`: строка меняется только если событие новее того, что уже лежит в silver. Ветки: мягкое удаление, обновление, вставка.

Отсюда конечное состояние: повтор того же пакета, дубликат после падения Connect и опоздавшее событие не меняют silver. Это effectively-once для конечного состояния, а не сквозной exactly-once: доставка остаётся at-least-once, а повтор безвреден, потому что слияние по LSN идемпотентно. Условия: retention Kafka и слот репликации переживают простой читателя, у ключа в источнике один писатель, checkpoint соответствует своей таблице ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Схема

D10 проводит одно изменение заказа от Postgres до `silver.orders`: для этого урока важны заметки у `silver_upsert` и `silver.orders` (порядок по LSN, условие MERGE).

[![D10, последовательность CDC](../diagrams/d10-cdc-sequence/sketch.svg)](../diagrams/d10-cdc-sequence/sketch.svg)

D11 показывает прогон DAG `silver_upsert` и запуск `dbt_build` через Asset. Читайте сверху вниз: проверка нового снимка bronze, задача `merge`, запоминание снимка, событие Asset, затем `dbt_build`.

[![D11, silver и dbt](../diagrams/d11-silver-dbt-run/enterprise.svg)](../diagrams/d11-silver-dbt-run/enterprise.svg)

D21: под каждой таблицей silver лежат снимки, манифесты, файлы данных и файлы удалений; обслуживание работает с ними.

[![D21, таблица Iceberg](../diagrams/d21-iceberg-table/enterprise.svg)](../diagrams/d21-iceberg-table/enterprise.svg)

## Как это устроено вообще

Версии: Iceberg 1.11.0, Spark 3.5.9, Trino 483.

### MERGE INTO и режимы записи

В Spark `MERGE INTO` выражает построчные изменения. Iceberg по умолчанию исполняет его переписыванием файлов данных, в которых есть изменяемые строки, одним коммитом типа `overwrite` ([Iceberg 1.11.0, Spark Writes, MERGE INTO](https://iceberg.apache.org/docs/1.11.0/spark-writes/#merge-into)). Режим записи задают три свойства таблицы: `write.delete.mode`, `write.update.mode`, `write.merge.mode`. Значения: `copy-on-write` или `merge-on-read` (второй только с версии формата 2), по умолчанию у всех `copy-on-write` ([Iceberg 1.11.0, Configuration, Write properties](https://iceberg.apache.org/docs/1.11.0/configuration/#write-properties)).

Спецификация описывает файлы удалений: position delete files помечают строку по файлу данных и позиции, equality delete files по значениям колонок, в версии 3 добавлены deletion vectors; читатель применяет их при сканировании ([Iceberg spec 1.11.0](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md), Delete Formats). Что режим `merge-on-read` пишет именно их, документация 1.11.0 прозой не говорит. Это вывод из двух фактов: таблица свойств допускает `merge-on-read` только с версии 2, а построчные удаления в спецификации тоже появились с версии 2; проект выбрал этот режим ради position deletes ([ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write)). Copy-on-write документация описывает прямо: `A copy-on-write delete of row2 would require erasing this file and preserving row1 in a new file` ([Spark Procedures, Carry-over Rows](https://iceberg.apache.org/docs/1.11.0/spark-procedures/#carry-over-rows)). Что дешевле при записи и при чтении, этот урок берёт из решения проекта, а не из документации (см. следующий раздел).

### Триггер availableNow

`Trigger.AvailableNow` обрабатывает всё, что доступно на момент запуска, включая недообработанные пакеты прошлого запуска, и затем останавливается; пакетов может быть несколько ([Spark 3.5.9, Structured Streaming Guide, Triggers](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#triggers)). Так потоковый код с checkpoint запускается как периодическое задание.

### Частые коммиты и обслуживание

Каждый коммит оставляет файлы, манифесты и снимки, поэтому частая запись требует обслуживания ([Iceberg 1.11.0, Spark Structured Streaming, Tune the rate of commits](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#tune-the-rate-of-commits)). Процедуры Spark ([Iceberg 1.11.0, Spark Procedures](https://iceberg.apache.org/docs/1.11.0/spark-procedures/)):

- `expire_snapshots`: убирает старые снимки и файлы, нужные только им; файлы, на которые ссылается любой оставшийся снимок, не трогает. Предостережение: после неё time travel к убранным снимкам пропадает ([Maintenance, Expire snapshots](https://iceberg.apache.org/docs/1.11.0/maintenance/#expire-snapshots)); `older_than` по умолчанию 5 дней, `retain_last` 1.
- `remove_orphan_files`: удаляет файлы, которых нет ни в одном metadata file; `older_than` по умолчанию 3 дня. Предостережение: при идущей записи недописанные файлы выглядят осиротевшими, таблицу можно повредить ([Maintenance, Delete orphan files](https://iceberg.apache.org/docs/1.11.0/maintenance/#delete-orphan-files)).
- `rewrite_data_files`: склеивает мелкие файлы: меньше метаданных и открытий файлов.
- `rewrite_manifests`: перегруппировывает манифесты для планирования скана.
- `rewrite_position_delete_files`: уплотняет position delete files и убирает висячие удаления, которые ссылаются на уже не живые файлы данных.

Trino 483 добавляет свою границу: минимальный срок `expire_snapshots` и `remove_orphan_files` задаёт каталог, а меньший срок процедура отклоняет; по умолчанию 7 дней ([Trino 483, Iceberg connector](https://trino.io/docs/483/connector/iceberg.html#expire-snapshots)). У настройки есть сессионный аналог `expire_snapshots_min_retention`, поэтому в записываемом каталоге это умолчание, а не защита.

## Как сделано у нас

Один модуль, `streaming/spark_jobs/silver_upsert.py`. Решения записаны в [ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table) и [ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy).

### Последнее событие по ключу

`streaming/spark_jobs/silver_upsert.py:132` (`latest_per_key`) оставляет одну строку на первичный ключ. Порядок: старший LSN, при отсутствии LSN (чтение incremental snapshot, ADR-019) позже Debezium time, затем Kafka offset. Offset нужен только чтобы выбрать одну из двух точных копий, которые Debezium присылает после перезапуска.

### MERGE с условием newer

`streaming/spark_jobs/silver_upsert.py:153` (`merge_sql`) строит слияние. Условие `streaming/spark_jobs/silver_upsert.py:158` (`newer`): `t._last_lsn is null or s._last_lsn > t._last_lsn`. Строка с пустым LSN пришла из чтения snapshot, и любое потоковое событие её заменяет. Равный LSN это повтор: условие строгое, строка не меняется. Три ветки:

- `streaming/spark_jobs/silver_upsert.py:163` (`matched`): событие удаления и `newer`. Меняются только `_is_deleted`, `_last_lsn`, `_updated_at`, остальные значения остаются последними, какие видел silver. Удаление мягкое, фильтрует потребитель.
- `streaming/spark_jobs/silver_upsert.py:165` (`matched`): обновление всей строки при `newer`.
- `streaming/spark_jobs/silver_upsert.py:166` (`insert`): ключа ещё нет, строка вставляется.

Почему нужен `latest_per_key` перед слиянием: Spark MERGE падает, если одной строке цели соответствует несколько строк источника, а при отсутствии совпадений вставляет их все (ADR-021).

### Создание таблиц и раскладка

`streaming/spark_jobs/silver_upsert.py:192` (`ensure_table`) создаёт таблицу silver по контракту, формат версии 2. Если фактическая схема не совпадает с контрактом, задание падает с подсказкой, как исправить; схема сама не сходится. Раскладка (свойства, партиции) сходится сама: недостающие свойства дописываются в существующую таблицу, это только метаданные.

Решение ADR-010: `streaming/spark_jobs/silver_upsert.py:34` (`MERGE_ON_READ`) задаёт `write.merge.mode`, `write.update.mode`, `write.delete.mode` = `merge-on-read` и `write.delete.granularity` = `file`, а `streaming/spark_jobs/silver_upsert.py:43` (`PROPERTIES`) применяет их только к `orders`. Причина в комментарии кода: заказ после вставки несколько раз меняет статус, и MERGE в режиме copy-on-write переписывал бы каждый файл с затронутой строкой; остальные таблицы редко меняют строку дважды и остаются copy-on-write. Измеренная разница записи есть в [evidence](../../../docs/evidence.md#adr-010-merge-on-read-against-copy-on-write). Цена: каждое чтение применяет position deletes, поэтому нужно обслуживание.

### Quarantine

`streaming/spark_jobs/silver_upsert.py:234` (`quarantine`) пишет событие, которое не удалось разобрать по контракту (или у таблицы нет контракта), в `silver.quarantine`. Ключ строки это координаты Kafka: topic, partition, offset. Повторный пакет находит свои события уже на месте и не дублирует их. Значение, которое не подходит колонке, отклоняет всё событие целиком, и ключ сохраняет прежнее состояние до следующего корректного изменения (ADR-021).

### Запуск: availableNow и один писатель

`streaming/spark_jobs/silver_upsert.py:318` (`readStream`) читает bronze как поток Iceberg, `streaming/spark_jobs/silver_upsert.py:325` (`availableNow`) делает запуск конечным: задание обрабатывает всё, что bronze закоммитил после checkpoint, и выходит. Airflow запускает его раз в 5 минут (DAG `silver_upsert`, `max_active_runs=1`).

Слияние идёт в `foreachBatch`: `streaming/spark_jobs/silver_upsert.py:324` (`foreachBatch`). Spark вызывает функцию на каждый микропакет и может вызвать её снова для пакета, коммит которого не записан: `By default, foreachBatch provides only at-least-once write guarantees` ([Spark 3.5.9, ForeachBatch](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#foreachbatch)). Пропуск эпохи из [урока 5](05-spark-bronze.md) работает у потокового приёмника Iceberg, а `MERGE` внутри пакета он не покрывает (ADR-021). Поэтому повтор безвреден только благодаря условию `newer`.

У checkpoint silver один писатель: `OPERATIONS.md:574` (`silver`). Пока `silver_upsert` не на паузе, `make silver` и `make verify` без согласия владельца стенда не запускают: два процесса на одном checkpoint.

### Обслуживание

`streaming/spark_jobs/maintenance.py:31` (`MIN_RETENTION_DAYS`) равен 7, `streaming/spark_jobs/maintenance.py:68` (`check_expire`) отказывает до начала сессии: `expire_snapshots` на bronze запрещён всегда (ADR-021: он ломает потоковое чтение silver, apache/iceberg#18000), на silver и gold срок не меньше 7 дней. Ежедневный DAG: `airflow/dags/iceberg_maintenance.py:36` (`schedule`) запускает `optimize` через Trino, а все шаги Spark (`rewrite_position_deletes`, `expire_silver`, `expire_gold`, `compact_bronze`; строки `airflow/dags/iceberg_maintenance.py:65` (`rewrite_position_deletes`) и `airflow/dags/iceberg_maintenance.py:70` (`expire_silver`)) ждут `{"expire_and_compact": true}` в конфигурации запуска. Задачи silver делят пул `lake_writers` со слиянием: два коммита в одну таблицу одновременно, проигравший падает (ADR-010). Политика целиком (какой слой, как часто, на какой срок) в таблице ADR-025.

## Что будет, если

### Пришёл дубликат после жёсткой остановки Connect

Сценарий 2b: после `docker kill` Connect отправляет заново всё, что выдал после последнего сохранённого offset. Повтор имеет тот же LSN и новый Kafka offset ([failure scenarios, 2b](../../../docs/failure-scenarios.md#2b-kafka-connect-killed)). В bronze обе копии остаются (at-least-once). В silver внутри пакета `latest_per_key` оставляет одну, а между пакетами `newer` строгий, равный LSN строку не трогает. Тесты: `tests/unit/test_silver_upsert.py:154` (`test_exact_duplicates_collapse_to_one_row`) и `tests/unit/test_silver_upsert.py:321` (`test_replaying_a_batch_changes_nothing`).

### Пришло событие старше уже применённого

Старший LSN уже в таблице, событие с меньшим LSN не проходит `newer`, строка не откатывается: `tests/unit/test_silver_upsert.py:361` (`test_late_event_does_not_roll_a_row_back`). Граница честности из ADR-021: LSN это начало записи в WAL, а не позиция коммита. С одним писателем на ключ порядок верен. При конкурентных писателях повторная вставка ключа, который другая транзакция только что удалила, может закоммититься позже с меньшим LSN, и условие оставит строку удалённой. Верный порядок дал бы `source.sequence`, который bronze хранит с ADR-022, но silver его не использует.

### Запущено два писателя silver

Два процесса на одном checkpoint запрещены. `make silver` сам отказывается, пока работает scheduler Airflow (`Makefile:96-102` (`airflow-scheduler`)) или есть контейнер `lakehouse-silver-merge`. Признак на практике: ошибка `409` или `name "/lakehouse-silver-merge" is already in use` в логе задачи `merge` ([runbook airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md), шаг 3). Слияние вне расписания: `airflow dags trigger silver_upsert` в контейнере scheduler ([runbook freshness](../../../docs/runbooks/freshness.md), шаг 7). `make silver` руками запускают только при остановленном scheduler и DAG на паузе: цель сама проверяет только scheduler и контейнер (`Makefile:96-102` (`airflow-scheduler`)), паузу DAG держит человек. То и другое пишет в silver: только с отдельного «ок» владельца стенда.

### Expire или orphans без согласия

Обе процедуры удаляют файлы и в списке blast radius ([OPERATIONS](../../../OPERATIONS.md), раздел Maintenance). Код сам отказывает на запрещённых входах: `tests/unit/test_maintenance.py:91` (`test_expire_snapshots_of_bronze_is_refused_for_any_age`) и `tests/unit/test_maintenance.py:98` (`test_expire_snapshots_younger_than_a_week_is_refused_for_silver_and_gold`). Если всё-таки разрешённый expire выполнен, time travel глубже срока исчезает по замыслу ADR-025. Красную задачу обслуживания руками не чинят ([runbook airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md), шаг 6).

## Команды на чтение

Запросы в Trino идут через каталог `lake_ro`: те же таблицы, но коннектор только читает (`docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`)). `make trino` не используйте: он открывает записываемый каталог `lake`, где процедуры обслуживания проходят при любых правилах и удаляют файлы ([Подключиться и читать gold](../guides/query-gold.md#which-catalog)). Пользователь `superset` не подходит: ему открыт только gold. Команда из корня репозитория, `<select>` подставьте из блоков ниже:

```
docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --output-format ALIGNED --execute '<select>'
```

Вывод впервые снят 04.12.2026 около 17:04 UTC и перепроверен только чтением (время в каждом блоке); он устаревает. Состояние silver (`select _is_deleted, count(*) from silver.orders group by 1`):

```
04.12.2026 17:27 UTC
 _is_deleted | _col1
-------------+-------
 false       | 96358
(1 row)
```

Quarantine (`select source_table, reason, count(*) from silver.quarantine group by 1, 2`):

```
04.12.2026 17:27 UTC
 source_table |      reason       | _col2
--------------+-------------------+-------
 orders       | unparsed_envelope |     4
(1 row)
```

Режимы записи `orders` (`select key, value from silver."orders$properties" where key like 'write.%.mode' order by key`; в шаблоне выше одинарные кавычки литерала пишутся как `'"'"'write.%.mode'"'"'`, как в уроке 5):

```
04.12.2026 17:30 UTC
        key        |     value
-------------------+---------------
 write.delete.mode | merge-on-read
 write.merge.mode  | merge-on-read
 write.update.mode | merge-on-read
(3 rows)
```

Тот же запрос к `silver."customers$properties"` в 17:30 UTC вернул `(0 rows)`: режимов нет, действует умолчание Iceberg.

Сверка источника и silver (`make reconcile`, только чтение), строка `orders`:

```
04.12.2026 17:29 UTC
$ make reconcile | grep '^orders'
orders       postgres    96358  silver    96358  rows ok   keys ok   sums -  values ok
```

Какие DAG на паузе (`docker compose --env-file .env -f docker/compose.yaml exec -T airflow-scheduler airflow dags list`):

```
04.12.2026 17:29 UTC
dag_id              | fileloc                                  | owners  | is_paused | ...
iceberg_maintenance | /opt/airflow/dags/iceberg_maintenance.py | airflow | False     | ...
iceberg_orphans     | /opt/airflow/dags/iceberg_orphans.py     | airflow | True      | ...
silver_upsert       | /opt/airflow/dags/silver_upsert.py       | airflow | False     | ...
```

Ежедневный DAG не на паузе, но его шаги Spark без `{"expire_and_compact": true}` пропускаются; `iceberg_orphans` на паузе.

## Упражнение с записью

Только описание. Ничего не запускайте без согласия владельца стенда.

### `make silver`

Что делает: слияние всего, что bronze закоммитил после checkpoint, в silver, затем выход (`Makefile:95` (`silver`)); отказывает, если scheduler Airflow работает или есть контейнер `lakehouse-silver-merge` в любом статусе. Что пишет: снимки в таблицы silver, строки в `silver.quarantine`, состояние в checkpoint `silver_upsert`. Как убрать за собой: убирать нечего, слияние идемпотентно; контейнер-остаток после убитого слияния удаляет только владелец. Порядок вне расписания описан в «Запущено два писателя». Класс C: запуск по отдельному «ок» владельца стенда.

### Обслуживание: `maintenance expire|orphans|rewrite-*`

Что делает: Spark-задание `maintenance` (ADR-025) вызывает `expire_snapshots`, `remove_orphan_files`, `rewrite_data_files`, `rewrite_position_delete_files`. Что пишет: новые снимки (`rewrite_*`) и удаляет файлы (`expire`, `orphans`). `orphans` по умолчанию dry run, настоящее удаление только с `--no-dry-run`. Как убрать за собой: никак, удалённые снимки и файлы не вернуть; поэтому запуск только с явным согласием владельца стенда, когда DAG `iceberg_maintenance` и `iceberg_orphans` не пересекаются с `silver_upsert`. Предварительно проверьте срок: меньше 7 дней код откажет.

## Самопроверка

1. Перед выполнением запроса к `silver."orders$properties"` предскажите, есть ли в выводе ключи `write.merge.mode`, `write.update.mode`, `write.delete.mode`. Затем проверьте вывод. То же для `customers$properties`.
2. Предскажите, что `make reconcile` покажет для `orders`: совпадают ли строки и значения между Postgres и silver. Сверьте с выводом и с [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once).
3. Предскажите, какие из DAG `iceberg_*` стоят на паузе, затем сверьте с `airflow dags list`.

## Вопросы

1. Почему слияние идёт в `foreachBatch`, а не в потоковом приёмнике, и чего это стоит? Ответ начните с условия `newer` и абзаца про `foreachBatch` выше. Вопрос 7 в [interview notes](../../../docs/interview-notes.md#spark-structured-streaming).
2. Copy-on-write или merge-on-read, и почему merge-on-read только у `silver.orders`? Вопрос 12 в [interview notes](../../../docs/interview-notes.md#iceberg).
3. Является ли конвейер exactly-once? Вопрос 15 в [interview notes](../../../docs/interview-notes.md#idempotency-and-exactly-once).
4. Почему в условии `newer` сравнение строгое и что произойдёт, если сделать его нестрогим?
5. Что именно ломается, если запустить `expire_snapshots` на bronze, и где в коде это запрещено?

## Ссылки

- [Урок 5. Spark Structured Streaming и bronze](05-spark-bronze.md)
- [Урок 6. Iceberg изнутри](06-iceberg.md)
- [Урок 10. Отказ и восстановление, сценарий 2b](10-failure.md)
- [Глоссарий](../start/glossary.md)
- [Руководства](../guides/index.md)
- [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [OPERATIONS](../../../OPERATIONS.md)
- [DECISIONS: ADR-010, ADR-021, ADR-025](../../../DECISIONS.md)
- [Сценарии отказов](../../../docs/failure-scenarios.md)
- [runbook freshness](../../../docs/runbooks/freshness.md)
- [runbook airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md)
