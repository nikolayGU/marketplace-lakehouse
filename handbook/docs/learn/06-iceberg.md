# Урок 6. Iceberg изнутри

Уровень: продвинутый

Вид: глубокий

Нужно знать: [урок 5](05-spark-bronze.md), [глоссарий](../start/glossary.md)

Цель: объяснить, как строка заказа из файла Parquet в MinIO находится через каталог, из чего состоит таблица Iceberg, чем коммит отличается от записи файла и почему в проекте любой `DROP TABLE` на Lakekeeper под запретом.

## Что происходит и почему так

Заказ, который прошёл через bronze и silver, лежит в таблице `silver.orders`. Физически это строка в файле Parquet в бакете MinIO. Ни Spark, ни Trino не ищут этот файл по папкам. Они спрашивают каталог: «где метаданные таблицы `silver.orders`?». Каталог отвечает путём к текущему файлу метаданных и отдаёт сами метаданные. Дальше движок идёт по цепочке файлов: метаданные, снимок, список манифестов, манифесты, файлы данных. Строка заказа найдена.

Из такого устройства следует всё остальное. Коммит это запись новых файлов и замена одного указателя. Читатель, который уже получил путь, дочитывает свою версию таблицы до конца. Два писателя не ждут друг друга, а спорят за указатель. Файлы лежат в хранилище отдельно от каталога, поэтому опасна чистка, которая смотрит на файлы, а не на метаданные: файл идущего коммита ещё не попал в метаданные и выглядит лишним (см. «Что будет, если»).

## Схема

[![D21, таблица Iceberg изнутри: указатель каталога, metadata.json, снимки, списки манифестов, манифесты, файлы данных и удалений в MinIO](../diagrams/d21-iceberg-table/enterprise.svg)](../diagrams/d21-iceberg-table/enterprise.svg)

Читайте сверху вниз. Spark и Trino идут в Lakekeeper (REST-каталог) и получают путь к текущему `metadata.json`: это пунктирная оранжевая стрелка, главное, что даёт каталог, то есть какой файл метаданных сейчас текущий. Всё остальное лежит в MinIO под одним префиксом таблицы. В `metadata.json` перечислены снимки, у каждого снимка есть свой список манифестов, а манифест перечисляет файлы. Манифест A на схеме общий для двух снимков: новый снимок не переписывает то, что не изменилось. Красный блок, файлы позиционных удалений, бывают только у `orders` (режим merge-on-read); в текущем снимке их может не быть, см. «Самопроверку». Число снимков, манифестов и файлов на схеме условное, настоящие числа смотрите в метатаблицах ниже. Источники каждой подписи: [facts.md](../diagrams/d21-iceberg-table/facts.md).

## Как это устроено вообще

Версии: спецификация и библиотека Iceberg 1.11.0 (таблицы проекта в формате v2), Lakekeeper 0.13.x, Trino 483. Ссылка на сайт `iceberg.apache.org/spec/` ведёт на последнюю версию, поэтому ниже ссылки на спецификацию закреплены тегом `apache-iceberg-1.11.0`.

### Цепочка метаданных

