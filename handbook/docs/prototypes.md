# Прототипы схем

Этап 1 пакета 23. Шесть схем в пяти папках, у каждой исходник, SVG, PNG и `facts.md`: таблица, где каждая
подпись схемы связана с файлом и строкой репозитория. Независимая проверка фактов и ревью прошли 26.11, остаток замечаний закрывается на этапе 2;
план и решения: `docs/planning/23-handbook/` в корне репо.

Что оценить: читается ли схема без пояснений, нравится ли стиль, чего не хватает.

## 1. Архитектура, C4 Container: выбери стиль

Одна модель (`model.d2`), три файла стиля. Содержание одинаковое, отличается только вид.

### Enterprise

![Архитектура, стиль enterprise](diagrams/prototypes/arch-container/arch-container-enterprise.svg)

[PNG](diagrams/prototypes/arch-container/arch-container-enterprise.png)

### Minimal

![Архитектура, стиль minimal](diagrams/prototypes/arch-container/arch-container-minimal.svg)

[PNG](diagrams/prototypes/arch-container/arch-container-minimal.png)

### Dark

![Архитектура, стиль dark](diagrams/prototypes/arch-container/arch-container-dark.svg)

[PNG](diagrams/prototypes/arch-container/arch-container-dark.png)

Факты: [facts.md](diagrams/prototypes/arch-container/facts.md)

## 2. Поток данных по слоям

Семь таблиц Postgres, темы Kafka, bronze, silver с quarantine, модели gold, Superset. На каждом
переходе подписано, кто двигает данные.

![Поток данных](diagrams/prototypes/data-flow-lineage/flow.svg)

[PNG](diagrams/prototypes/data-flow-lineage/flow.png)

## 3. Колоночный lineage: GMV от `order_items.price`

Тип меняется дважды: `numeric(10,2)` превращается в `double` при передаче через Debezium, затем
`double` в `decimal(10,2)` в silver. На каждом шаге показан код из репо.

![Lineage GMV](diagrams/prototypes/data-flow-lineage/lineage.svg)

[PNG](diagrams/prototypes/data-flow-lineage/lineage.png) · Факты: [facts.md](diagrams/prototypes/data-flow-lineage/facts.md)

## 4. Процесс заказа, BPMN 2.0

Дорожки покупателя, маркетплейса, продавца и перевозчика; у каждого шага колонка, которая его
записывает. Исходник `order-process.bpmn` открывается в demo.bpmn.io и Camunda Modeler.

![Процесс заказа](diagrams/prototypes/order-process-bpmn/order-process.svg)

[PNG](diagrams/prototypes/order-process-bpmn/order-process.png) · Факты: [facts.md](diagrams/prototypes/order-process-bpmn/facts.md)

## 5. Одно изменение заказа от Postgres до silver, UML sequence

Ручной стиль. Янтарные заметки показывают, где поглощается повтор или опоздавшее событие.

![CDC sequence](diagrams/prototypes/cdc-sequence/cdc-sequence.svg)

[PNG](diagrams/prototypes/cdc-sequence/cdc-sequence.png) · Факты: [facts.md](diagrams/prototypes/cdc-sequence/facts.md)

## 6. ERD слоя silver

Тёмный стиль. Семь таблиц, ключи, технические колонки, связи crow's foot.

![ERD silver](diagrams/prototypes/erd-silver/erd-silver.svg)

[PNG](diagrams/prototypes/erd-silver/erd-silver.png) · Факты: [facts.md](diagrams/prototypes/erd-silver/facts.md)

## Проверка Mermaid

Если блок ниже нарисован схемой, а не текстом, Mermaid работает (сейчас он грузится из сети).

```mermaid
stateDiagram-v2
    [*] --> Черновик
    Черновик --> Просмотр: zensical serve
    Просмотр --> Черновик: правка
    Просмотр --> Экспорт: SVG и PNG
    Экспорт --> [*]
```
