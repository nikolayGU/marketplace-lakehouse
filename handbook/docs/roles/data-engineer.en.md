# Route: data engineer { #маршрут-инженер-данных }

For someone who wants to understand how the final state without duplicates is guaranteed, and how MERGE, contracts and checks work.

1. [Runtime](../architecture/runtime.md): the path of one change and the task runs.
2. [Cross-cutting concepts](../architecture/concepts.md): delivery guarantees, soft deletes, idempotency.
3. [ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once): what effectively-once means in the project.
4. [DECISIONS](../../../DECISIONS.md): the ADRs on the stream, silver and contracts.
5. [Data contracts](../reference/contracts.md): the silver schemas that MERGE relies on.
6. [ERD](../data/erd.md): the structure of silver and the service columns.
7. [Tests and checks](../engineering/tests.md): which checks compare silver with the source.
8. [DAGs and jobs](../engineering/dags.md): schedules, Assets and the purpose of each DAG.
9. [Failure scenarios](../../../docs/failure-scenarios.md): how the system behaves under failures.
10. [Interview notes](../../../docs/interview-notes.md): questions on Kafka, Spark, Iceberg and idempotency.
11. The deep lessons of the [learning path](../learn/index.md): the mechanism of a technology from the documentation of the pinned version, and how it is configured here: [CDC](../learn/03-cdc.md), [Kafka](../learn/04-kafka.md), [Spark and bronze](../learn/05-spark-bronze.md), [Iceberg](../learn/06-iceberg.md), [silver](../learn/07-silver.md), [failure and recovery](../learn/10-failure.md).
12. [Glossary](../start/glossary.md): LSN, effectively-once, MERGE, Asset, quarantine.
13. [Repository map](../engineering/repo-map.md): what lives where and which file to start a change from.
14. [Code and review conventions](../engineering/conventions.md): linters, hooks, commit format, who approves.
15. [On-call page](../operations/on-call.md): what to do on a failure, with the section on [reloading data](../operations/on-call.md#reload-data-backfill).

What this role changes by the [guides](../guides/index.md): [a new source table](../guides/add-source-table.md), [a new column](../guides/add-column.md), [a dbt model, metric or gold column](../guides/add-dbt-model.md), [a DAG or task](../guides/add-dag.md), [a data quality check](../guides/add-quality-check.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