Iceberg ведёт учёт отдельных файлов, а не папок. Состояние таблицы хранится в файлах метаданных. В файле метаданных записаны схема таблицы, партиционирование, свойства и снимки (snapshot): снимок это состояние таблицы в какой-то момент. Файлы данных снимка перечислены в манифестах, а манифесты снимка собраны в отдельный файл, список манифестов (manifest list). Манифесты переиспользуются между снимками, чтобы не переписывать медленно меняющиеся метаданные. См. [Overview спецификации](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#overview). Сам снимок встроен в файл метаданных, а список его манифестов вынесен в отдельный файл; на каждую попытку коммита пишется новый список: [Manifest Lists](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#manifest-lists).

### Атомарный коммит

Любое изменение таблицы создаёт новый файл метаданных и заменяет старый атомарной операцией. Документация Iceberg формулирует это так: коммиты заменяют путь к текущему файлу метаданных атомарной операцией ([Reliability](https://iceberg.apache.org/docs/1.11.0/reliability/)). Поэтому читатель видит либо старую версию таблицы, либо новую, а не половину записи.

### Оптимистичная конкурентность

Писатель создаёт новые метаданные оптимистично: предполагает, что текущая версия не изменится до его коммита, пишет файлы и пытается заменить указатель с базовой версии на новую. Если базовый снимок уже не текущий, писатель повторяет обновление от новой версии ([Optimistic Concurrency](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#optimistic-concurrency)). Когда два коммита построены на одной версии, проходит только один; второй применяется заново, если выполняются условия его применимости, например все переписанные файлы ещё в таблице ([Commit Conflict Resolution and Retry](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#commit-conflict-resolution-and-retry)). Проигравший писатель строит новое дерево метаданных от нового состояния ([Concurrent write operations](https://iceberg.apache.org/docs/1.11.0/reliability/#concurrent-write-operations)). Читатель использует снимок, который был текущим при загрузке метаданных, и не видит новых коммитов, пока не обновит таблицу.

### Файлы удалений

В формате v2 появились построчные удаления: вместо перезаписи файла данных рядом кладётся файл удалений. Позиционный (position delete) помечает строки по файлу и позиции в нём, equality delete задаёт строки значениями колонок. Векторы удалений (deletion vectors) появились в v3 ([Delete Formats](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#delete-formats), [Position Delete Files](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#position-delete-files)). Режим merge-on-read задаётся свойствами таблицы и допустим с v2 ([Write properties](https://iceberg.apache.org/docs/1.11.0/configuration/#write-properties)). Отдельный набор манифестов ведёт файлы удалений; в v3 новые позиционные файлы удалений не добавляются, их место заняли векторы ([Row-level deletes, v2](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#version-2-row-level-deletes), [Deletion Vectors](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#deletion-vectors)).

### Скрытое партиционирование и эволюция схемы

Пользователь не ведёт колонку партиции: Iceberg вычисляет значение сам, то есть партиционирование скрыто от пользователя ([Hidden partitioning](https://iceberg.apache.org/docs/1.11.0/partitioning/#icebergs-hidden-partitioning)). Колонки в файлах данных выбираются по field id, а не по имени и порядку ([Column Projection](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/format/spec.md#column-projection)). Поэтому смена схемы это изменение метаданных, файлы данных не переписываются ([Evolution](https://iceberg.apache.org/docs/1.11.0/evolution/)).

### REST-каталог и Lakekeeper

REST-каталог отдаёт движку путь к метаданным. Ответ на «load table» содержит поле `metadata-location`, путь к файлу метаданных, и сами метаданные. Коммит таблицы состоит из двух частей: requirements (проверки состояния) и updates (изменения): [REST Catalog OpenAPI](https://github.com/apache/iceberg/blob/apache-iceberg-1.11.0/open-api/rest-catalog-open-api.yaml). Lakekeeper реализует этот REST API ([Concepts, Architecture](https://docs.lakekeeper.io/docs/0.13.x/concepts/#architecture)). Warehouse связан с уникальным путём в объектном хранилище ([Warehouse](https://docs.lakekeeper.io/docs/0.13.x/concepts/#warehouse)).

Удаление таблицы в Lakekeeper: для таблиц под его управлением `dropTable` по умолчанию идёт с `purgeRequested=true`, если клиент явно не передал `false`, а при purge удаляются все файлы таблицы ([Dropping Tables](https://docs.lakekeeper.io/docs/0.13.x/concepts/#dropping-tables)). Мягкое удаление таблиц (soft deletion; не путать с `_is_deleted` из словаря, там речь о строках) включается на warehouse: удалённая таблица не убирается из каталога сразу, а помечается удалённой и ждёт чистки, и восстановить её можно, только если мягкое удаление включено. Клиенты вроде Spark при `DROP TABLE ... PURGE` удаляют файлы сами и сразу, и документация прямо запрещает так делать при soft delete ([Soft Deletion](https://docs.lakekeeper.io/docs/0.13.x/concepts/#soft-deletion)). Защита (protection) отклоняет удаление warehouse, namespace, таблицы или представления обычными вызовами API ([Protection](https://docs.lakekeeper.io/docs/0.13.x/concepts/#protection)).

## Как сделано у нас

Каталог один: Lakekeeper `v0.13.6`, образ закреплён в `docker/compose.yaml:249` (`lakekeeper`). Решение перейти с JDBC-каталога на REST и его последствия: [ADR-005](../../../DECISIONS.md#adr-005-catalog-jdbc-first-rest-as-should-have).

- Spark знает каталог под именем `lake`: `streaming/spark_jobs/catalog.py:7` (`CATALOG`). Тип каталога `streaming/spark_jobs/catalog.py:33` (`rest`), адрес `streaming/spark_jobs/catalog.py:34` (`uri`), warehouse `streaming/spark_jobs/catalog.py:35` (`warehouse`). Значения по умолчанию лежат в `streaming/spark_jobs/settings.py:16` (`lakekeeper_uri`) и `streaming/spark_jobs/settings.py:17` (`lakekeeper_warehouse`).
- Файлы Spark читает и пишет сам, мимо каталога: `streaming/spark_jobs/catalog.py:22` (`HadoopFileIO`). Каталог выдаёт путь к метаданным, а файлы данных клиенты открывают сами своими ключами S3 (ADR-005, раздел про переход).
- Место файлов в MinIO задаёт регистрация warehouse: бакет `scripts/lakekeeper/bootstrap.sh:44` (`bucket`), префикс `scripts/lakekeeper/bootstrap.sh:46` (`key-prefix`). Таблицы, перенесённые с JDBC-каталога, остались на путях `s3a://`, новые получают `s3://` (ADR-005, пункт a).
- Lakekeeper пишет по одному `metadata.json` на коммит: `streaming/spark_jobs/catalog.py:9` (`Lakekeeper`). Лишние старые файлы таблица удаляет сама после коммита, это свойство `streaming/spark_jobs/catalog.py:11` (`METADATA_CLEANUP`).
- Только `orders` пишет файлы удалений: `streaming/spark_jobs/silver_upsert.py:35` (`write.merge.mode`) и `streaming/spark_jobs/silver_upsert.py:39` (`write.delete.granularity`). Партиция по месяцу покупки: `streaming/spark_jobs/silver_upsert.py:41` (`months`). Остальные шесть таблиц silver остаются в режиме по умолчанию, copy-on-write. Причина и цена: [ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write).
- Песочница для опытов: `streaming/spark_jobs/iceberg_demo.py:6` (`demo`), таблица `lake.demo.orders`; пересоздаётся командой `streaming/spark_jobs/iceberg_demo.py:56` (`purge`). Об этом ниже, в упражнении.

Пример пути из живой таблицы: свойство `location` у `silver.orders` в Trino (см. «Команды на чтение») это `s3a://lakehouse/warehouse/silver/orders`. Бакет `lakehouse`, префикс `warehouse` из регистрации, дальше каталог таблицы. Имена файлов текущего снимка в метатаблице `$files` на 04.12.2026 начинаются с метки вида `<дата>_<время>_...`.

### Почему DROP TABLE под запретом

В проекте на Lakekeeper файлы таблицы удаляет любой `DROP TABLE`, `unregister_table` и REST `DELETE` без `purgeRequested=false`. Поэтому все они в списке blast radius проекта (`OPERATIONS.md:404` (`blast-radius`)) и выполняются только с отдельным согласием владельца. Таблица в [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog) разбирает каждый путь: у Spark `DROP TABLE` файлы удалятся через 7 дней, `DROP TABLE ... PURGE` Spark сам стирает файлы сразу, после чего возврат из soft delete не вернёт данные. Таблицы bronze и silver защищены флагом `protected`: Lakekeeper отвечает на drop кодом 409, пока флаг стоит; обходит его только `force=true`. Защиту снимает только владелец, руками. Песочница `demo` и gold не защищены.

## Что будет, если

### Два писателя коммитят одну таблицу

Iceberg пропустит один коммит, а второй повторит или завершится ошибкой, если его условия нарушены (см. «Оптимистичная конкурентность»). В проекте писатель silver один: пул Airflow `lake_writers` на один слот и `max_active_runs` равный одному. Тесты: `tests/unit/test_dags.py:801` (`test_the_lake_writers_pool_has_one_slot`) и `tests/unit/test_dags.py:835` (`test_the_silver_merge_takes_the_lake_writers_pool`). С checkpoint тот же закон жёстче: пока `silver_upsert` не на паузе, `make silver` и `make verify` не запускают, иначе два процесса работают с одним checkpoint (`OPERATIONS.md:574-575` (`checkpoint`)). Известный случай конфликта: `optimize` в Trino против MERGE merge-on-read, проигравший коммит падает, а silver повторяет батч в следующем запуске ([ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write)). Повтор батча безопасен: MERGE меняет строку, только если событие новее (`streaming/spark_jobs/silver_upsert.py:158` (`newer`), ADR-021; сценарий [10b в failure-scenarios](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables)).

### Файлы удалили как сирот, пока идёт запись

`remove_orphan_files` удаляет файлы, на которые не ссылается ни один файл метаданных. Но Spark пишет файлы раньше, чем коммитит. Файл идущего коммита выглядит осиротевшим, и его удаление может повредить таблицу ([Delete orphan files](https://iceberg.apache.org/docs/1.11.0/maintenance/#delete-orphan-files)). Поэтому политика ADR-025 берёт только файлы старше 7 дней, а bronze чистит только в папке `metadata`, потому что данные bronze не восстановить после 24 часов Kafka ([ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy)). Это правило закреплено в коде, не только в расписании: `tests/unit/test_maintenance.py:145` (`test_orphans_younger_than_a_week_is_refused_outside_the_sandbox`). Если убить запись посреди батча, файлы, которые уже легли в MinIO, остаются сиротами до `remove_orphan_files` ([failure-scenarios, сценарий 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch)).

### Таблицу удалили через Spark с PURGE

Spark не отдаёт чистку каталогу: он сам и сразу стирает файлы, и soft delete бессилен (см. «REST-каталог и Lakekeeper»). В проекте этого не бывает случайно: на bronze и silver стоит защита `protected` поверх мягкого удаления на 7 дней: Spark `PURGE` мягкое удаление обходит ([ADR-005](../../../DECISIONS.md#adr-005-catalog-jdbc-first-rest-as-should-have), пункт b, `DECISIONS.md:81` (`protection`)). Её ставит `scripts/lakekeeper/protect.sh:3` (`409`): Lakekeeper отвечает 409 раньше, чем что-то удалено, и на Spark `DROP ... PURGE` тоже. Снятие защиты в списке blast radius (`OPERATIONS.md:413` (`blast-radius`)), его делает только владелец. Последствия по [OPERATIONS](../../../OPERATIONS.md#lakekeeper-rest-catalog): после `DROP ... PURGE` восстановление через undrop данных не вернёт, потому что файлы уже стёрты Spark. Единственный `purge` в коде проекта стоит в песочнице: её файлы не нужны, она пересоздаётся при каждом запуске (`streaming/spark_jobs/iceberg_demo.py:56` (`purge`)).

## Команды на чтение

Нужен запущенный стек (`make status`). Откройте Trino на каталоге только для чтения: `docker compose --env-file .env -f docker/compose.yaml exec trino trino --user trino --catalog lake_ro` (ADR-028; `make trino` открывает записываемый `lake`, см. [руководство](../guides/query-gold.md)). Метатаблицы читает `select`, он ничего не меняет. Вывод снят на `lake_ro` 04.12.2026 в 17:04 UTC, запросы вида `select committed_at, operation, snapshot_id, parent_id from silver."orders$snapshots" order by committed_at desc limit 3`.

Снимки: у каждого, кроме первого, есть родитель, цепочка и есть история таблицы.

```
04.12.2026 17:04 UTC
$ trino: orders$snapshots, 3 последних
        committed_at         | operation |     snapshot_id     |      parent_id
-----------------------------+-----------+---------------------+---------------------
 2026-11-10 13:32:24.814 UTC | replace   | 4938786211823511237 | 8253214459215034505
 2026-11-06 16:20:24.821 UTC | overwrite | 8253214459215034505 | 1018762449069775163
 2026-11-06 12:11:44.075 UTC | overwrite | 1018762449069775163 | 3978953561103290713
(3 rows)
```

Манифесты: какие файлы каждый добавил или убрал. Запрос `select ... from silver."orders$manifests"`; имя файла сокращено до хвоста.

```
04.12.2026 17:04 UTC
$ trino: orders$manifests 3 строки
                  path_tail                   | added_data_files_count | existing_data_files_count | deleted_data_files_count | added_rows_count | existing_rows_count | deleted_rows_count
----------------------------------------------+------------------------+---------------------------+--------------------------+------------------+---------------------+--------------------
 84ba6f51-7977-4f3d-bd5d-dc76f9f273c6-m4.avro |                      1 |                         0 |                        0 |             4612 |                   0 |                  0
 84ba6f51-7977-4f3d-bd5d-dc76f9f273c6-m0.avro |                      0 |                         0 |                        1 |                0 |                   0 |                 18
 84ba6f51-7977-4f3d-bd5d-dc76f9f273c6-m2.avro |                      0 |                         0 |                        1 |                0 |                   0 |                 94
(3 rows)
```

Файлы текущего снимка. Колонка `content` в этих трёх строках равна нулю: это файлы данных.

```
04.12.2026 17:04 UTC
$ trino: orders$files 3 строки
 content |                                path_tail                                 | record_count | file_size_in_bytes
---------+--------------------------------------------------------------------------+--------------+--------------------
       0 | 20260923_205530_00053_5iybw-a7af4406-6b55-461a-9191-1362d618a46b.parquet |            4 |               2322
       0 | 20260923_205530_00053_5iybw-9f9c910f-44d1-4fc4-abe3-1a9f54bfddcd.parquet |         3860 |             216619
       0 | 20260923_205530_00053_5iybw-4a8413ca-ec82-4bad-aebc-85d5abdfb2f2.parquet |         6819 |             405742
(3 rows)
```

Свойства таблицы: формат, место и режимы записи.

```
04.12.2026 17:04 UTC
$ trino: orders$properties
                    key                     |                  value
--------------------------------------------+-----------------------------------------
 current-snapshot-id                        | 4938786211823511237
 format                                     | iceberg/parquet
 format-version                             | 2
 location                                   | s3a://lakehouse/warehouse/silver/orders
 owner                                      | spark
 provider                                   | iceberg
 write.delete.granularity                   | file
 write.delete.mode                          | merge-on-read
 write.merge.mode                           | merge-on-read
 write.metadata.delete-after-commit.enabled | true
 write.parquet.compression-codec            | zstd
 write.update.mode                          | merge-on-read
(12 rows)
```

Таблица `orders$history` в том же выводе даёт тот же список с колонкой `is_current_ancestor`; на момент снятия вывода все три снимка на текущей линии. Запрос `$all_manifests` и чтение файлов удалений отдельно (`content` не равен нулю) не проверялись: в выводе стенда их нет.

## Упражнение с записью

Только описание. До запуска нужно согласие владельца стенда: команда пишет в хранилище, и в списке запретов проекта стоят и `DROP` с purge, и `expire_snapshots`.

- Команда: `make iceberg-demo` (`Makefile:121` (`iceberg-demo`)). Запускает `spark-silver` с заданием `iceberg_demo` без зависимостей, поэтому Lakekeeper должен уже работать (`make status`).
- Что пишет: только песочницу `lake.demo.orders` (и создаёт namespace `demo`, если его нет). Bronze и silver задание не трогает: у bronze нельзя удалять старые снимки (`expire_snapshots`, ADR-021), а откат silver перемотал бы то, из чего собран gold (`streaming/spark_jobs/iceberg_demo.py:6` (`demo`)). Из silver оно только читает исходные строки.
- Что показывает по порядку: пересоздаёт песочницу (`drop table if exists ... purge`, затем `create table` версии 2 на выборке из `silver.orders` и 20 маленьких вставок, по коммиту на каждую); печатает список снимков; time travel: число строк на первом снимке против текущего (`version as of`); ошибочный `delete` по `order_status = 'delivered'`; `rollback_to_snapshot` на хороший снимок, и число строк вернулось без перезаписи файлов; `history` показывает, что откатанный снимок остался в истории вне текущей линии, так что откат можно отменить `set_current_snapshot`; затем снова откат, уплотнение `rewrite_data_files` (много мелких файлов в один), `all_data_files` (старые файлы ещё держат старые снимки), `expire_snapshots` с `retain_last => 1` (остаётся один снимок, ненужные файлы исчезают) и, наконец, time travel к убранному снимку, который падает с ошибкой.
- Как убрать за собой: ничего убирать не нужно, песочница пересоздаётся при каждом запуске. Если таблица `demo.orders` мешает, удаление это `DROP`: только с отдельным согласием владельца, `demo` не защищена.
- Что проверить после: `make verify-fast` (только чтение): silver задание не трогает.

## Самопроверка

До запуска запросов из «Команд на чтение» предскажите и сверьте:

- В `orders$properties` значение `format-version` и режимы `write.*.mode` для `orders`. Откуда они взялись в коде: `streaming/spark_jobs/silver_upsert.py:35` (`write.merge.mode`).
- Что в `orders$snapshots` у каждой строки `parent_id` равен `snapshot_id` строки ниже.
- Что `location` лежит под бакетом из `scripts/lakekeeper/bootstrap.sh:44` (`bucket`) и префиксом из `scripts/lakekeeper/bootstrap.sh:46` (`key-prefix`).
- Сколько строк в `orders$files` с `content` не равным нулю. Режим merge-on-read пишет файлы удалений при каждом MERGE, а уплотнение (`replace` в `$snapshots`, [ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write), ADR-025) складывает их обратно в файлы данных. Сравните время последнего `replace` и последнего `overwrite`.

## Вопросы

1. Из каких файлов состоит таблица Iceberg и что хранит каталог? ([interview notes, вопрос 11](../../../docs/interview-notes.md#iceberg))
2. Чем снимок отличается от манифеста, и почему новый снимок не переписывает все манифесты?
3. Как работает оптимистичная конкурентность, и что происходит с писателем, который проиграл гонку за указатель?
4. Чем merge-on-read отличается от copy-on-write, и почему `orders` в режиме merge-on-read, а остальные таблицы нет?
5. Почему на Lakekeeper `DROP TABLE` под запретом и чем защита `protected` отличается от soft delete?

## Ссылки

- [Глоссарий: Snapshot, Manifest, Time travel](../start/glossary.md)
- [Устройство: компоненты](../architecture/building-blocks.md)
- [Выполнение](../architecture/runtime.md)
- [Решения](../architecture/decisions.md)
- [Руководства](../guides/index.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog) и [Maintenance](../../../OPERATIONS.md#maintenance)
- [DECISIONS: ADR-005, ADR-010, ADR-025](../../../DECISIONS.md)
- [Сценарии отказов](../../../docs/failure-scenarios.md)
- [interview notes, Iceberg](../../../docs/interview-notes.md#iceberg)
