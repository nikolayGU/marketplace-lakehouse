# Строительные блоки { #building-blocks }

Глава 5 arc42: контейнеры платформы и внутреннее устройство потоковой задачи и задачи silver. Аудитория: инженеры данных и платформы.

## Контейнеры (D02) { #container-view-d02 }

[![D02, контейнеры платформы](../diagrams/d02-containers/enterprise.svg)](../diagrams/d02-containers/enterprise.svg)

[Факты за схемой](../diagrams/d02-containers/facts.md).

## Компоненты задач Spark (D03) { #component-view-of-the-spark-jobs-d03 }

[![D03, компоненты задач bronze и silver](../diagrams/d03-components/enterprise.svg)](../diagrams/d03-components/enterprise.svg)

[Факты за схемой](../diagrams/d03-components/facts.md).

D03 раскрывает два контейнера Spark из D02 до модулей и функций. Обе задачи строят сессию Iceberg через один и тот же модуль каталога, а задача silver ещё загружает контракты JSON Schema, которые типизируют колонки. Задача Airflow, запускающая слияние, нарисована как вызывающая сторона. Не нарисовано и указано в [разделе Gaps фактов D03](../diagrams/d03-components/facts.md#gaps): у задачи silver нет эндпоинта Prometheus (слушатель есть только у задачи bronze).

## Как читать контейнеры { #how-to-read-the-containers }

У каждого контейнера одна работа и одно место в потоке ([README, Stack](../../../README.md#stack) перечисляет работу каждого компонента и отвергнутую альтернативу).

| Блок | Ответственность | Кто пишет | Решение |
|---|---|---|---|
| PostgreSQL `shop` | источник истины, семь таблиц | реплеер | [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay), [ADR-002](../../../DECISIONS.md) |
| Debezium на Kafka Connect, Kafka | превратить WAL в один топик с ключами на каждую таблицу | Debezium | [ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker), [ADR-018](../../../DECISIONS.md#adr-018-replica-identity-full-on-the-source-tables) |
| Bronze (`bronze.cdc_events`) | сырой журнал только на добавление, каждое событие | потоковая задача Spark | [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), [ADR-008](../../../DECISIONS.md#adr-008-bronze-keeps-the-payload-as-json-text) |
| Silver | типизированное текущее состояние, одна строка на ключ, мягкие удаления, quarantine | `silver_upsert` | [ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table), [ADR-010](../../../DECISIONS.md#adr-010-silver-layout-orders-merge-on-read-the-rest-copy-on-write) |
| Gold | staging, промежуточные модели и витрины | dbt на Trino | [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart) |
| Lakekeeper и MinIO | каталог Iceberg REST и объектное хранилище под всеми тремя слоями | н/д | [ADR-005](../../../DECISIONS.md#adr-005-catalog-jdbc-first-rest-as-should-have) |
| Airflow | пакетное расписание: слияние silver, dbt, проверки, обслуживание; не поток | н/д | [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator) |
| Prometheus и Grafana | лаг, свежесть, сбои, правила алертов | экспортёры | [ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources) |
| Superset и Grafana (BI) | читают только gold | н/д | [ADR-027](../../../DECISIONS.md#adr-027-superset-as-the-bi-layer-with-an-mcp-endpoint), [ADR-028](../../../DECISIONS.md#adr-028-read-only-bi-access-catalog-lake_ro-and-trino-file-based-access-control) |

Таблица слоёв с ключом идемпотентности каждого слоя остаётся в [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).

## Потоковый bronze и silver словами { #streaming-bronze-and-silver-in-words }

Внутреннее устройство двух задач Spark по одному абзацу на каждую; те же задачи как модули показаны в D03 выше. Шаги описаны в [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункты 3 и 4.

**Bronze (`bronze_cdc_ingest`)** это один долгоживущий потоковый запрос (микропакеты по 20 с), который подписан на все топики `oltp.shop.*` и добавляет сырые конверты. Бизнес-логики в нём нет, поэтому у него нет причин падать из-за содержимого. После сбоя он продолжает со своего checkpoint ([OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)). Метка: **Implemented**, запрос в [`streaming/spark_jobs/bronze_cdc_ingest.py`](../../../streaming/spark_jobs/bronze_cdc_ingest.py) и триггер 20 с в [`streaming/spark_jobs/settings.py:25`](../../../streaming/spark_jobs/settings.py); продолжение с checkpoint: **Measured**, 2026-10-07 ([evidence, Status](../../../docs/evidence.md#status)).

**Silver (`silver_upsert`)** это короткая задача, которую запускает Airflow. Она читает снимки bronze, закоммиченные после прошлого запуска, и для каждой таблицы разбирает данные по контракту, отправляет в quarantine то, что не может типизировать, оставляет самое новое событие на ключ и сливает с защитой по LSN. Затем завершается ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). Разделение на потоковую и пакетную задачу и причина описаны в [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge).

Метки: bronze после kill Spark: **Measured**, 2026-10-07, ни повторного, ни пропущенного offset ([evidence, Status](../../../docs/evidence.md#status), [scenario 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch)). Silver: **Measured**, 2026-10-29: `make reconcile` совпадает с Postgres по строкам, ключам и суммам decimal для всех семи таблиц ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)). Чтение BI только gold: **Measured**, 2026-10-29 ([evidence, Trino access control](../../../docs/evidence.md#trino-access-control)).

## Источники { #sources }

- [ARCHITECTURE](../../../ARCHITECTURE.md)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [README, Stack](../../../README.md#stack)
- [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS](../../../DECISIONS.md)
- [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together)
