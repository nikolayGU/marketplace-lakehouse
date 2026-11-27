# Маршрут: инженер данных

Для того, кто разбирается, как гарантируется конечное состояние без дублей, как работают MERGE, контракты и проверки.

1. [Runtime](../architecture/runtime.md): путь одного изменения и прогоны задач.
2. [Cross-cutting concepts](../architecture/concepts.md): гарантии доставки, мягкие удаления, идемпотентность.
3. [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once): что значит effectively-once в проекте.
4. [DECISIONS](../../../DECISIONS.md): ADR по стриму, silver и контрактам.
5. [Data contracts](../reference/contracts.md): схемы silver, на которые опирается MERGE.
6. [ERD](../data/erd.md): структура silver и служебные колонки.
7. [Tests and checks](../engineering/tests.md): чем проверяется равенство silver и источника.
8. [DAGs and jobs](../engineering/dags.md): расписания, Assets и задачи.
9. [Failure scenarios](../../../docs/failure-scenarios.md): как система ведёт себя при отказах.
10. [Interview notes](../../../docs/interview-notes.md): вопросы по Kafka, Spark, Iceberg и идемпотентности.
