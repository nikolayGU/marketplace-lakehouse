# Архитектура за 5 минут

Одна картинка и несколько абзацев: из каких частей состоит платформа и в каком порядке данные проходят через них. Читатель: новичок, ученик, бизнес-аналитик перед главами arc42.

## Схемы

Сначала весь путь одной картинкой: заказ идёт от PostgreSQL до дашборда, а silver сверяется с источником.

[![D22, путь заказа от PostgreSQL до дашборда и сверка silver с источником](../diagrams/d22-overview/enterprise.svg)](../diagrams/d22-overview/enterprise.svg)

Две следующие схемы подробные, их удобнее открыть по клику в полном размере. Первая показывает то, что вокруг платформы: кто с ней работает и откуда берутся данные.

[![D01, контекст системы](../diagrams/d01-context/enterprise.svg)](../diagrams/d01-context/enterprise.svg)

Вторая то, что внутри: контейнеры платформы и связи между ними.

[![D02, контейнеры платформы](../diagrams/d02-containers/enterprise.svg)](../diagrams/d02-containers/enterprise.svg)

Источники узлов и связей: [схемы справочника](../diagrams/index.md). Схема самого репозитория со стрелками и подписями: [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram).

## Путь данных по слоям

Читайте абзацы слева направо: источник, поток изменений, три слоя озера, потребители. Подробности каждого шага в [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), а таблица слоёв в [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).

**Источник.** Реплеер загружает датасет Olist в PostgreSQL, схема `shop`, и сдвигает все даты на одну константу: последняя покупка полной истории приходится на день начальной загрузки. Сразу грузится только часть истории (`oltp/replayer/settings.py:30` (`replay_initial_share`), по умолчанию 0,8), остаток он проигрывает на виртуальных часах как настоящие `INSERT`, `UPDATE` и `DELETE`: заказ создан, одобрен, отправлен, доставлен, отменён. Реплей проиграл не всю историю, поэтому данные кончаются раньше: на этом стенде последняя покупка 2026-07-18 (`select max(order_purchase_timestamp) from gold.fct_orders` через `lake_ro`, 11.12.2026; пока реплей не идёт, число стоит). Это даёт реалистичный поток изменений без своего магазина. Кто и что находится вокруг платформы: [глава 3, контекст](../architecture/context.md).

**Поток изменений.** Debezium читает журнал WAL через логический слот репликации и кладёт каждое изменение в Kafka, по одному топику на таблицу, с ключом по первичному ключу. Это не нагружает источник запросами и ловит удаления, которые опрос по `updated_at` пропустил бы ([README, Stack](../../../README.md#stack), [interview notes](../../../docs/interview-notes.md#kafka-and-cdc)). Доставка здесь at-least-once: после сбоя событие может прийти повторно. Термины CDC, WAL, slot, offset разобраны в [глоссарии](glossary.md).

**Bronze.** Непрерывно работающее задание Spark Structured Streaming читает топики микропакетами и дописывает сырые конверты в Iceberg-таблицу `bronze.cdc_events`. Полезная нагрузка остаётся строкой JSON, поэтому изменение схемы в источнике не ломает приём. Bronze только дописывается и сознательно допускает дубли: это журнал, а не итоговое состояние. Устройство задания: [глава 5, строительные блоки](../architecture/building-blocks.md).

**Silver.** Короткое задание Spark запускается из Airflow по расписанию, читает новое из bronze, разбирает события по контрактам, неразбираемые отправляет в `silver.quarantine`, оставляет по одной строке на ключ и делает `MERGE INTO` в таблицу silver. Строка обновляется, только если хранимый `_last_lsn` пуст (строка снимка без LSN) или меньше пришедшего. Поэтому повтор пакета и запоздалое событие ничего не меняют. Удаления мягкие: строка остаётся с `_is_deleted = true`, а фильтрует потребитель. Как это идёт во времени: [глава 6, runtime](../architecture/runtime.md); почему так: [глава 8, сквозные понятия](../architecture/concepts.md).

**Gold.** dbt на Trino после каждого слияния в silver строит staging-представления, промежуточные модели и витрины (`fct_*`, `dim_*`, `mart_*`). Запуск идёт по Asset `lake.silver`, который публикует задача `merge` после слияния. Тесты dbt идут вместе со сборкой. Даты витрин считаются от времени покупки заказа, а не от времени обработки. Определения метрик: [dbt/models/docs.md](../../../dbt/models/docs.md).

**Потребители.** Superset и Grafana читают только витрины gold через отдельный каталог `lake_ro`, не silver ([README, What is proven](../../../README.md#what-is-proven)).

**Вокруг потока.** Каталог таблиц Iceberg ведёт Lakekeeper (REST), файлы лежат в MinIO. Prometheus и Grafana следят за задержкой, свежестью и отказами. DAG `dq_checks` каждые 15 минут сверяет источник, silver и gold. Какие контейнеры живут вместе и сколько памяти им нужно: [глава 7, развёртывание](../architecture/deployment.md); как проверяется корректность: [глава 10, качество](../architecture/quality.md).

## Что такое «effectively-once» здесь

Effectively-once в проекте означает конечное состояние silver, равное источнику. Механизм: доставка at-least-once плюс идемпотентные приёмники. Это не транзакционная гарантия от начала до конца. Silver совпадает с источником при условиях: Kafka и слот репликации живут дольше любого простоя читателя, у каждого ключа один писатель, восстановленный checkpoint Spark соответствует своей таблице. Условия и измеренные случаи: [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once), [глава 8](../architecture/concepts.md), [evidence](../../../docs/evidence.md#status).

Метки утверждений о надёжности (источник меток: [evidence, Status](../../../docs/evidence.md#status)):

| Утверждение | Метка | Где видно |
|---|---|---|
| Слияние silver по LSN: повтор пакета и запоздалое событие ничего не меняют | Implemented, Verified тестами `test_replaying_a_batch_changes_nothing` и `test_late_event_does_not_roll_a_row_back` | [`tests/unit/test_silver_upsert.py`](../../../tests/unit/test_silver_upsert.py) |
| Silver совпадает с Postgres по 7 таблицам | Measured, 2026-10-29 (значения колонок 2026-10-30) | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| Bronze допускает дубли после жёсткой остановки Connect | Measured, 2026-10-07 | [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios) |
| Сборка gold проходит без ошибок | Measured, 2026-11-20 | [evidence, Status](../../../docs/evidence.md#status) |
| Потеря checkpoint silver на живом стенде | Not proven: только тест | [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

## Куда дальше

- Все главы arc42: [Архитектура (arc42)](../architecture/index.md).
- Ограничения и разрыв с продакшеном: [глава 11, риски](../architecture/risks.md).
- Первый запуск: [Безопасный первый запуск](first-run.md).

## Источники { #sources }

- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers)
- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [README, Stack](../../../README.md#stack)
- [README, What is proven](../../../README.md#what-is-proven)
- [DECISIONS](../../../DECISIONS.md)
- [Архитектура (arc42)](../architecture/index.md)
