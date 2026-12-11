# Сквозные концепции { #cross-cutting-concepts }

Глава 8 arc42: гарантии доставки, мягкие удаления, контракты и quarantine, время бизнеса и время обработки, идемпотентность. Аудитория: инженеры данных.

Каждый раздел объясняет одну идею и указывает место, где лежат факты. Термины вроде LSN, bronze или quarantine есть в [глоссарии](../start/glossary.md).

## Гарантии доставки { #delivery-guarantees }

Конвейер это доставка at-least-once плюс идемпотентные приёмники. «Effectively-once» в этом справочнике значит только одно: итоговое состояние silver равно источнику. Это не транзакционная гарантия exactly-once от начала до конца ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

- Debezium и Kafka могут доставить событие дважды, а Spark может заново прогнать микропакет после сбоя. Bronze это журнал, где такие повторы допускаются и считаются ([ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)).
- Гарантия отсутствия дублей живёт в silver: одна строка на ключ, побеждает самое новое изменение.
- У гарантии есть предпосылки: хранение Kafka и слот репликации должны пережить любой простой потребителя, у источника один писатель на ключ, а восстановленный checkpoint должен соответствовать своей таблице. Полные условия в [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once).
- Silver коммитит таблицу за таблицей, поэтому читатель может увидеть `order_items` уже слитым, а `orders` ещё нет. Витрины gold согласованы между собой на один прогон dbt, а не на один запрос ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)).

Метка: bronze без повторного или пропущенного offset после kill Spark: **Measured**, 2026-10-07 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [разбор сценария 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch)). Silver, равный Postgres по строкам, ключам и суммам decimal: **Measured**, 2026-10-29 ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). Потеря checkpoint silver на живых таблицах: **Not proven**, её покрывает только юнит-тест ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).

## Мягкие удаления { #soft-deletes }

Удаление в источнике не убирает строку в silver. Silver ставит `_is_deleted = true`, оставляет последние значения и обновляет только `_is_deleted`, `_last_lsn` и `_updated_at` ([ADR-009](../../../DECISIONS.md), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)). Колонка называется не `_deleted`, потому что Iceberg резервирует это имя.

Фильтрует потребитель. Модели staging сохраняют удалённые строки с флагом `is_deleted`, и каждая модель ниже решает сама ([dbt/README.md](../../../dbt/README.md)). Живая строка в silver это `where not _is_deleted` ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).

Метка: **Verified** тестом dbt `dbt/tests/assert_gold_has_no_deleted_entities.sql` и юнит-тестом `tests/unit/test_dbt_soft_delete.py`.

## Контракты и quarantine { #contracts-and-quarantine }

Bronze хранит payload как JSON-текст, поэтому смена схемы в источнике никогда не останавливает приём ([ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text)). Типы применяются в silver из одной JSON Schema на таблицу, которая задаёт тип на проводе и тип в silver ([contracts/README.md](../../../contracts/README.md), [ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)).

Событие, которое не может стать строкой, попадает в `silver.quarantine` с причиной, одна строка на запись Kafka, и не повторяется. Причины и восстановление после исправления контракта описаны в [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert). Поле, которого контракт не знает, игнорируется, ошибкой не считается. Сгенерированные страницы контрактов лежат в [Data contracts](../reference/contracts.md).

Деталь, которая выглядит как противоречие: деньги это `decimal` в silver, но коннектор отправляет их как `double` на проводе. Порядок такой: разобрать тип на проводе, затем привести к типу silver ([ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)).

Метка: quarantine **Measured**, одна битая запись дала одну строку quarantine, остальной пакет слился, 2026-10-23 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [разбор сценария 7](../../../docs/failure-scenarios.md#7-corrupted-event-in-topic)). Смена схемы вживую (новая колонка источника) **Not proven** вживую ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)); её покрывают юнит-тесты Spark ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).

## Время бизнеса и время обработки { #business-time-and-processing-time }

В данных два времени, и смешивать их нельзя.

- **Время бизнеса** это `order_purchase_timestamp`. Каждая дата в витринах это дата покупки. Реплей сдвигает все даты на одну константу, так что последняя покупка полной истории попадает на день начальной загрузки; данные кончаются раньше, потому что реплей проиграл не всё ([определения метрик dbt](../../../dbt/models/docs.md), `purchase_date`; [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)).
- **Время обработки** это `_updated_at` в silver (`updated_at` в staging): когда silver слил строку, а не когда что-то случилось в магазине ([dbt/README.md](../../../dbt/README.md)).

Наивные метки времени источника сохраняют локальный смысл: silver хранит их как `timestamp_ntz` и не выдумывает часовой пояс ([ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)). `mart_daily_sales` инкрементальна по дате покупки и использует водяной знак времени обработки только для поиска дат, которые нужно пересчитать ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)). Определения GMV, AOV и других метрик в странице [Бизнес-метрики](../data/metrics.md).

## Идемпотентность { #idempotency }

Повтор шага не должен менять результат. Где это выполняется в платформе:

| Шаг | Почему повтор безопасен | Где |
|---|---|---|
| Микропакет bronze | закоммиченная эпоха пропускается при рестарте; повторы, пришедшие как новые записи Kafka, сохраняются и считаются | [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge) |
| Слияние silver | по первичному ключу, под защитой `_last_lsn`; равный или меньший LSN ничего не меняет | [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table) |
| Quarantine | одна строка на `(topic, partition, offset)`, поэтому повторный пакет ничего не добавляет | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert) |
| Сборка dbt | таблицы заменяются на каждый прогон; `mart_daily_sales` заменяет целые даты покупки | [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart) |

Метки: слияние silver **Verified** тестом `tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing` и **Measured** сценарием 10b, где повторное слияние оставило silver равным Postgres, 2026-11-06 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [разбор сценария 10b](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables)). Quarantine **Measured**, 2026-10-23: одна битая запись осталась одной строкой quarantine после второго слияния ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), сценарий 7). Сборка dbt **Verified** для инкрементальной витрины тестом dbt `dbt/tests/assert_mart_daily_sales_matches_full_recompute.sql`.

Два случая выглядят как исключения, но ими не являются:

- Реплеер может намеренно повторить одинаковый UPDATE. Postgres всё равно пишет новую версию кортежа, поэтому Debezium выдаёт второе событие, новую запись WAL со своим LSN ([`oltp/replayer/replay.py`](../../../oltp/replayer/replay.py), комментарий у ветки дубликата). Этот LSN новее сохранённого, поэтому защита слияния его пропускает, и silver перезаписывает строку теми же значениями с новым `_updated_at` ([`merge_sql`](../../../streaming/spark_jobs/silver_upsert.py)). Результат тот же, строка тронута. Повтор того же события (тот же LSN, например Debezium отправил его заново после жёсткой остановки) это случай без изменений ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).
- У строки, прочитанной инкрементальным снимком, LSN нет. Защита (`s._last_lsn > t._last_lsn`) для неё ложна, поэтому снимок не меняет ни одну строку, которая уже хранит LSN, новее или старше, и заполняет только ключи, которых в silver нет или которые хранятся без LSN. Повторное чтение такой строки снимком перезаписывает её теми же значениями ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once), [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)).

## Источники { #sources }

- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [contracts/README.md](../../../contracts/README.md)
- [DECISIONS, ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)
- [dbt metric definitions](../../../dbt/models/docs.md)
- [dbt/README.md](../../../dbt/README.md)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS, ADR-009](../../../DECISIONS.md)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [failure scenarios](../../../docs/failure-scenarios.md)
