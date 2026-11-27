# Каталог схем

Все диаграммы справочника: что показывает каждая, для кого, в какой нотации и где лежит исходник. Одна схема отвечает на один вопрос одного уровня детализации. Читатель: любая роль, которая ищет картинку; черновые варианты стилей смотрите на странице [Прототипы диаграмм](../prototypes.md).

Статусы: `готова` (финальная папка с исходником и SVG), `планируется` (ещё не нарисована). Приоритет P1 важен для первой версии, P2 вторая волна, P3 по желанию.

| ID | Название | Нотация | Аудитория | Исходник | Статус |
|---|---|---|---|---|---|
| D01 | System Context: люди, реплей Olist, платформа, BI | C4 L1 | все, бизнес-аналитик | `d01-context/` | планируется, P1 |
| D02 | [Container view всей платформы](d02-containers/enterprise.svg) | C4 L2 | инженер данных, platform | `d02-containers/` | готова |
| D03 | Component: стриминг bronze и silver_upsert | C4 L3 | инженер данных | `d03-*/` | планируется, P2 |
| D04 | Deployment: профили, лимиты памяти, порты | deployment | platform | `d04-*/` | планируется, P1 |
| D05 | [Поток данных по слоям](d05-data-flow/enterprise.svg) | data flow | аналитик, инженер данных | `d05-data-flow/` | готова |
| D06 | [Колоночный lineage GMV](d06-lineage-gmv/enterprise.svg) | lineage | аналитик, инженер данных | `d06-lineage-gmv/` | готова |
| D07 | Lineage даты покупки и on-time rate | lineage | аналитик | `d07-*/` | планируется, P2 |
| D08 | [ERD silver](d08-erd-silver/enterprise.svg) | ERD | аналитик, инженер данных | `d08-erd-silver/` | готова |
| D09 | ERD gold: измерения, факты, витрины | ERD | аналитик | `d09-*/` | планируется, P1 |
| D10 | [Одно изменение заказа от Postgres до silver](d10-cdc-sequence/sketch.svg) | UML sequence | инженер данных, ученик | `d10-cdc-sequence/` | готова |
| D11 | Прогон silver_upsert и dbt_build через Asset | UML activity | инженер данных, platform | `d11-*/` | планируется, P2 |
| D12 | [Процесс заказа маркетплейса](d12-order-process/order-process.svg) ([BPMN](d12-order-process/order-process.bpmn)) | BPMN 2.0 | бизнес- и системный аналитик | `d12-order-process/` | готова |
| D13 | Состояния заказа | state (Mermaid) | аналитик | в тексте страницы | планируется, P2 |
| D14 | Отказы и восстановление, 3-4 сценария | flowchart | platform, инженер данных | `d14-*/` | планируется, P2 |
| D15 | Наблюдаемость: метрики, алерты, дашборды, runbook | data flow | platform | `d15-*/` | планируется, P3 |
| D16 | Граница доступа: `lake_ro`, порты на 127.0.0.1 | context | platform | `d16-*/` | планируется, P3 |
| D17 | Анимированный путь события для поста | D2 boards, MP4 | читатель канала | из D10 | планируется, P3 |


## Где схемы используются

- [Архитектура за 5 минут](../start/architecture-in-5-minutes.md): D02
- [Context and scope](../architecture/context.md): D12 (D01 планируется)
- [Building blocks](../architecture/building-blocks.md): D02 (D03 планируется)
- [Runtime](../architecture/runtime.md): D10 (D11, D14 планируются)
- [ERD](../data/erd.md): D08 (D09 планируется)
- [Lineage](../data/lineage.md): D05, D06 (D07 планируется)
- [Deployment](../architecture/deployment.md): D04 планируется

## Sources

- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
