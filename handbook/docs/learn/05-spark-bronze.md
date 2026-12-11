# Урок 5. Spark Structured Streaming и bronze

Уровень: средний

Вид: глубокий

Нужно знать: [урок 3](03-cdc.md) (откуда берётся событие), [урок 4](04-kafka.md) (топик, партиция, offset), термины checkpoint и микропакет из [глоссария](../start/glossary.md)

Цель: объяснить, как Spark читает Kafka микропакетами и где хранит свою позицию, чем гарантии Spark отличаются от гарантий проекта, и что произойдёт при убитом драйвере, удалённом checkpoint и offset, ушедшем за retention.

## Что происходит и почему так

Событие об изменённом заказе лежит в топике `oltp.shop.orders` (урок 4). Задача `spark-bronze` забирает его оттуда микропакетом каждые 20 секунд и дописывает строку в таблицу Iceberg `lake.bronze.cdc_events`. Bronze это журнал: он ничего не сливает и не исправляет, а только добавляет. Слияние по ключу и типизация живут в silver (урок 7).

Почему так сделано:

- Приёмник Iceberg для потока рассчитан на дозапись, а `MERGE` прямо из потокового запроса ненадёжен: поэтому bronze только дописывает, а `MERGE` делает отдельное задание silver ([ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)).
- Таблица одна на все семь таблиц источника, поля `before` и `after` лежат строкой JSON. Смена схемы в источнике не останавливает приём ([ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text)).
- Дубли в bronze допустимы: Debezium может повторить событие после жёсткого останова Connect, и оно придёт в Kafka новой записью. Bronze задуман как at-least-once, а отсутствие дублей в итоге обеспечивает silver (ADR-007, раздел о дублях).

Ключевое различие: «Spark не теряет и не повторяет пакеты» и «в таблице нет повторов» это разные утверждения. Первое про механизм Spark и его условия, второе про проект. Урок разводит их.

## Схема

[![D20, offsets и checkpoint: Kafka, микропакет Spark, checkpoint, bronze](../diagrams/d20-offsets-checkpoint/enterprise.svg)](../diagrams/d20-offsets-checkpoint/enterprise.svg)

Читайте слева направо: PostgreSQL и Connect (позицию источника Connect хранит в топике `connect-offsets`), топик с партициями и offset, задание `spark-bronze`, его checkpoint в MinIO с диапазонами offset по пакетам, группы потребителей (Spark в них ничего не коммитит) и таблица bronze, которую читает `bronze_offsets_ok`. Позиция Spark живёт в checkpoint, а не в Kafka.

[![D03, компоненты: стриминг bronze и silver_upsert](../diagrams/d03-components/enterprise.svg)](../diagrams/d03-components/enterprise.svg)

D03 показывает, какие модули и функции внутри `spark-bronze` и `spark-silver`. В этом уроке нужен блок `bronze_cdc_ingest` (функции `main` и `to_bronze`).

## Как это устроено вообще

Версия документации во всех ссылках раздела: Spark 3.5.9 и Iceberg 1.11.0.

### Микропакет и триггер

