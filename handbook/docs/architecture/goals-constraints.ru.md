# Цели и ограничения { #goals-and-constraints }

Главы 1 и 2 arc42: для чего платформа и что её ограничивает. Аудитория: инженеры и интервьюеры, которым нужна рамка перед деталями.

## Цели { #goals }

Платформа реплеит два года реальной истории маркетплейса через OLTP-базу, снимает каждое изменение через CDC, кладёт его в lakehouse на Iceberg и отдаёт протестированную аналитику. Эксплуатация, наблюдаемость и восстановление после сбоев считаются частью продукта, а не дополнением ([ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)). Это учебный проект: его задумано ломать намеренно и объяснять ([README](../../../README.md)).

Единственная гарантия, вокруг которой построен дизайн: silver в итоге равен источнику. Как это определено и от чего зависит, описано в главе [Сквозные концепции](concepts.md).

## Ограничения { #constraints }

| Ограничение | Влияние на дизайн | Где решено |
|---|---|---|
| Один ноутбук на 16 ГБ | Лимиты памяти всех профилей в сумме больше, чем есть у ноутбука, поэтому сервисы работают в профилях compose, которые запускают намеренно | [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [Развёртывание](deployment.md) |
| Реальные данные, конечный бюджет реплея | 80% истории Olist загружено пакетно, 20% реплеится настоящими командами INSERT, UPDATE и DELETE; нереплеенная часть это бюджет, поэтому трафик идёт короткими пакетами (`make replay-burst`), а контейнер реплеера только по запросу | [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request) |
| Локальная модель безопасности | Порты на loopback, у большинства сервисов нет аутентификации, общие учётные записи | [ADR-029](../../../DECISIONS.md#adr-029-local-security-model), [README, Security model](../../../README.md#security-model) |
| Компоненты, оставленные намеренно | Kafka из нескольких брокеров, кластер Spark, Schema Registry, Kubernetes и другое отсутствуют | [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent) |

Что промышленное развёртывание добавляет к этим ограничениям, перечислено в главе [Риски и ограничения](risks.md).

## Источники { #sources }

- [README](../../../README.md)
- [ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
