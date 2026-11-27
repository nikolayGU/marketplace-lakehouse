# Каталог схем

Все диаграммы справочника: что показывает каждая, для кого, в какой нотации и где лежит исходник. Одна схема отвечает на один вопрос одного уровня детализации. Читатель: любая роль, которая ищет картинку; черновые варианты стилей смотрите на странице [Прототипы диаграмм](../prototypes.md).

Исходник ведёт на `facts.md` схемы: узлы, подписи и источники. Генерация: `./build.sh` (в `handbook/`) рисует SVG из `enterprise.d2` и тёмный PNG из `dark.d2` в `.cache/media`; BPMN (D12) рисуется в браузере.

Статусы: `готова` (финальная папка с исходником и SVG; у D13 без SVG: Mermaid в тексте страницы и `facts.md`), `планируется` (ещё не нарисована). Приоритет P1 важен для первой версии, P2 вторая волна, P3 по желанию.

| ID | Название | Нотация | Аудитория | Исходник | Статус |
|---|---|---|---|---|---|
| D01 | [System Context: люди, реплей Olist, платформа, BI](d01-context/enterprise.svg) | C4 L1 | все, бизнес-аналитик | [`d01-context/`](d01-context/facts.md) | готова |
| D02 | [Container view всей платформы](d02-containers/enterprise.svg) | C4 L2 | инженер данных, platform | [`d02-containers/`](d02-containers/facts.md) | готова |
| D03 | [Component: стриминг bronze и silver_upsert](d03-components/enterprise.svg) | C4 L3 | инженер данных | [`d03-components/`](d03-components/facts.md) | готова |
| D04 | [Deployment: профили, лимиты памяти, порты](d04-deployment/enterprise.svg) | deployment | platform | [`d04-deployment/`](d04-deployment/facts.md) | готова |
| D05 | [Поток данных по слоям](d05-data-flow/enterprise.svg) | data flow | аналитик, инженер данных | [`d05-data-flow/`](d05-data-flow/facts.md) | готова |
| D06 | [Колоночный lineage GMV](d06-lineage-gmv/enterprise.svg) | lineage | аналитик, инженер данных | [`d06-lineage-gmv/`](d06-lineage-gmv/facts.md) | готова |
| D07 | [Lineage даты покупки и on-time rate](d07-lineage-date/enterprise.svg) | lineage | аналитик | [`d07-lineage-date/`](d07-lineage-date/facts.md) | готова |
| D08 | [ERD silver](d08-erd-silver/enterprise.svg) | ERD | аналитик, инженер данных | [`d08-erd-silver/`](d08-erd-silver/facts.md) | готова |
| D09 | [ERD gold: измерения, факты, витрины](d09-erd-gold/enterprise.svg) | ERD | аналитик | [`d09-erd-gold/`](d09-erd-gold/facts.md) | готова |
| D10 | [Одно изменение заказа от Postgres до silver](d10-cdc-sequence/sketch.svg) | UML sequence | инженер данных, ученик | [`d10-cdc-sequence/`](d10-cdc-sequence/facts.md) | готова |
| D11 | [Прогон silver_upsert и dbt_build через Asset](d11-silver-dbt-run/enterprise.svg) | UML activity | инженер данных, platform | [`d11-silver-dbt-run/`](d11-silver-dbt-run/facts.md) | готова |
| D12 | [Процесс заказа маркетплейса](d12-order-process/order-process.svg) ([BPMN](d12-order-process/order-process.bpmn)) | BPMN 2.0 | бизнес- и системный аналитик | [`d12-order-process/`](d12-order-process/facts.md) | готова |
| D13 | Состояния заказа (Mermaid в тексте страницы) | state (Mermaid) | аналитик | [`d13-order-states/`](d13-order-states/facts.md) | готова |
| D14 | [Отказы и восстановление, 4 сценария](d14-failures/enterprise.svg) | flowchart | platform, инженер данных | [`d14-failures/`](d14-failures/facts.md) | готова |
| D15 | Наблюдаемость: метрики, алерты, дашборды, runbook | data flow | platform | `d15-*/` | планируется, P3 |
| D16 | Граница доступа: `lake_ro`, порты на 127.0.0.1 | context | platform | `d16-*/` | планируется, P3 |
| D17 | Анимированный путь события для поста | D2 boards, MP4 | читатель канала | из D10 | планируется, P3 |
| D18 | [Путь данных с проверками качества](d18-quality-flow/enterprise.svg) | flowchart | platform, инженер данных, рекрутер | [`d18-quality-flow/`](d18-quality-flow/facts.md) | готова |


## Где схемы используются

- [Архитектура за 5 минут](../start/architecture-in-5-minutes.md): D01, D02
- [Context and scope](../architecture/context.md): D01, D12, D13
- [Building blocks](../architecture/building-blocks.md): D02, D03
- [Runtime](../architecture/runtime.md): D10, D11, D14
- [Quality](../architecture/quality.md): D18
- [ERD](../data/erd.md): D08, D09
- [Lineage](../data/lineage.md): D05, D06, D07
- [Deployment](../architecture/deployment.md): D04
- [Business metrics](../data/metrics.md): ссылка на D13
- [Operations](../operations/index.md): ссылка на D14 в [Runtime](../architecture/runtime.md#failure-and-recovery)

## Sources

- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
