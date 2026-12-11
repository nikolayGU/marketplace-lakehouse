# Что это за платформа и для кого

Короткое объяснение назначения платформы: какую задачу она решает, чего в ней намеренно нет и кому её материалы полезны. Читатель: новичок и рекрутер, которым нужно понять суть за пару минут.

## Суть

Marketplace Lakehouse (mini) это небольшая, но настоящая платформа данных. Она берёт публичный датасет реальных заказов маркетплейса Olist, проигрывает его через PostgreSQL как поток настоящих `INSERT`, `UPDATE` и `DELETE`, ловит каждое изменение через Debezium и по цепочке Kafka, Spark и Iceberg превращает в озеро данных (lakehouse). Поверх озера Trino и dbt строят проверенные витрины, из которых читают Superset и Grafana. Всё это работает на одном ноутбуке с 16 GB памяти ([README](../../../README.md)).

Цель проекта в одной фразе из архитектурного документа: пропустить реальную историю через OLTP-базу, снять изменения через CDC, сложить их в Iceberg и отдать проверенную аналитику, а эксплуатацию, наблюдаемость и восстановление после отказов считать полноправной частью работы ([ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)).

Главный вопрос, на который платформа отвечает: можно ли после поломок (убитый Spark, перезапущенный Connect, упавший Kafka) показать, что хранилище всё равно совпало с источником. Для этого есть сверка `reconcile` и сценарии отказов, и у каждого результата стоит дата прогона ([evidence](../../../docs/evidence.md#status)).

## Что здесь можно изучить

- Как изменения из базы доходят до таблиц озера и почему в конце не остаётся дублей: [архитектура за 5 минут](architecture-in-5-minutes.md), затем [главы arc42](../architecture/index.md).
- Как слои bronze, silver и gold устроены и зачем их три: [Глоссарий](glossary.md), [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).
- Как работают витрины и откуда берутся метрики: [справочник данных](../data/index.md), [определения метрик](../../../dbt/models/docs.md).
- Как это эксплуатировать и ломать на пробу: [OPERATIONS](../../../OPERATIONS.md), [сценарии отказов](../../../docs/failure-scenarios.md).

## Чего здесь намеренно нет

Платформа не притворяется продакшеном. Сознательно отсутствуют: Kafka из нескольких брокеров, кластер Spark, Schema Registry, ClickHouse, Kubernetes, Terraform, Ansible, Loki и управляемое облако. Каждое из них лежит за пределами того, что нужно одному ноутбуку и целям проекта. Причины записаны в решениях ADR-003 (один брокер Kafka), ADR-006 (Spark в `local[2]`), ADR-012 (без Schema Registry) и ADR-015 (ClickHouse, Kubernetes, Terraform, Ansible, Loki) ([ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent), [DECISIONS](../../../DECISIONS.md)).

## Разрыв с продакшеном

Документ `ARCHITECTURE.md` честно сравнивает проект с продакшеном по восьми направлениям: высокая доступность, масштаб, безопасность, управление данными, окружения и выкладка, наблюдаемость и дежурства, резервное копирование и восстановление, стоимость. По каждому есть что сделано здесь, чего не хватает и что обычно ставят в продакшене ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)). Модель безопасности отдельно названа лабораторной, не усиленной: порты привязаны к `127.0.0.1`, но у многих сервисов нет входа ([README, Limits and security](../../../README.md#limits-and-security), ADR-029).

## Что доказано и что нет

Метки справочника: Implemented (есть код), Verified (есть тест или проверка в репозитории), Measured (числа живого прогона с датой), Not proven (не проверялось, с причиной). Measured и Verified прогоном ссылаются на запись в [evidence, Status](../../../docs/evidence.md#status), Implemented на код, Verified тестом на тест; Not proven значит, что записи в evidence нет. В evidence те же статусы называются иначе: `done` это Implemented и Verified, `measured` это Measured, `not done` и раздел Not proven yet это Not proven.

| Утверждение | Метка | Где видно |
|---|---|---|
| Silver совпадает с Postgres по 7 таблицам: строки, ключи, суммы decimal, значения колонок | Measured, 2026-10-29 и 2026-10-30 | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| Сценарии отказов с результатами | Measured, даты у каждого сценария | [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios) |
| Сборка gold в dbt | Measured, 2026-11-20 | [evidence, Status](../../../docs/evidence.md#status) |
| Путь с чистого клона до silver | Measured, 2026-10-29; gold этим прогоном не покрыт | [README, Quick start](../../../README.md#quick-start), [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke) |
| Работа без присмотра 24 часа, восстановление из копии, расписание `iceberg_orphans` | Not proven | [README, Limits and security](../../../README.md#limits-and-security), [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

Слово «effectively-once» в проекте означает одно: конечное состояние silver равно источнику. Это не сквозная транзакционная гарантия ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Для кого этот справочник

Сайт на двух языках, переключатель в шапке ([как читать](../index.md#как-читать)). У своих страниц есть перевод, кроме уроков 1-10. Документы репозитория и генерируемые справочники только на английском. Глоссарий: английский термин и объяснение на языке страницы. Справочник объясняет то, что в документах репозитория сказано коротко. Факты, команды и числа остаются в документах репозитория, а страницы справочника ссылаются на них.

- Новичок и ученик: пройти раздел [«С чего начать»](index.md) по порядку, потом [учебный маршрут](../learn/index.md). Страницы маршрутов: [новичок](../roles/newcomer.md), [ученик](../roles/student.md).
- Бизнес-аналитик и аналитик: [определения метрик](../../../dbt/models/docs.md) и [маршрут аналитика](../roles/analyst.md), [маршрут бизнес-аналитика](../roles/business-analyst.md).
- Инженер данных и инженер платформы: [главы arc42](../architecture/index.md), [маршрут инженера данных](../roles/data-engineer.md), [маршрут платформы](../roles/platform.md).
- Рекрутер и интервьюер: этой страницы и [evidence](../../../docs/evidence.md) хватает, чтобы понять масштаб и границы; для вопросов есть [interview notes](../../../docs/interview-notes.md).

Список всех маршрутов: [роли](../roles/index.md).

## Источники { #sources }

- [README](../../../README.md): описание и список доказанного
- [ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [README, Limits and security](../../../README.md#limits-and-security)
- [evidence, Status](../../../docs/evidence.md#status)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [DECISIONS](../../../DECISIONS.md)
