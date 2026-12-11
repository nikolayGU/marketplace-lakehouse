# Урок 3. CDC: WAL, слот, publication, Debezium

Уровень: средний

Вид: глубокий

Нужно знать: [урок 1](01-platform.md), [урок 2](02-source.md), [глоссарий](../start/glossary.md)

Цель: объяснить путь одного изменения строки от WAL PostgreSQL до записи в Kafka, назвать, что хранят слот, publication и REPLICA IDENTITY, прочитать поле за полем событие Debezium и сказать, что случится при долгой остановке коннектора, жёсткой остановке Connect и неверной REPLICA IDENTITY.

## Что происходит и почему так

В уроке 2 заказ попал в `shop.orders`. Теперь его статус меняется: реплеер выполняет `UPDATE shop.orders ... order_status = 'delivered'` (`oltp/replayer/replay.py:77` (`delivered`)). Что происходит дальше:

1. PostgreSQL пишет изменение в WAL, свой журнал. Из-за настройки `wal_level=logical` и `REPLICA IDENTITY FULL` в записи лежат и старая, и новая строка.
2. Логическое декодирование превращает записи WAL в изменения строк. Читает их слот `shop_slot`, а отбирает таблицы publication `shop_publication`. Формат выдачи задаёт плагин `pgoutput`.
3. Debezium, коннектор Kafka Connect, читает этот поток и собирает событие: `op`, `before`, `after`, `source.lsn`, `source.sequence`, `ts_ms`.
4. Debezium пишет запись в топик `oltp.shop.orders`: ключ это первичный ключ, значение это событие целиком.

Почему так, а не опрос таблицы по `updated_at`: WAL содержит каждое изменение, включая удаление и промежуточные статусы, и читать его не нужно запросами к самим таблицам. Цена: слот держит WAL на диске, пока читатель не подтвердил получение, и это главный риск CDC на PostgreSQL (раздел «Что будет, если»).

Гарантии проекта: доставка Debezium и Kafka at-least-once, событие может прийти дважды. Конечное состояние silver совпадает с источником за счёт идемпотентного слияния по LSN (effectively-once, [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)). Сквозного exactly-once здесь нет.

## Схема

[![D19, анатомия события CDC: строка WAL, слот, pgoutput, Debezium, ключ и значение записи Kafka](../diagrams/d19-cdc-event/enterprise.svg)](../diagrams/d19-cdc-event/enterprise.svg)

D19 читается сверху вниз: одна запись WAL проходит слот и publication, Debezium разделяет её на ключ и значение. Значения в примере сокращены, их источник: фикстура [`orders_u.json`](../../../tests/fixtures/envelopes/orders_u.json), составленная по образцу записей живых топиков, id заменены (`tests/unit/test_envelope.py:1` (`shaped`)). Подписи схемы и их источники: [facts](../diagrams/d19-cdc-event/facts.md).

Та же история с другой стороны, от реплеера до silver и `reconcile`, на D10:

[![D10, одно изменение заказа от Postgres до silver](../diagrams/d10-cdc-sequence/sketch.svg)](../diagrams/d10-cdc-sequence/sketch.svg)

## Как это устроено вообще

Этот раздел о технологии, без проекта. Документация: PostgreSQL 17, Debezium 3.5.

### WAL и логическое декодирование

