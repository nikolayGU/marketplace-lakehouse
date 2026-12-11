# Route: business and systems analyst { #маршрут-бизнес--и-системный-аналитик }

For someone who works out the purpose of the system, its boundaries, the order process and the metric rules.

1. [Start Here](../start/index.md): why the platform exists.
2. [Context and scope](../architecture/context.md): the actors and the system boundary, the order process in BPMN.
3. [Order states](../architecture/context.md#order-states-d13): eight statuses and what changes them.
4. [Business metrics](../data/metrics.md): the metric rules.
5. [Metric definitions in dbt](../../../dbt/models/docs.md): the original wording of the rules.
6. [README, Business layer](../../../README.md#business-layer): which business questions the marts cover.
7. [Marketplace dashboard](../data/dashboard.md): which charts and metrics exist and from which date the periods are counted.
8. [Data caveats](../data/caveats.md): why a number does not match and what gold does not have.
9. [Need a new metric or column](../data/metrics.md#need-a-new-metric-or-column): what to put in the request.
10. [Change process, who approves](../guides/change-process.md#what-writes-data-and-who-approves): the data owner approves what metrics mean, the data platform owner approves writes to the stand.
11. [DECISIONS, ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay): where the data comes from and how it is replayed.
12. [Glossary](../start/glossary.md): platform terms.
13. [Diagram catalog](../diagrams/index.md): all the diagrams.

What this role changes by the [guides](../guides/index.md): nothing; it states a metric rule, which the analyst enters by the guide [a dbt model, metric or gold column](../guides/add-dbt-model.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
