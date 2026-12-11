# Развёртывание { #deployment }

Глава 7 arc42: профили compose, лимиты памяти и порты на одном ноутбуке. Аудитория: инженеры платформы.

## Развёртывание по профилям compose (D04) { #deployment-by-compose-profile-d04 }

[![D04, развёртывание по профилям compose](../diagrams/d04-deployment/enterprise.svg)](../diagrams/d04-deployment/enterprise.svg)

[Факты за схемой](../diagrams/d04-deployment/facts.md).

Схема группирует контейнеры по профилям compose. Таблица профилей с командами и памятью каждого сочетания остаётся в [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together); порт каждого сервиса указан в [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001) и, сгенерированный из `docker/compose.yaml`, на [Ports and profiles](../engineering/ports-profiles.md).

## Зачем профили { #why-profiles }

Лимиты памяти всех профилей в сумме больше 12 GB, которыми ограничен WSL2, поэтому профили compose делят платформу на группы, которые запускают сознательно; в покое все профили, кроме `tools`, всё же работали вместе (ниже) ([ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model)). Метка: **Implemented**, профили и лимиты памяти в [`docker/compose.yaml`](../../../docker/compose.yaml), суммы лимитов в [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together); совместная работа всех профилей, кроме `tools`: **Measured**, 2026-11-21, 20 из 20 контейнеров здоровы после остановки и запуска всего стенда ([evidence, Status](../../../docs/evidence.md#status)); память в покое записана только в OPERATIONS (ниже). Идея одним списком:

- `core` это базовая часть, всегда включённая: база-источник, Kafka и Connect, объектное хранилище, каталог и задача bronze. `make start` поднимает её без контейнера реплеера, плюс `trino` из `query`.
- `query`, `orchestrate`, `stateful`, `obs` и `bi` добавляют по одной задаче, а `jobs` содержит разовое слияние silver, которое запускает Airflow.
- Контейнер реплеера не входит в запуск по умолчанию: он тратит бюджет реплея, поэтому стартует только через `make replay-live` ([ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)).

Лимиты памяти, ротация логов, порты на loopback, healthcheck и политика перезапуска заданы для каждого сервиса, с несколькими исключениями; список в [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model). Метка: **Implemented** в [`docker/compose.yaml`](../../../docker/compose.yaml).

## Что измерено { #what-was-measured }

- Запуск всех профилей, кроме `tools`, вместе: [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together) фиксирует прогон от 2026-11-10 с его условиями. Запись лежит в OPERATIONS, не в evidence, поэтому метки здесь у неё нет.
- Остановка и запуск всего стенда с сохранёнными томами, завершившиеся `verify ok`: **Measured**, 2026-11-21 ([evidence, Status](../../../docs/evidence.md#status)).

Развёртывание это один хост и один экземпляр каждого сервиса ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)). Высокая доступность, окружения и инфраструктура как код в проект не входят; см. [Риски и ограничения](risks.md).

## Источники { #sources }

- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001)
- [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model)
- [Ports and profiles](../engineering/ports-profiles.md)
