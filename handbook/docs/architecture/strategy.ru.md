# Стратегия решения { #solution-strategy }

Глава 4 arc42: семь ключевых решений на одной короткой странице, у каждого ссылка на его ADR. Аудитория: интервьюеры и инженеры, которым нужны доводы перед деталями.

Каждая строка это решение и причина одним предложением. Контекст, альтернативы и последствия лежат в ADR, а измерения за решениями в [evidence, Decision measurements](../../../docs/evidence.md#decision-measurements).

1. **Реплеить реальные данные как реальные транзакции.** Синтетические генераторы дают бессмысленные дашборды, поэтому история Olist загружена в PostgreSQL (80% пакетно), а последние 20% реплеятся командами INSERT, UPDATE и DELETE. [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)
2. **Change data capture из WAL.** Опрос по `updated_at` пропускает удаления, а Kafka хранит долговечный буфер, который можно перечитать ([README, Stack](../../../README.md#stack)). У логового CDC нет своего ADR; довод изложен в [interview notes, question 4](../../../docs/interview-notes.md#kafka-and-cdc). `REPLICA IDENTITY FULL` делает так, что один конверт UPDATE показывает, что изменилось. [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables), [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker)
3. **Сырой bronze только на добавление, типизированный silver.** Bronze хранит нагрузку как JSON-текст, поэтому смена схемы выше по потоку никогда не останавливает приём. Типы применяются в silver по контрактам. [ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text), [ADR-020](../../../DECISIONS.md#adr-020-silver-contracts-and-timestamp-types)
4. **Поток в bronze, пакетный MERGE в silver.** MERGE, запущенный прямо из потокового запроса, ненадёжен на Iceberg, поэтому сливает отдельная короткая задача (`AvailableNow`, каждые 5 минут). Гарантия «без дублей» живёт в silver, не в bronze. Метка: **Implemented**, расписание раз в 5 минут в [`airflow/dags/silver_upsert.py`](../../../airflow/dags/silver_upsert.py) и `Trigger.AvailableNow` в [`streaming/spark_jobs/silver_upsert.py`](../../../streaming/spark_jobs/silver_upsert.py); silver, равный Postgres: **Measured**, 2026-10-29 ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
5. **Доставка at-least-once плюс идемпотентные приёмники.** Проверяется конечное состояние, а не путь: повторы ожидаются и гасятся ключом и защитой по LSN. Метка: **Verified** для повтора пакета тестом [`tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing`](../../../tests/unit/test_silver_upsert.py); **Measured**, 2026-10-07, для повторов после `docker kill` контейнера Connect: 253 события пришли дважды, все погашены ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)). [ADR-007, On duplicates](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
6. **Gold производный и пересобираемый.** dbt на Trino строит таблицы в каждом прогоне после каждого слияния silver; восстановление gold это пересборка из silver. [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)
7. **Профили compose как стратегия памяти.** На ноутбуке в 16 ГБ сервисы работают группами, которые запускают намеренно (правило ADR-016: никогда все сразу), а то, что оставлено за бортом, названо, а не скрыто. [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)

Та же история в виде ответа на собеседовании: [interview notes, System design](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state). Полный список ADR: [Decisions](decisions.md).

## Источники { #sources }

- [DECISIONS](../../../DECISIONS.md)
- [README, Stack](../../../README.md#stack)
- [evidence, Decision measurements](../../../docs/evidence.md#decision-measurements)
- [interview notes, System design](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