Изменения файлов данных сначала записываются в журнал, и только потом в сами файлы ([PostgreSQL 17, WAL](https://www.postgresql.org/docs/17/wal-intro.html#WAL-INTRO)). Параметр `wal_level=logical` добавляет в журнал сведения, нужные, чтобы извлечь из него логические изменения ([wal_level](https://www.postgresql.org/docs/17/runtime-config-wal.html#GUC-WAL-LEVEL)). Логическое декодирование это процесс извлечения всех постоянных изменений таблиц базы ([logical decoding](https://www.postgresql.org/docs/17/logicaldecoding-explanation.html#LOGICALDECODING-EXPLANATION-LOG-DEC)).

### LSN

LSN это позиция в WAL: внутри 64-битное целое, байтовое смещение в потоке журнала. В тексте он печатается двумя шестнадцатеричными числами через косую черту, например `16/B374D848` ([тип pg_lsn](https://www.postgresql.org/docs/17/datatype-pg-lsn.html)). В событии Debezium тот же LSN приходит как обычное число ([события](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-create-events)).

### Слот

Логический слот помнит, до какой позиции читатель получил данные, и не даёт серверу удалить нужный ему WAL. В документации это прямое предупреждение: пока слот существует, нужные ему WAL и строки системных каталогов не удаляются, даже если к слоту никто не подключён ([replication slots](https://www.postgresql.org/docs/17/logicaldecoding-explanation.html#LOGICALDECODING-REPLICATION-SLOTS)). В представлении `pg_replication_slots` две позиции: `restart_lsn` это самый старый WAL, который ещё может понадобиться читателю, `confirmed_flush_lsn` это позиция, до которой читатель подтвердил получение ([pg_replication_slots](https://www.postgresql.org/docs/17/view-pg-replication-slots.html)).

Предел на удерживаемый WAL задаёт `max_slot_wal_keep_size`; значение по умолчанию `-1` значит «без ограничения» ([параметр](https://www.postgresql.org/docs/17/runtime-config-replication.html#GUC-MAX-SLOT-WAL-KEEP-SIZE)). Число слотов ограничено `max_replication_slots` и меняется только перезапуском ([параметр](https://www.postgresql.org/docs/17/runtime-config-replication.html#GUC-MAX-REPLICATION-SLOTS)).

### Publication и pgoutput

Publication это набор изменений одной или нескольких таблиц; она может охватывать таблицы схемы целиком ([logical replication, publication](https://www.postgresql.org/docs/17/logical-replication-publication.html#LOGICAL-REPLICATION-PUBLICATION)). `pgoutput` это стандартный выходной плагин встроенной логической репликации ([протокол](https://www.postgresql.org/docs/17/protocol-logical-replication.html#PROTOCOL-LOGICAL-REPLICATION)); Debezium 3.5 читает этот поток как нативный режим PostgreSQL ([Debezium, pgoutput](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-pgoutput)).

### REPLICA IDENTITY

Настройка таблицы решает, что попадёт в WAL о старой строке при `UPDATE` и `DELETE`. `DEFAULT` пишет старые значения только колонок первичного ключа, `FULL` пишет все колонки, `NOTHING` ничего ([ALTER TABLE](https://www.postgresql.org/docs/17/sql-altertable.html#SQL-ALTERTABLE-REPLICA-IDENTITY)). Debezium по умолчанию кладёт в событие прежние значения только колонок первичного ключа, а в `UPDATE` только тех из них, что изменились ([Debezium, REPLICA IDENTITY](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-replica-identity)); значит, полный `before` требует `FULL`.

### Событие Debezium

Поля по документации Debezium 3.5 ([события](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-create-events)):

- `op`: `c` создание, `u` изменение, `d` удаление, `r` чтение (только у снимков); есть ещё `t` и `m`.
- `before` и `after`: состояние строки до и после изменения.
- `source.lsn`: позиция операции в журнале БД. `source.sequence`: строка с JSON-массивом из двух LSN, последнего закоммиченного и текущего; любое из них может быть null.
- `ts_ms`: время, когда коннектор обработал событие, а не время коммита в БД.

### Снимок, heartbeat, сигналы, tombstone, decimal

- `snapshot.mode=initial` (значение по умолчанию): коннектор делает снимок базы, если топика с offsets в Kafka нет ([снимки](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-snapshots)).
- `heartbeat.interval.ms`: по умолчанию 0, то есть выключен. Heartbeat позволяет коннектору отправлять базе свежий LSN, чтобы она освобождала WAL при редких изменениях отслеживаемых таблиц ([параметр](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-heartbeat-interval-ms)).
- Сигналы идут через таблицу из `signal.data.collection` (имя вида `схема.таблица`); так запускается, например, инкрементальный снимок ([параметр](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-signal-data-collection), [запуск снимка](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-triggering-an-incremental-snapshot)).
- `tombstones.on.delete` (по умолчанию `true`) решает, идёт ли после события удаления tombstone ([параметр](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-tombstones-on-delete)).
- `decimal.handling.mode=double` отдаёт числа типом `double` и может потерять точность ([параметр](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-property-decimal-handling-mode)).

### Слот и доставка

Документация Debezium предупреждает: слот хранит весь WAL, нужный коннектору, даже пока коннектор не работает, поэтому слот надо мониторить ([настройка слота](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#_configuring_replication_slot)). При штатной работе страница обещает exactly once, при сбоях доставка at-least-once, «как и в Kafka» ([когда что-то идёт не так](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-when-things-go-wrong)); после падения процесса Connect замена задач может выпустить часть тех же событий снова, дубликаты можно отсекать по LSN ([падение процесса Connect](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-kafka-connect-process-crashes)). Проект считает доставку at-least-once всегда и на большее не опирается.

## Как сделано у нас

### Источник: настройки PostgreSQL

Версии: PostgreSQL 17 (`docker/compose.yaml:59` (`postgres`)), Debezium 3.5 (`docker/connect/Dockerfile:1` (`debezium`)).

| Что | Где | Зачем |
|---|---|---|
| `wal_level=logical`, слотов не больше четырёх | `docker/compose.yaml:62` (`wal_level`), тот же файл и строка (`max_replication_slots`) | без `logical` слот не создать |
| роль коннектора с правом `replication` | `oltp/init/01-debezium.sh:13` (`replication`) | коннектор читает поток репликации |
| publication на всю схему | `oltp/init/01-debezium.sh:21` (`shop_publication`) | таблица, созданная миграцией позже, сразу входит в publication; в Kafka она пойдёт, когда её добавят в `table.include.list` (`connect/shop-connector.json:16` (`table.include.list`)), см. [руководство](../guides/add-source-table.md) |
| `REPLICA IDENTITY FULL` на всех семи таблицах | `oltp/migrations/001_schema.sql:98` (`customers`), `oltp/migrations/001_schema.sql:101` (`orders`) | `before` заполнен целиком, [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables) |
| служебная таблица сигналов | `oltp/migrations/002_debezium_signal.sql:15` (`shop_publication`) | сигнал идёт по WAL как обычное изменение, [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table) |

`max_slot_wal_keep_size` в конфигурации не задан, значит действует `-1`, без предела (так же сказано в [runbook](../../../docs/runbooks/slot-wal-growth.md)).

### Коннектор: `connect/shop-connector.json`

| Строка | Ключ | Смысл |
|---|---|---|
| `connect/shop-connector.json:12` (`pgoutput`) | `plugin.name` | плагин декодирования |
| `connect/shop-connector.json:17` (`snapshot.mode`) | `snapshot.mode` | `initial`: первый снимок при первом запуске |
| `connect/shop-connector.json:18` (`heartbeat.interval.ms`) | `heartbeat.interval.ms` | heartbeat включён, интервал 10 секунд |
| `connect/shop-connector.json:19` (`signal.data.collection`) | `signal.data.collection` | таблица `cdc.debezium_signal` |
| `connect/shop-connector.json:20` (`tombstones.on.delete`) | `tombstones.on.delete` | `false`: после удаления только событие `d`, без tombstone |
| `connect/shop-connector.json:21` (`decimal.handling.mode`) | `decimal.handling.mode` | `double`, деньги идут по проводу числом |
| `connect/shop-connector.json:24` (`value.converter`) | `value.converter` | JSON без реестра схем, [ADR-012](../../../DECISIONS.md#adr-012-no-schema-registry) |

Остальные ключи: `topic.prefix` даёт топики `oltp.shop.<таблица>` (`connect/shop-connector.json:11` (`topic.prefix`)), `publication.name` и `slot.name` указывают на publication из `01-debezium.sh` и слот `shop_slot` (`connect/shop-connector.json:13` (`publication.name`), `connect/shop-connector.json:14` (`shop_slot`)). Параметры подтверждены по файлу; `state` коннектора показывает `make connector-status`, вывод в [уроке 4](04-kafka.md).

### Событие: что обещает контракт

`contracts/cdc-envelope.schema.json` описывает событие в том виде, в каком его читает bronze. Вот выдержка события из фикстуры `tests/fixtures/envelopes/orders_u.json` (id заменены, поля сокращены, остальное опущено):

```json
{"before": {"order_id": "order-1", "order_status": "shipped", ...},
 "after":  {"order_id": "order-1", "order_status": "delivered", ...},
 "source": {"sequence": "[\"1110586632\",\"1110641816\"]", "lsn": 1110641816, ...},
 "op": "u", "ts_ms": 1790105098477, ...}
```

Поля из урока в контракте: `op` (`contracts/cdc-envelope.schema.json:8` (`op`)), принимает `c`, `u`, `d`, `r`, значения `t` и `m` нет; `ts_ms` (`contracts/cdc-envelope.schema.json:9` (`ts_ms`)), `source.lsn` (`contracts/cdc-envelope.schema.json:16` (`lsn`)), `source.sequence` (`contracts/cdc-envelope.schema.json:17` (`sequence`)). У строки инкрементального снимка `lsn` пуст ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table), тест `tests/unit/test_envelope.py:69` (`test_incremental_snapshot_read_has_no_lsn`)). Bronze хранит `source.sequence` как есть, silver пока сортирует по `lsn` ([ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)).

Ключ записи Kafka это колонки первичного ключа в порядке контракта: для заказа `{"order_id": "..."}`. Это проверяет `tests/unit/test_envelope.py:54` (`test_kafka_key_is_the_primary_key_in_order`). Одинаковый ключ даёт одну партицию, поэтому изменения одного заказа читаются по порядку ([interview notes, вопрос 1](../../../docs/interview-notes.md#kafka-and-cdc)).

### Деньги при `decimal.handling.mode: double`

Официальная документация предупреждает, что `double` может потерять точность. Проект принял это осознанно ([ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)): альтернативы `precise` (байты в base64, нечитаемые в инструментах) и `string`; `double` остаётся, потому что отпечатки строк сходятся до двух знаков. По контракту на проводе `number`, в silver `decimal(10,2)` (`contracts/silver/order_items.json:15` (`price`); таблица пар типов `contracts/README.md:29` (`decimal.handling.mode`)). `double` есть только на проводе и в тексте JSON в bronze; silver и витрины хранят деньги в `decimal`. `reconcile` сравнивает суммы decimal, а отпечаток строк сверяет значения по масштабу контракта ([evidence, ADR-020](../../../docs/evidence.md#adr-020-row-fingerprints)).

## Что будет, если

### Коннектор стоит долго

Слот не двигается, PostgreSQL держит весь WAL с последней подтверждённой позиции, а `max_slot_wal_keep_size` не ограничен. Диск виртуальной машины заполняется молча. В проекте на это стоят алерты `SlotWalRetainedHigh` и `SlotWalHeldIdle`, шаги разбора в [runbook slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md), прогон остановки на 30 минут в сценарии [6](../../../docs/failure-scenarios.md#6-connector-stopped-for-30-minutes-wal-growth). Слот не удаляют ради места: новый слот начнёт с текущего LSN, события между ними потеряны, это решение владельца.

### Жёсткая остановка Connect

После `docker kill` Connect не успевает записать последние offsets (раз в 60 секунд, [урок 4](04-kafka.md)), и часть событий приходит второй раз с тем же LSN. Данные не теряются: silver при слиянии игнорирует равный LSN. Числа живого прогона и запрос: [сценарий 2b](../../../docs/failure-scenarios.md#2b-kafka-connect-killed).

### REPLICA IDENTITY не та

Если убрать `FULL` и оставить `DEFAULT`, `before` в событии `UPDATE` будет пуст или будет содержать только `order_id`: раздел про REPLICA IDENTITY и пример update events в документации Debezium 3.5 расходятся ([REPLICA IDENTITY](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-replica-identity), [update events](https://debezium.io/documentation/reference/3.5/connectors/postgresql.html#postgresql-update-events)); на стенде это не проверялось. По [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables) мягкие удаления переживут `DEFAULT`, потому что им нужен только ключ; разбор поздних событий и ответ на вопрос «как строка выглядела до изменения» не переживут. Обратная сторона `FULL`: каждый `UPDATE` пишет в WAL всю старую строку, WAL и давление на слот растут, запасной план в ADR-018 это `FULL` только на `orders`. Отдельного теста на `DEFAULT` в проекте нет: настройка задана миграцией (`oltp/migrations/001_schema.sql:101` (`orders`)), а [фикстура](../../../tests/fixtures/envelopes/orders_u.json) показывает заполненный `before`.

## Команды на чтение

Все команды только читают. SQL выполняется в `make psql`; эта сессия идёт от владельца базы с правом записи (`Makefile:84` (`psql`)), поэтому первой командой выполните `set default_transaction_read_only = on;`: случайная запись будет отклонена. Вывод снят со стенда 04.12.2026 в 17:04 UTC и устаревает, числа из него в тексте не повторяются.

`show wal_level;` дал `logical` (04.12.2026 17:04 UTC).

`select slot_name, plugin, slot_type, active, restart_lsn, confirmed_flush_lsn, pg_current_wal_lsn() from pg_replication_slots;`

```
04.12.2026 17:04 UTC
-[ RECORD 1 ]-------+-----------
slot_name           | shop_slot
plugin              | pgoutput
slot_type           | logical
active              | t
restart_lsn         | 0/6FADA4E0
confirmed_flush_lsn | 0/6FB1FF40
pg_current_wal_lsn  | 0/6FB298E0
```

`select pubname, schemaname, tablename from pg_publication_tables;`

```
04.12.2026 17:04 UTC
     pubname      | schemaname |    tablename
------------------+------------+-----------------
 shop_publication | shop       | customers
 shop_publication | cdc        | debezium_signal
 shop_publication | shop       | order_items
 shop_publication | shop       | orders
 ...
(8 rows)
```

`select relname, relreplident from pg_class where relnamespace = 'shop'::regnamespace and relkind = 'r';`

```
04.12.2026 17:04 UTC
   relname   | relreplident
-------------+--------------
 customers   | f
 order_items | f
 orders      | f
 ...
(7 rows)
```

## Упражнение с записью

Только описание: запуск пишет в источник и Kafka, поэтому нужно явное согласие владельца стенда на каждый запуск. `make cdc-snapshot` (`Makefile:115` (`cdc-snapshot`)) вызывает `connect/snapshot.sh`. Для всех таблиц из `table.include.list` или для списка `TABLES="shop.orders"` скрипт вставляет в `cdc.debezium_signal` строку типа `execute-snapshot` с `"type": "incremental"` (`connect/snapshot.sh:30` (`execute-snapshot`), `connect/snapshot.sh:22` (`incremental`)). Что это пишет и к чему ведёт ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)):

- в источник: одна строка сигнала, а затем коннектор сам пишет пару watermark-строк на каждый блок в ту же таблицу; чистки этих строк нет;
- в Kafka: события `op = "r"` с пустым `lsn`, рядом с живым потоком; слот и offsets не трогаются. Строки сигнала и все watermark-строки уходят ещё и в топик `oltp.cdc.debezium_signal` (`docs/evidence.md:724` (`Debezium`), `connect/register.sh:25` (`signaling`)); bronze его не читает, шаблон подписки `oltp.shop.*`;
- в bronze они попадают как лишние события, что допустимо контрактом at-least-once; silver заменяет строку с пустым `_last_lsn` любым следующим событием.

Предел: если silver уже хранит потоковый LSN ключа, снимок строку не изменит, поэтому после потери событий устаревшие ключи обновятся только при их следующем изменении (там же).

Как убрать за собой: откатить нечем, событий из Kafka и bronze не удаляют, bronze допускает их по контракту. Служебные строки в `cdc.debezium_signal` остаются, удалять их руками нельзя без отдельного согласия владельца стенда (`DELETE` относится к операциям с blast radius). Прогресс снимка: `make logs S=kafka-connect`, строки про `incremental snapshot`.

## Самопроверка

До запуска команд предскажите:

1. Каким будет `wal_level` и какой `plugin` у слота. Сверка: `logical` и `pgoutput`; без `logical` слот создать нельзя.
2. В каком порядке стоят `restart_lsn`, `confirmed_flush_lsn` и `pg_current_wal_lsn()`. Сверка: сравните шестнадцатеричные числа слева направо; ожидается `restart_lsn` не больше `confirmed_flush_lsn`, а тот не больше текущей позиции. Если разрыв с текущей позицией большой и растёт, читатель отстаёт.
3. Какие таблицы в publication: семь таблиц `shop` и одна служебная; и сколько из них с `relreplident = f`. Сверка: `f` значит `FULL`, `d` значит `DEFAULT`.
4. Что покажет `make connector-status` (вывод в [уроке 4](04-kafka.md)), если коннектор упал: `state` `FAILED` у коннектора или задачи (шаги разбора в [runbook connector-failed](../../../docs/runbooks/connector-failed.md)).

## Вопросы

1. Почему слот на PostgreSQL опасен для диска, что значит `max_slot_wal_keep_size = -1` и какие алерты стоят в проекте?
2. Чем отличаются `REPLICA IDENTITY DEFAULT` и `FULL`, что получает Debezium в `before` в каждом случае и чем проект платит за `FULL`? ([interview notes, вопрос 4](../../../docs/interview-notes.md#kafka-and-cdc))
3. Для чего в событии `source.lsn` и `source.sequence` и почему у строки инкрементального снимка `lsn` пуст?
4. Что случится с данными после `docker kill` Kafka Connect и почему silver не получит дублей? ([interview notes, вопрос 5](../../../docs/interview-notes.md#kafka-and-cdc))
5. Зачем проект оставил `decimal.handling.mode: double`, какой риск у этого и где в проекте деньги получают точный тип?

## Ссылки

- Справочник: [выполнение и D10](../architecture/runtime.md), [глоссарий](../start/glossary.md), [руководства](../guides/index.md)
- Документы репозитория: [ARCHITECTURE](../../../ARCHITECTURE.md), [OPERATIONS](../../../OPERATIONS.md), [DECISIONS](../../../DECISIONS.md), [контракты](../../../contracts/README.md), [failure scenarios](../../../docs/failure-scenarios.md), [interview notes](../../../docs/interview-notes.md)
- Runbooks: [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md), [connector-failed](../../../docs/runbooks/connector-failed.md)
- Дальше: [урок 4, Kafka](04-kafka.md)
