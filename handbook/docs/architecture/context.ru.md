# Контекст и границы { #context-and-scope }

Глава 3 arc42: что и кто находится снаружи платформы и где проходит её граница, а также процесс заказа маркетплейса в BPMN и состояния заказа. Аудитория: бизнес- и системные аналитики, инженеры, новые в проекте.

## Контекст системы (D01) { #system-context-d01 }

[![D01, контекст системы](../diagrams/d01-context/enterprise.svg)](../diagrams/d01-context/enterprise.svg)

[Факты за схемой](../diagrams/d01-context/facts.md).

Схема показывает, кто и что находится снаружи платформы. Как её читать:

- Снаружи три участника: публичный датасет Olist (внешние данные), аналитик данных (получает дашборд Marketplace из 13 графиков) и инженер данных или платформы (ведёт DAG в Airflow, смотрит Grafana и алерты в UI Prometheus). Superset, Grafana и остальные сервисы внутри границы.
- Единственный внешний вход данных это публичный датасет Olist. Его грузят в PostgreSQL и реплеят оттуда, поэтому платформа видит его как живую OLTP-систему ([ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)). Лицензия данных и выборка: [README, Data](../../../README.md#data).
- Граница платформы это один ноутбук. Всё внутри неё работает на одном хосте: сервисы в Docker Compose, пакеты реплея как процесс на хосте ([Развёртывание](deployment.md), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)).
- Аналитику данные приходят только из gold: Superset и источник Trino в Grafana ходят через каталог только для чтения и правило доступа Trino ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункт 9). Метка: **Measured**, 2026-10-29, `grafana` и `superset` читают только `lake_ro.gold` ([evidence, Trino access control](../../../docs/evidence.md#trino-access-control)).
- Оператор работает на том же хосте. У большинства сервисов нет входа по паролю, это заявленная модель безопасности ([ADR-029](../../../DECISIONS.md#adr-029-local-security-model)).

Внутреннее устройство за границей это следующий уровень детализации: [Строительные блоки](building-blocks.md).

## Процесс заказа (D12) { #order-process-d12 }

<div class="bpmn-diagram" data-src="../diagrams/d12-order-process/order-process.bpmn"></div>

Статичная запасная картинка: [order-process.svg](../diagrams/d12-order-process/order-process.svg). [Факты за схемой](../diagrams/d12-order-process/facts.md).

Уровень: бизнес-процесс, один заказ и четыре участника. Дорожки процесса: покупатель, маркетплейс, продавец, перевозчик. Процесс это бизнес-взгляд на данные, которые пишет реплеер. Из истории 80% загружено пакетно сразу с итоговыми строками, остальные 20% реплеятся: для этой части каждый шаг процесса (создан, подтверждён, отправлен, доставлен, отменён) записывается в источник настоящей командой и проходит конвейер как изменение CDC ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункт 1).

## Состояния заказа (D13) { #order-states-d13 }

```mermaid
stateDiagram-v2
    direction LR
    [*] --> created: INSERT into shop.orders
    created --> approved: 19 815 orders
    created --> canceled: 73
    approved --> shipped: 19 655
    approved --> canceled: 90
    approved --> invoiced: 39
    approved --> unavailable: 30
    approved --> processing: 1
    shipped --> delivered: 19 501

    note right of shipped
        Replayed share of the history only.
        154 orders stay in shipped.
        The other 80% are loaded at once
        with the final status, no transitions.
        Canceled before shipping also deletes the items.
    end note
```

[Факты за схемой](../diagrams/d13-order-states/facts.md).

Источник допускает восемь статусов заказа. Схема показывает переходы, замеченные в реплейной части истории, то есть в тех 20%, которые реплеер пишет шаг за шагом; остальные 80% загружены сразу с итоговым статусом, поэтому переходов для них рисовать нечего. Статус меняет реплеер, когда его виртуальные часы (время истории, которое реплеер прокручивает быстрее реального; скорость `replay_speed` в [`settings.py`](../../../oltp/replayer/settings.py)) доходят до метки времени заказа в датасете: `order_approved_at` даёт approved, `order_delivered_carrier_date` даёт shipped, `order_delivered_customer_date` даёт delivered ([`load.py`](../../../oltp/replayer/load.py), `SCHEDULE`). Большинство реплейных заказов проходит created, approved, shipped, delivered; canceled, unavailable, invoiced и processing достигаются одним дополнительным обновлением, через минуту после последнего шага, когда датасет заканчивается на одном из них. У invoiced и processing нет своей метки времени в датасете: это последний известный статус заказа без даты передачи перевозчику ([факты D12](../diagrams/d12-order-process/facts.md)). Код допускает больше, чем показывают данные, например пропущенный шаг или другие цели дополнительного обновления; эти пути перечислены в [разделе Gaps фактов D12](../diagrams/d12-order-process/facts.md#gaps) вместе с заказами, которые остаются в shipped.

## Источники { #sources }

- [README](../../../README.md)
- [DECISIONS, ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)
- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
- [README, Data](../../../README.md#data)
