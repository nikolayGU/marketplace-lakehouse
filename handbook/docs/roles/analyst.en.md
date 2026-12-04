# Route: data analyst and BI { #маршрут-аналитик-данных-и-bi }

For someone who looks for a mart, wants to understand a metric and write a query. Start with the metrics, then check where a column comes from.

1. [Start Here](../start/index.md): a general picture of the platform.
2. [Business metrics](../data/metrics.md): where GMV, AOV and the on-time rate are and how they are computed.
3. [Metric definitions in dbt](../../../dbt/models/docs.md): the original wording, including the filters for cancellations and purchase dates.
4. [README dbt](../../../dbt/README.md): which marts exist and how they are built.
5. [Lineage](../data/lineage.md): from which source field GMV comes.
6. [ERD](../data/erd.md): the tables and keys the data is taken from.
7. [Column dictionary](../reference/columns.md): the description of every column.
8. [Gold catalog](../reference/gold-catalog.md): one section for each gold mart: description, where it comes from, how often it is refreshed, who reads it.
9. [Glossary](../start/glossary.md): layers, soft deletes, business time and processing time.
10. [README, Business layer](../../../README.md#business-layer): what is computed and for whom.

What this role changes by the [guides](../guides/index.md): [a query to gold](../guides/query-gold.md); [a dbt model, metric or gold column](../guides/add-dbt-model.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
