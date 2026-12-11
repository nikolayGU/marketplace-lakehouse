# Урок 4. Kafka: топик, ключ, партиция, offset, Connect

Уровень: средний

Вид: глубокий

Нужно знать: [урок 3](03-cdc.md), [глоссарий](../start/glossary.md)

Цель: объяснить, чем топик отличается от партиции и offset, почему порядок есть только внутри партиции, как Kafka Connect и Spark помнят свою позицию и почему список групп потребителей пуст, хотя bronze читает Kafka.

## Что происходит и почему так

В [уроке 3](03-cdc.md) изменение заказа стало событием Debezium. Теперь оно становится записью в топике `oltp.shop.orders`. Ключ записи это первичный ключ строки (`order_id`), значение это конверт с `before`, `after`, `op` и `lsn`. Продюсер Connect по хешу ключа выбирает партицию, брокер дописывает запись в конец её журнала. Номер записи в этом журнале и есть offset.

Из этого следуют три правила, на которых держится весь поток:

- Порядок гарантирован только внутри партиции. Один заказ всегда идёт в одну партицию, поэтому его изменения читаются в том порядке, в каком записаны. Между заказами порядка нет.
- Kafka удаляет старое по сроку хранения (retention), а не по факту прочтения ([`retention.ms`](https://kafka.apache.org/43/configuration/topic-configs/#retention.ms)). Читатель, который простоял дольше срока, теряет непрочитанное.
- У каждого читателя своя позиция. Kafka Connect помнит, докуда он прочитал источник. Spark помнит, докуда он прочитал Kafka. Эти позиции лежат в разных местах и ничего не знают друг о друге.

Версии в проекте две, и документация у них разная. Брокер: Kafka 4.3.1 (`docker/compose.yaml:87` (`apache/kafka`)), его описывает документация 4.3. Kafka Connect: 4.2.0 внутри образа Debezium, его описывает документация 4.2. Версию Connect показывает ответ REST (раздел «Команды на чтение»), а не compose.

## Схема

[![D20, топик, партиции и offset против checkpoint Spark: кто что помнит](../diagrams/d20-offsets-checkpoint/enterprise.svg)](../diagrams/d20-offsets-checkpoint/enterprise.svg)

Читать слева направо. Connect берёт изменения из слота и пишет их в три партиции топика; свою позицию по источнику он сохраняет в служебном топике. Spark читает все три партиции, после каждого микропакета записывает диапазоны offset в свой checkpoint и кладёт `kafka_partition` и `kafka_offset` в каждую строку bronze. Группы потребителей для Spark нет: Spark не коммитит offset. Проверка `bronze_offsets_ok` читает bronze и убеждается, что в каждой партиции нет повторного offset и нет дыры. Красная стрелка: если Spark простоял дольше retention, нужные ему offset уже удалены.

## Как это устроено вообще

Документация брокера: Kafka 4.3. Документация Kafka Connect: 4.2.

### Топик, партиция, offset

Топик делится на партиции: по документации, «topics are partitioned, meaning a topic is spread over a number of buckets located on different Kafka brokers». Порядок гарантирован внутри партиции: «any consumer of a given topic-partition will always read that partition's events in exactly the same order as they were written». Записи с одним ключом попадают в одну партицию. Всё это описано во [введении Kafka 4.3](https://kafka.apache.org/43/getting-started/introduction/#main-concepts-and-terminology).

Партицию выбирает продюсер: пользователь может «specify a key to partition by and using this to hash to a partition», функцию разбиения можно заменить ([Kafka 4.3, design](https://kafka.apache.org/43/design/design/#load-balancing)). Позиция читателя в партиции это одно число: «the offset of the next message to consume» ([Kafka 4.3, consumer position](https://kafka.apache.org/43/design/design/#consumer-position)).

### Retention удаляет сегменты

Параметр `retention.ms` задаёт «maximum time we will retain a log before we will discard old log segments to free up space» ([Kafka 4.3, topic configs](https://kafka.apache.org/43/configuration/topic-configs/#retention.ms)). Удаляются сегменты журнала, а не отдельные записи и не сам топик. По умолчанию это 7 суток. Читатель, который простоял дольше, теряет непрочитанное: retention это срок, в который читатель обязан успеть.

### Ключ и число партиций

Если данные разбиты по формуле `hash(key) % number_of_partitions`, то «the default partitioner's mapping logic changes when the partition count increases» ([Kafka 4.3, операции](https://kafka.apache.org/43/operations/basic-kafka-operations/#modifying-topics)). Старые записи остаются где лежали, новые записи того же ключа могут уйти в другую партицию. Порядок по ключу при этом может нарушиться.

### Группы потребителей и коммит offset

Потребитель может записывать свою позицию в Kafka, если у него есть `group.id`; автокоммит по умолчанию включён ([Kafka 4.3, consumer configs](https://kafka.apache.org/43/configuration/consumer-configs/#enable.auto.commit)). Тогда позиция группы хранится «as a message in an internal topic» ([Kafka 4.3, delivery semantics](https://kafka.apache.org/43/design/design/#message-delivery-semantics)), и инструмент `kafka-consumer-groups` показывает группы потребителей, их коммиты offset и активных членов ([Kafka 4.3, managing consumer groups](https://kafka.apache.org/43/operations/basic-kafka-operations/#managing-consumer-groups)). Группы других типов администрируются своими инструментами, а список групп всех типов даёт `kafka-groups` ([Kafka 4.3, managing groups](https://kafka.apache.org/43/operations/basic-kafka-operations/#managing-groups)).

### KRaft и репликация

Kafka 4.3 работает только в режиме KRaft: «Apache Kafka 4.3 only supports KRaft mode - ZooKeeper mode has been removed» ([Kafka 4.3, обновление](https://kafka.apache.org/43/getting-started/upgrade/#upgrading-to-430)). Узел может быть контроллером, брокером или обоими сразу: «each Kafka server can be configured as a controller, a broker, or both using the process.roles property» ([Kafka 4.3, KRaft](https://kafka.apache.org/43/operations/kraft/#process-roles)). Топик с фактором репликации 1 это «un-replicated topic» ([Kafka 4.3, replication](https://kafka.apache.org/43/design/design/#replication)); в продакшене обычно берут 3 ([Kafka 4.3, введение](https://kafka.apache.org/43/getting-started/introduction/#main-concepts-and-terminology)).

### Kafka Connect: воркер, коннектор, задача

Коннектор делит работу на задачи, воркеры их исполняют: «the Connector is responsible for breaking that job into a set of Tasks that can be distributed to workers» ([Kafka Connect 4.2, connectors and tasks](https://kafka.apache.org/42/kafka-connect/connector-development-guide/#connectors-and-tasks)). Source-коннектор переносит данные из внешней системы в Kafka. Позицию по источнику Connect хранит в топике: «offset.storage.topic - Name for the topic to use for storing offsets» ([Kafka Connect 4.2, запуск](https://kafka.apache.org/42/kafka-connect/user-guide/#running-kafka-connect)). Статус коннектора и задач отдаёт REST: `GET /connectors/{name}/status` ([Kafka Connect 4.2, REST](https://kafka.apache.org/42/kafka-connect/user-guide/#rest-api)).

Offset задач Connect коммитит периодически: параметр `offset.flush.interval.ms`, по умолчанию 60000 мс ([Kafka 4.2, настройки Connect](https://kafka.apache.org/42/configuration/kafka-connect-configs/#connectconfigs_offset.flush.interval.ms)). Если процесс остановлен жёстко, позиция откатывается к последней сохранённой, и часть событий уйдёт второй раз; страница о разработке коннекторов говорит об этом как о цели «minimize the number of events that are reprocessed and possibly duplicated» ([Kafka Connect 4.2, resuming](https://kafka.apache.org/42/kafka-connect/connector-development-guide/#resuming-from-previous-offsets)). Это вывод из текста страницы: слов «at-least-once» на ней нет.

Exactly-once для source-коннекторов есть, но выключен по умолчанию: его включает параметр воркера `exactly.once.source.support` («Whether to enable exactly-once support for source connectors in the cluster by using transactions»; [Kafka 4.2, настройки Connect](https://kafka.apache.org/42/configuration/kafka-connect-configs/#connectconfigs_exactly.once.source.support)); работает он только в distributed-режиме ([Kafka Connect 4.2, exactly-once](https://kafka.apache.org/42/kafka-connect/user-guide/#exactly-once-support)).

### Как читает Spark

Spark Structured Streaming не коммитит offset в группу: «enable.auto.commit: Kafka source doesn't commit any offset», и «group.id: Kafka source will create a unique group id for each query automatically» ([Spark 3.5.9, Kafka integration](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#kafka-specific-configurations)). Позиция идёт в checkpoint: запрос «will save all the progress information (i.e. range of offsets processed in each trigger)» ([Spark 3.5.9, checkpointing](https://spark.apache.org/docs/3.5.9/structured-streaming-programming-guide.html#recovering-from-failures-with-checkpointing)). `startingOffsets` действует только для нового запроса, перезапуск «will always pick up from where the query left off». Параметр `failOnDataLoss` по умолчанию включён: он останавливает запрос, «when it's possible that data is lost (e.g., topics are deleted, or offsets are out of range)» ([Spark 3.5.9, таблица опций под разделом Creating a Kafka Source for Batch Queries, колонка `streaming and batch`](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#creating-a-kafka-source-for-batch-queries)). Позиции в Kafka драйвер запрашивает через AdminClient ([Spark 3.5.9, offset fetching](https://spark.apache.org/docs/3.5.9/structured-streaming-kafka-integration.html#offset-fetching)). Подробно про Spark: [урок 5](05-spark-bronze.md).

## Как сделано у нас

Брокер. Один узел с ролями `broker,controller` (`docker/compose.yaml:91` (`KAFKA_PROCESS_ROLES`)), KRaft и один брокер с RF 1 приняты в [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker). Цена решения записана там же: нет переключения брокера, а потребитель, простоявший дольше retention, требует инкрементального снимка ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)).

Топики создаются явно. Автосоздание выключено (`docker/compose.yaml:104` (`KAFKA_AUTO_CREATE_TOPICS_ENABLE`)), поэтому топики создаёт `connect/register.sh`: цикл с командой `connect/register.sh:36` (`kafka-topics.sh`), число партиций берётся из `connect/register.sh:38` (`KAFKA_PARTITIONS`), срок из `connect/register.sh:39` (`retention.ms`). Значения по умолчанию: `.env.example:30` (`KAFKA_RETENTION_HOURS`) и `.env.example:31` (`KAFKA_PARTITIONS`). Топик получает имя из `connect/shop-connector.json:11` (`topic.prefix`) и имени таблицы: `oltp.shop.<table>`. Ключ записи это первичный ключ ([ARCHITECTURE](../../../ARCHITECTURE.md#data-flow)).

Connect. Воркер использует служебные топики конфигурации, offset и статуса и свою группу; топик offset назван в `docker/compose.yaml:138` (`OFFSET_STORAGE_TOPIC`), группа воркера в `docker/compose.yaml:136` (`GROUP_ID`). Параметры `offset.flush.interval.ms` и `exactly.once.source.support` в compose и в `connect/` не заданы (поиск по `docker`, `connect` и `.env.example` дал ноль совпадений), значит действуют умолчания: 60 секунд и exactly-once выключен. Отсюда повторы после жёсткой остановки (сценарий 2b ниже).

Spark. Bronze подписывается на топики по шаблону (`streaming/spark_jobs/bronze_cdc_ingest.py:129` (`subscribePattern`)), `startingOffsets=earliest` действует только на первом старте (`streaming/spark_jobs/bronze_cdc_ingest.py:131` (`startingOffsets`)), позиция хранится в checkpoint (`streaming/spark_jobs/bronze_cdc_ingest.py:144` (`checkpointLocation`)) с корнем `streaming/spark_jobs/settings.py:18` (`checkpoint_root`). Итоговый путь: `s3a://lakehouse/checkpoints/bronze_cdc_ingest` (`OPERATIONS.md`, раздел про bronze). Потерянные retention offset не пропускаются молча: `streaming/spark_jobs/bronze_cdc_ingest.py:134` (`failOnDataLoss`).

Ответ на вопрос «почему `make kafka-groups` пуст»: bronze не коммитит offset в группу, его позиция лежит в checkpoint (документация Spark, раздел выше), и `kafka-consumer-groups` показывает только группы потребителей. Группа воркера Connect на брокере есть, но тоже не видна в этом выводе (раздел «Команды на чтение»). Лаг Spark смотрят в Grafana, а не в `kafka-exporter` ([глоссарий, Offset](../start/glossary.md)).

Проверка offset. В bronze каждая строка хранит `kafka_partition` и `kafka_offset` (`streaming/spark_jobs/bronze_cdc_ingest.py:99` (`kafka_partition`)). Проверка `scripts/chaos/lib.sh:234` (`bronze_offsets_ok`) группирует строки по топику и партиции и требует, чтобы ни один offset не встретился дважды и между самым малым и самым большим не было дыр. Её вызывает `make verify` (`scripts/verify.sh:68` (`bronze_offsets_ok`)).

Команды Makefile: `Makefile:89` (`kafka-topics`), `Makefile:92` (`kafka-groups`), `Makefile:118` (`connector-status`).

## Что будет, если

### Spark простоял дольше retention

Топик хранит 24 часа или 2 GiB на партицию, что наступит раньше ([ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker)). Если bronze остановлен дольше, offset из checkpoint уже удалены. Из-за `failOnDataLoss=true` запрос падает, а не пропускает дыру; Docker перезапускает его в тот же отказ, и получается цикл перезапусков. Что делать: не удалять checkpoint, посмотреть лог (`OffsetOutOfRange` или «data loss») и решить вместе с владельцем стенда, как вернуть историю, обычно инкрементальным снимком. Решение пропустить потерянные offset принимает владелец стенда. Разбор: [runbook spark-stalled](../../../docs/runbooks/spark-stalled.md), шаг 2, и раздел про bronze в `OPERATIONS.md`.

### Сменили число партиций

Топик создаётся с `--create --if-not-exists` (`connect/register.sh:36` (`kafka-topics.sh`)): повторный запуск скрипта существующий топик не меняет. Если число партиций поднять командой вручную, то по документации Kafka 4.3 отображение ключа в партицию изменится, и новые записи заказа могут уйти в другую партицию, а порядок по ключу между старыми и новыми записями Kafka не гарантирует. Проверка offset работает по парам «топик, партиция» (`tests/unit/test_offsets_check.py:66` (`test_offsets_query_counts_bad_partitions`)). Как именно поведёт себя поток при смене числа партиций на стенде, не проверялось: это отдельный опыт с согласием владельца стенда.

### Connect остановлен жёстко

`docker kill` не даёт Connect выполнить хук остановки. Он продолжает с последнего сохранённого offset, а сохраняет их раз в 60 секунд, поэтому каждое событие, отправленное после сохранённой позиции, уходит второй раз с тем же LSN и новым offset в Kafka. Потерь нет, есть повторы, и они попадают в bronze как новые записи. Silver их поглощает слиянием по LSN. Подробно и с замерами: [сценарий 2b](../../../docs/failure-scenarios.md#2b-kafka-connect-killed). Это поведение источника, а не гарантия exactly-once: `exactly.once.source.support` не включён.

## Команды на чтение

Все команды ничего не пишут. Нужен запущенный стенд.

```
04.12.2026 17:04 UTC
$ make kafka-topics | grep oltp.shop.orders
Topic: oltp.shop.orders	TopicId: 9Dp6D9oETFypaVYuxv-5Sw	PartitionCount: 3	ReplicationFactor: 1	Configs: min.insync.replicas=1,retention.ms=86400000,retention.bytes=2147483648
	Topic: oltp.shop.orders	Partition: 0	Leader: 1	Replicas: 1	Isr: 1	Elr: 	LastKnownElr:
	Topic: oltp.shop.orders	Partition: 1	Leader: 1	Replicas: 1	Isr: 1	Elr: 	LastKnownElr:
	Topic: oltp.shop.orders	Partition: 2	Leader: 1	Replicas: 1	Isr: 1	Elr: 	LastKnownElr:
```

```
04.12.2026 17:04 UTC
$ make kafka-groups
docker compose --env-file .env -f docker/compose.yaml exec kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --all-groups --describe
```

Под строкой команды пусто: групп с offset нет. То же дал `kafka-consumer-groups.sh --list` внутри контейнера `kafka`, 04.12.2026 17:04 UTC: пустой вывод. Группа воркера Connect (`GROUP_ID: connect-lakehouse`) на брокере всё же есть. Её показывает `kafka-groups.sh`, который перечисляет группы всех типов ([Kafka 4.3, managing groups](https://kafka.apache.org/43/operations/basic-kafka-operations/#managing-groups)); вывод только на чтение:

```
04.12.2026 17:27 UTC
$ docker exec lakehouse-kafka-1 /opt/kafka/bin/kafka-groups.sh --bootstrap-server localhost:9092 --list
GROUP                TYPE                 PROTOCOL
connect-lakehouse    Classic              connect
```

В этом списке группы Spark нет, а `kafka-consumer-groups.sh --describe --group connect-lakehouse` отвечает ошибкой «GroupId connect-lakehouse is not a consumer group (connect)» (04.12.2026 17:27 UTC). То есть `kafka-consumer-groups` работает только с группами потребителей, а группа воркера Connect другого вида. Почему брокер называет её так и что значит тип `Classic`, документация Kafka 4.3 на странице операций не объясняет: не проверено.

```
04.12.2026 17:04 UTC
$ make connector-status
curl -s http://127.0.0.1:8083/connectors/shop-connector/status | python3 -m json.tool
{
    "name": "shop-connector",
    "connector": {
        "state": "RUNNING",
        "worker_id": "172.18.0.17:8083",
        "version": "3.5.2.Final"
    },
    "tasks": [
        {
            "id": 0,
            "state": "RUNNING",
            "worker_id": "172.18.0.17:8083",
            "version": "3.5.2.Final"
        }
    ],
    "type": "source"
}
```

```
04.12.2026 17:04 UTC
$ curl -s 127.0.0.1:8083/
{"version":"4.2.0","commit":"a18251bae0b825c6","kafka_cluster_id":"5L6g3nShT-eMCtK--X86sw"}
```

Ответ показывает версию Kafka Connect, 4.2.0. Версия коннектора Debezium в статусе другая: она относится к плагину, а не к Connect.

Три последние записи bronze по топику. Запрос идёт через каталог `lake_ro`, он только читает (`docker/trino/etc/catalog/lake_ro.properties:9` (`read_only`)); откройте Trino CLI по [руководству](../guides/query-gold.md) с `--user trino --catalog lake_ro`:

```
04.12.2026 17:04 UTC
$ select kafka_partition, kafka_offset, key, op, lsn, kafka_ts from lake_ro.bronze.cdc_events where topic = 'oltp.shop.orders' order by kafka_ts desc limit 3
 kafka_partition | kafka_offset |                       key                       | op |    lsn     |            kafka_ts
-----------------+--------------+-------------------------------------------------+----+------------+--------------------------------
               2 |        77783 | {"order_id":"7aa5fe5b772da0099ed083f51f800e8c"} | u  | 1873919432 | 2026-11-06 16:17:33.879000 UTC
               2 |        77782 | {"order_id":"569cb3533c4e55e00e6194974c746ec0"} | u  | 1873902280 | 2026-11-06 16:17:32.877000 UTC
               2 |        77781 | {"order_id":"569cb3533c4e55e00e6194974c746ec0"} | c  | 1873824480 | 2026-11-06 16:17:31.875000 UTC
(3 rows)
```

Содержимое checkpoint в бакете `lakehouse` на стенде не просматривалось: листинг требует ключей из `.env`, а их читать нельзя. Не проверено; команду `mc ls` по пути `checkpoints/bronze_cdc_ingest` может выполнить владелец стенда.

## Упражнение с записью

Команда: `make watermark-demo` (`Makefile:199` (`watermark-demo`)). Запуск только с согласия владельца стенда, поскольку она пишет в Kafka, MinIO и каталог Iceberg.

Что делает (`scripts/demo/watermark.sh`): создаёт учебный топик `lab.orders.<время запуска>` с одной партицией, RF 1 и `retention.ms` в один час (`scripts/demo/watermark.sh:109` (`kafka-topics.sh`)), публикует в него выдуманные заказы в формате события Debezium и три раза запускает задачу `orders_per_minute` с триггером `availableNow` на одном checkpoint (`scripts/demo/watermark.sh:103` (`OPM_CHECKPOINT`)). Задача пишет в `lake.demo.orders_per_minute`. Топик, который читает bronze, и данные `reconcile` не затрагиваются. Скрипт сверяет окна и что водяной знак отбросил хотя бы одну строку, при расхождении завершается с ошибкой. Подробнее про водяной знак: [урок 5](05-spark-bronze.md).

Что остаётся: учебный топик, checkpoint под `checkpoints/orders_per_minute_demo/<время запуска>` и строки в `lake.demo.orders_per_minute` с датами, начиная с 2000-01-01. При успехе скрипт удаляет временный файл, а топик, checkpoint и строки не трогает. Retention удаляет старые записи, но не сам топик: учебный топик остаётся, пока его не удалят командой ([Kafka 4.3, retention.ms](https://kafka.apache.org/43/configuration/topic-configs/#retention.ms)). Уборка (удаление топика, каталога checkpoint, строк таблицы) относится к операциям с blast radius и делается только с отдельным согласием владельца.

## Самопроверка

1. До `make kafka-topics`: сколько партиций и какой фактор репликации у `oltp.shop.orders`, какой `retention.ms`? Сверьте с [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker) и выводом; срок в миллисекундах получите умножением часов на 3 600 000.
2. До `make kafka-groups`: будет ли в выводе группа Spark и почему? Ответ: нет строк, Spark не коммитит offset (цитата Spark 3.5.9 в разделе «Как это устроено вообще»). Затем откройте `streaming/spark_jobs/bronze_cdc_ingest.py` на строке 130 и найдите, где позиция лежит на самом деле.
3. До запроса в Trino: две записи с одним `order_id` окажутся в одной партиции или в разных? В выводе у второй записи offset больше или меньше? Сверьте с примером выше.
4. До `make connector-status`: сколько задач у коннектора и какого они типа? Сверьте с полем `tasks` и `type`.

## Вопросы

1. Что такое партиция, почему ключуют записи по первичному ключу и что Kafka гарантирует о порядке? Ответ в [interview notes](../../../docs/interview-notes.md#kafka-and-cdc).
2. Где хранится позиция Kafka Connect, где позиция Spark и почему `make kafka-groups` пуст?
3. Что произойдёт со Spark, если он простоит дольше retention, и кто решает, как действовать дальше (владелец стенда)?
4. Что случится с порядком записей одного ключа, если поднять число партиций?
5. Чем at-least-once Connect отличается от exactly-once для source-коннекторов и почему проект не заявляет второе?

## Ссылки

- [Урок 3. CDC](03-cdc.md), [урок 5. Spark Structured Streaming и bronze](05-spark-bronze.md), [урок 10. Отказ и восстановление](10-failure.md)
- [Глоссарий](../start/glossary.md), [архитектура в пяти минутах](../start/architecture-in-5-minutes.md), [выполнение](../architecture/runtime.md)
- [Каталог схем](../diagrams/index.md), схема D20
- [Руководства](../guides/index.md)
- [ARCHITECTURE](../../../ARCHITECTURE.md), [DECISIONS](../../../DECISIONS.md), [OPERATIONS](../../../OPERATIONS.md)
- [Сценарии отказов](../../../docs/failure-scenarios.md), [runbook spark-stalled](../../../docs/runbooks/spark-stalled.md)
- [Interview notes](../../../docs/interview-notes.md#kafka-and-cdc)