Spark Structured Streaming по умолчанию исполняет поток как серию маленьких пакетных заданий, `processes data streams as a series of small batch jobs` ([Spark 3.5.9, Overview](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html)). Когда начинать следующий пакет, задаёт триггер ([Spark 3.5.9, Triggers](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#triggers)):

- `processingTime`: пакеты стартуют с заданным интервалом. Если предыдущий пакет не уложился, следующий начинается сразу после него.
- `availableNow`: запрос обрабатывает всё доступное и сам останавливается, `the query will process all the available data and then stop on its own`; данные могут быть разбиты на несколько пакетов.

Если новых данных нет, при `processingTime` пакет не запускается: `If no new data is available, then no micro-batch will be kicked off`. Первый режим подходит для долгоживущего сервиса, второй для задания по расписанию.

### Checkpoint и журнал offset

Чтобы пережить сбой, запрос пишет прогресс в checkpoint: `the query will save all the progress information (i.e. range of offsets processed in each trigger)` ([Spark 3.5.9, Recovering from failures with checkpointing](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#recovering-from-failures-with-checkpointing)). Для запроса с агрегатами там же хранится состояние операторов. Диапазон offset каждого пакета фиксируется до обработки: `The engine uses checkpointing and write-ahead logs to record the offset range of the data being processed in each trigger` ([Spark 3.5.9, Fault tolerance semantics](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#fault-tolerance-semantics)). Поэтому после падения тот же диапазон можно прочитать из источника заново.

### Гарантия Spark и её условия

Документация Spark формулирует гарантию с условиями: `using replayable sources and idempotent sinks, Structured Streaming can ensure end-to-end exactly-once semantics under any failure` ([Spark 3.5.9, Fault tolerance semantics](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#fault-tolerance-semantics)). Условий два: источник воспроизводим (тот же диапазон offset можно прочитать снова) и приёмник идемпотентен (повторная запись того же пакета ничего не меняет). Если не выполнено любое, фраза не применима. Это утверждение о Spark, а не о проекте: что гарантирует проект, разобрано ниже.

### Kafka как источник

Kafka source Spark не использует группу потребителей для хранения позиции. По документации `enable.auto.commit: Kafka source doesn't commit any offset`, а `group.id` Spark создаёт сам, уникальный для каждого запроса ([Spark 3.5.9, Kafka integration, Kafka-specific configurations](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#kafka-specific-configurations)). Позиция живёт в checkpoint, и `kafka-consumer-groups.sh` её не покажет.

Остальные настройки чтения там же ([Spark 3.5.9, таблица опций под разделом Creating a Kafka Source for Batch Queries, колонка `streaming and batch`](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#creating-a-kafka-source-for-batch-queries)):

- `startingOffsets`: для потокового запроса `this only applies when a new query is started, and that resuming will always pick up from where the query left off`. Новый запрос это запрос без checkpoint.
- `maxOffsetsPerTrigger`: `Rate limit on maximum number of offsets processed per trigger interval`, ограничивает размер пакета.
- `failOnDataLoss` (по умолчанию `true`): падать, когда данные, возможно, потеряны, `e.g., topics are deleted, or offsets are out of range`. Документация допускает ложную тревогу и разрешает отключить опцию, но тогда и настоящая потеря пройдёт молча (вывод).

### Водяной знак

Водяной знак нужен запросу с агрегацией по времени события, чтобы знать, когда закрыть окно и забыть состояние. Гарантия односторонняя: `any data less than 2 hours behind (in terms of event-time) the latest data processed till then is guaranteed to be aggregated` (в примере документации порог 2 часа), а данные старше порога `is not guaranteed to be dropped; it may or may not get aggregated` ([Spark 3.5.9, Handling late data and watermarking](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#semantic-guarantees-of-aggregation-with-watermarking)). Водяной знак не фильтр: он обещает учесть свежее, но не обещает отбросить старое.

### Запись в Iceberg

Таблицу нужно создать до старта запроса: `Prior to starting the streaming query, ensure you created the table`. Режим `append` дописывает строки каждого микропакета ([Iceberg 1.11.0, Streaming writes](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#streaming-writes)). Каждый пакет это отдельный коммит: `Each batch written to a table produces a new snapshot` ([Iceberg 1.11.0, Expire old snapshots](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#expire-old-snapshots)). Частые коммиты рождают мелкие файлы и манифесты, поэтому документация советует интервал триггера не меньше минуты, `a trigger interval of 1 minute at the minimum`, и регулярное уплотнение ([Iceberg 1.11.0, Tune the rate of commits](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#tune-the-rate-of-commits), [Compacting data files](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#compacting-data-files)).

## Как сделано у нас

Задача `streaming/spark_jobs/bronze_cdc_ingest.py`, настройки в `streaming/spark_jobs/settings.py`.

Чтение Kafka:

- `readStream` по шаблону топиков: `streaming/spark_jobs/bronze_cdc_ingest.py:127` (`readStream`); шаблон `streaming/spark_jobs/settings.py:24` (`bronze_topic_pattern`) берёт все топики `oltp.shop.*`.
- `startingOffsets=earliest`, комментарий в коде: только при первом старте, дальше offset берутся из checkpoint: `streaming/spark_jobs/bronze_cdc_ingest.py:131` (`startingOffsets`).
- Потолок пакета `streaming/spark_jobs/bronze_cdc_ingest.py:132` (`maxOffsetsPerTrigger`), значение `streaming/spark_jobs/settings.py:26` (`bronze_max_offsets_per_trigger`).
- Потерянные из-за retention offset не пропускаются, а роняют запрос: `streaming/spark_jobs/bronze_cdc_ingest.py:134` (`failOnDataLoss`).

Запись и состояние:

- Строки собирает `streaming/spark_jobs/bronze_cdc_ingest.py:92` (`to_bronze`): координаты Kafka (`topic`, `kafka_partition`, `kafka_offset`), ключ, `op`, `lsn`, `before` и `after` строкой. `source_table` берётся из имени топика, а не из payload ([ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text)).
- Приёмник: `streaming/spark_jobs/bronze_cdc_ingest.py:140` (`writeStream`) с форматом `iceberg`, режим `append`, `toTable` в `lake.bronze.cdc_events`: `streaming/spark_jobs/bronze_cdc_ingest.py:147` (`toTable`).
- Триггер `processingTime` из настройки: `streaming/spark_jobs/bronze_cdc_ingest.py:143` (`trigger`), умолчание 20 секунд: `streaming/spark_jobs/settings.py:25` (`bronze_trigger_seconds`); на стенде значение приходит из `docker/compose.yaml:324` (`BRONZE_TRIGGER_SECONDS`), в `.env.example` тоже 20. Это чаще, чем советует документация Iceberg, и цена такая же: на каждый пакет с данными приходится снимок. Раскладка и свойства таблицы: `streaming/spark_jobs/bronze_cdc_ingest.py:64` (`partitioned`), `streaming/spark_jobs/bronze_cdc_ingest.py:65` (`tblproperties`).
- Пакет смешивает семь таблиц, поэтому включён `fanout-enabled`: `streaming/spark_jobs/bronze_cdc_ingest.py:146` (`fanout-enabled`). По документации Iceberg он убирает сортировку по партиции, но держит файлы открытыми до конца задачи ([Iceberg 1.11.0, Partitioned table](https://iceberg.apache.org/docs/1.11.0/spark-structured-streaming/#partitioned-table)).
- Checkpoint: `streaming/spark_jobs/bronze_cdc_ingest.py:144` (`checkpointLocation`), корень `streaming/spark_jobs/settings.py:18` (`checkpoint_root`), то есть `s3a://lakehouse/checkpoints/bronze_cdc_ingest` ([OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)).

Какую гарантию даёт проект, а какую нет:

- Условия фразы Spark выполнены частично. Kafka воспроизводит диапазон, пока его не удалил retention. Приёмник Iceberg после перезапуска с тем же checkpoint пропускает уже закоммиченный пакет: он записывает `spark.sql.streaming.queryId` и `epochId` в снимок (ADR-007; проверяет `tests/unit/test_iceberg_sink.py:129` (`test_replayed_epoch_is_skipped`)). Но новый checkpoint это новый запрос, и пропуска нет.
- Дубли выше по потоку Spark не видит: повторное событие Debezium это новая запись Kafka с новым offset. Поэтому bronze at-least-once, а итог silver совпадает с источником за счёт слияния по LSN. Проект называет это effectively-once и не заявляет сквозную транзакционную гарантию. Условия: retention Kafka и слот репликации переживают простой читателя, у ключа в источнике один писатель, восстановленный checkpoint соответствует своей таблице ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).
- Проверка «каждый offset один раз и без дыр»: запрос `scripts/chaos/lib.sh:234` (`bronze_offsets_ok`) считает по каждой паре `topic`, `kafka_partition` повторы и пропуски offset; её вызывает `scripts/verify.sh:68` (`bronze_offsets_ok`). Она ловит повтор Spark-пакета и дыру, но не дубль события с новым offset.

Водяной знак. Bronze состояния не держит ([ADR-024](../../../DECISIONS.md#adr-024-stateful-job-orders_per_minute): «Bronze and silver keep no state»). Водяной знак есть у отдельного задания `orders_per_minute`: `streaming/spark_jobs/orders_per_minute.py:71` (`withWatermark`) стоит в функции `windowed_counts`, а на `streaming/spark_jobs/orders_per_minute.py:154` (`windowed_counts`) её вызывают с порогом из настройки `opm_watermark`. Опоздавшую строку оно отбрасывает, а повтор заказа считает один раз. Модуль `streaming/spark_jobs/offsets.py` считает только лаг для метрик и к гарантиям отношения не имеет.

## Что будет, если

### Spark bronze убит посреди пакета

Драйвер умер: в checkpoint успел появиться `offsets/N`, а `commits/N` нет, и снимка Iceberg для этого пакета нет. После `docker start` Spark читает тот же диапазон из `offsets/N` и пишет пакет заново, в логе `Resuming at batch N`. Потерь нет, пока Kafka хранит записи. Разбор живого прогона с таймлайном: [сценарий 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch), шаги восстановления: [runbook spark-stalled](../../../docs/runbooks/spark-stalled.md). Что именно пропускает Iceberg при повторе той же эпохи, воспроизводит тест `tests/unit/test_iceberg_sink.py:129` (`test_replayed_epoch_is_skipped`).

### Удалён checkpoint

По документации `startingOffsets` действует, когда стартует новый запрос, а запрос без checkpoint новый ([OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest): `startingOffsets=earliest` только для нового checkpoint). Значит, bronze перечитает Kafka с самого раннего offset, который она ещё хранит (24 часа или 2 GiB на партицию, [ARCHITECTURE](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)), и допишет эти записи второй раз. У нового запроса новый query id, поэтому пропуск эпохи не сработает: это воспроизводит `tests/unit/test_iceberg_sink.py:159` (`checkpoint`), где после запуска на новом checkpoint id равны `[1, 1, 2, 2, 3, 3]`. В bronze появятся повторы offset, и `bronze_offsets_ok` (`scripts/chaos/lib.sh:234` (`bronze_offsets_ok`)) уронит `make verify` (глоссарий: [checkpoint](../start/glossary.md)). Удаление checkpoint это blast radius: действие только с согласия владельца стенда, runbook прямо говорит «Do not delete the checkpoint» ([spark-stalled, шаг 2](../../../docs/runbooks/spark-stalled.md)). Живьём на стенде это не воспроизводилось: поведение показывает только юнит-тест.

### Offset ушёл за retention

Если задание простояло дольше retention Kafka (24 часа по OPERATIONS), записи, на которые указывает checkpoint, удалены. С `failOnDataLoss=true` запрос падает, Docker перезапускает контейнер, и он падает снова: в логе `OffsetOutOfRange` или «data loss», а `RestartCount` растёт ([OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)). Выключать проверку без решения владельца нельзя: потеря стала бы молчаливой. Восстановление это решение владельца, например `make cdc-snapshot` для вышедшей из Kafka истории; порядок в [runbook spark-stalled](../../../docs/runbooks/spark-stalled.md), граница потерь в [сценарии 8](../../../docs/failure-scenarios.md#8-kafka-down-for-6-minutes) (раздел «Data at risk»).

## Команды на чтение

Всё ниже только читает. Снято на стенде 04.12.2026 в 17:04 UTC, снимки и группы перепроверены только чтением в 17:27 UTC. Числа не копируйте в выводы: стенд в этот момент простаивал, последние пакеты были 06.11.2026.

Снимки bronze, пять последних (запрос в Trino через каталог `lake_ro`: его коннектор только читает, `docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`)). Команда из корня репозитория:

```
docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --output-format ALIGNED --execute 'select committed_at, operation, summary['"'"'added-records'"'"'] as added_records from bronze."cdc_events$snapshots" order by committed_at desc limit 5'
```

```
04.12.2026 17:27 UTC
        committed_at         | operation | added_records
-----------------------------+-----------+---------------
 2026-11-06 16:17:43.847 UTC | append    | 17
 2026-11-06 16:17:26.071 UTC | append    | 36
 2026-11-06 12:06:22.540 UTC | append    | 14
 2026-11-06 12:06:03.483 UTC | append    | 258
 2026-11-06 12:05:47.269 UTC | append    | 74
(5 rows)
```

Группы потребителей Kafka (Spark свою позицию в группе не хранит):

```
04.12.2026 17:27 UTC
$ make kafka-groups
docker compose --env-file .env -f docker/compose.yaml exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --all-groups --describe
```

Вывод пуст. Список групп, `kafka-consumer-groups.sh --list` в контейнере `kafka`, на тот же момент тоже вернул пустой результат. Из пустого вывода не следует ни что Spark работал, ни что он стоял: он проверяет только отсутствие групп.

Проверка offsets целиком входит в `make verify-fast` (читает bronze и сверяет с источником, ничего не пишет); последняя строка при успехе `verify ok`; вывод запуска целиком: [evidence](../../../docs/evidence.md#reconciliation-source-against-silver). Отдельный отчёт по повторам и дырам: `bash -c '. scripts/chaos/lib.sh && bronze_offsets_report'` (команда из [runbook](../../../docs/runbooks/spark-stalled.md), вывод в снимке стенда не снимался: «не проверено»). Содержимое `s3a://lakehouse/checkpoints/bronze_cdc_ingest` не смотрели: листинг бакета требует ключей из `.env`, для владельца это `mc ls` в контейнере `minio`.

## Упражнение с записью

`make watermark-demo`: только описание, ничего не запускайте без согласия владельца стенда (нужен `make start`, достаточно профиля `core`).

Что делает `scripts/demo/watermark.sh`: создаёт учебный топик `lab.orders.<время запуска>` с одной партицией и `retention.ms=3600000`, публикует в него выдуманные заказы в форме событий Debezium и тремя запусками `orders_per_minute` в режиме `availableNow` на одном checkpoint показывает водяной знак:

1. Три заказа: водяной знак уходит вперёд.
2. Заказ внутри водяного знака: открывает новое окно.
3. Заказ позади водяного знака и повтор третьего: опоздавший отбрасывается, повтор считается один раз.

Скрипт сам сверяет итог: ожидаемые окна и хотя бы один пакет, в котором водяной знак отбросил строку, иначе падает.

Что пишет: сообщения в учебный топик, checkpoint в `checkpoints/orders_per_minute_demo/<время запуска>` в MinIO и строки в таблицу `lake.demo.orders_per_minute` (даты каждого запуска сдвигаются от 2000-01-01, чтобы повтор не прошёл на старых строках). Живой топик `oltp.shop.orders`, bronze и `reconcile` не затрагиваются ([ADR-024](../../../DECISIONS.md#adr-024-stateful-job-orders_per_minute), [OPERATIONS, Stateful job](../../../OPERATIONS.md#stateful-job)).

Как убрать за собой: остаются учебный топик `lab.orders.<время запуска>`, checkpoint и строки в `demo.orders_per_minute`. Retention через час удаляет записи топика, но не сам топик ([урок 4](04-kafka.md)). Скрипт ничего из этого не удаляет, и в OPERATIONS способа очистки нет. Любое удаление (топик, `DELETE`, `DROP`, каталог в MinIO) это blast radius и решение владельца; без него остаток безвреден и лежит отдельно от боевых таблиц. Согласие владельца стенда нужно до запуска.

## Самопроверка

До запуска команд из «Команд на чтение» предскажите:

1. Что покажет `make kafka-groups`, если Spark не коммитит offset? Сверьте с выводом и с тезисом о `enable.auto.commit` в разделе «Как это устроено вообще». Подумайте, чего пустой вывод не доказывает.
2. Как будут выглядеть интервалы между `committed_at` в снимках bronze при трёх условиях: триггер 20 секунд, источник пишет непрерывно, источник молчит. В снимке стенда интервалы то секундные, то в часы. Сверьте объяснение с тезисом о `processingTime` выше и найдите в логе пакетов, что между часами пауз пакетов не было.
3. Что случится при удалённом checkpoint, если `startingOffsets=earliest`, и что покажет `bronze_offsets_report`. Сравните с разделом «Удалён checkpoint» выше и проверьте, что вы назвали условие из документации, а не угадали.

## Вопросы

1. Чем `processingTime` отличается от `availableNow` и где в проекте используется каждый? См. [interview notes, вопрос 6](../../../docs/interview-notes.md#spark-structured-streaming); для silver триггер `availableNow` разобран в [уроке 7](07-silver.md).
2. Что записано в checkpoint и в каком порядке: offsets пакета до обработки, отметка о коммите после? Почему из этого следует повтор пакета после падения?
3. Почему фраза Spark про end-to-end exactly-once не переносится на проект? Назовите оба условия и скажите, где проект их нарушает ([interview notes, вопрос 15](../../../docs/interview-notes.md#idempotency-and-exactly-once)).
4. Что делает `startingOffsets` при перезапуске и при новом checkpoint? Почему удаление checkpoint требует согласия владельца?
5. Что обещает водяной знак про данные моложе порога и про данные старше порога?

## Ссылки

- [Урок 3. CDC](03-cdc.md), [урок 4. Kafka](04-kafka.md), [урок 6. Iceberg изнутри](06-iceberg.md), [урок 7. Silver](07-silver.md), [учебный маршрут](index.md)
- [Выполнение](../architecture/runtime.md), [глоссарий](../start/glossary.md), [схемы](../diagrams/index.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md), [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest), [DECISIONS](../../../DECISIONS.md)
- [Сценарии отказов](../../../docs/failure-scenarios.md), [runbook spark-stalled](../../../docs/runbooks/spark-stalled.md), [interview notes](../../../docs/interview-notes.md)
