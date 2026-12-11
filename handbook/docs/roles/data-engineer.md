# Маршрут: инженер данных

Для того, кто разбирается, как гарантируется конечное состояние без дублей, как работают MERGE, контракты и проверки.

1. [Runtime](../architecture/runtime.md): путь одного изменения и прогоны задач.
2. [Cross-cutting concepts](../architecture/concepts.md): гарантии доставки, мягкие удаления, идемпотентность.
3. [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once): что значит effectively-once в проекте.
4. [DECISIONS](../../../DECISIONS.md): ADR по стриму, silver и контрактам.
5. [Data contracts](../reference/contracts.md): схемы silver, на которые опирается MERGE.
6. [ERD](../data/erd.md): структура silver и служебные колонки.
7. [Tests and checks](../engineering/tests.md): чем проверяется равенство silver и источника.
8. [DAGs and jobs](../engineering/dags.md): расписания, Assets и назначение каждого DAG.
9. [Failure scenarios](../../../docs/failure-scenarios.md): как система ведёт себя при отказах.
10. [Interview notes](../../../docs/interview-notes.md): вопросы по Kafka, Spark, Iceberg и идемпотентности.
11. Глубокие уроки [учебного маршрута](../learn/index.md): механизм технологии по документации закреплённой версии и как он настроен у нас: [CDC](../learn/03-cdc.md), [Kafka](../learn/04-kafka.md), [Spark и bronze](../learn/05-spark-bronze.md), [Iceberg](../learn/06-iceberg.md), [silver](../learn/07-silver.md), [отказ и восстановление](../learn/10-failure.md).
12. [Глоссарий](../start/glossary.md): LSN, effectively-once, MERGE, Asset, quarantine.
13. [Карта репозитория](../engineering/repo-map.md): где что лежит и с какого файла начинать изменение.
14. [Соглашения по коду и ревью](../engineering/conventions.md): линтеры, хуки, формат коммитов, кто согласует.
15. [Страница дежурного](../operations/on-call.md): что делать при отказе, раздел про [дозаливку данных](../operations/on-call.md#reload-data-backfill).

Что роль меняет по [руководствам](../guides/index.md): [новая таблица источника](../guides/add-source-table.md), [новая колонка](../guides/add-column.md), [модель dbt, метрика или колонка gold](../guides/add-dbt-model.md), [DAG или задача](../guides/add-dag.md), [проверка качества данных](../guides/add-quality-check.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
