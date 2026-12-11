# Route: data analyst and BI { #маршрут-аналитик-данных-и-bi }

For someone who looks for a mart, wants to understand a metric and write a query. Look at the dashboard and the metrics first, then query the data and check where a column comes from.

1. [Start Here](../start/index.md): a general picture of the platform.
2. [README, Quick start](../../../README.md#quick-start): the Superset address, the login and the profile `bi`; for analysis use the catalog `lake_ro` and the guide of step 7, not `make trino` from the same table.
3. [Marketplace dashboard](../data/dashboard.md): the charts, metrics, filters and periods counted from the anchor date.
4. [Business metrics](../data/metrics.md): where GMV, AOV and the on-time rate are and how they are computed.
5. [Metric definitions in dbt](../../../dbt/models/docs.md): the original wording, including the filters for cancellations and purchase dates.
6. [README dbt](../../../dbt/README.md): which marts exist and how they are built.
7. [Query gold](../guides/query-gold.md): connect with your own client through `lake_ro`, write a query and check freshness.
8. [Data caveats](../data/caveats.md): why a number does not match and what gold does not have. If the checks do not explain the gap, write to the owner of the data (what the metric means) and the owner of the data platform (the gold build), see [who approves](../guides/change-process.md#what-writes-data-and-who-approves).
9. [Lineage](../data/lineage.md): from which source field GMV comes.
10. [ERD](../data/erd.md): the tables and keys the data is taken from.
11. [Column dictionary](../reference/columns.md): the description of every column.
12. [Gold catalog](../reference/gold-catalog.md): one section for each gold mart: description, where it comes from, how often it is refreshed, who reads it.
13. [Glossary](../start/glossary.md): layers, soft deletes, business time and processing time.
14. [README, Business layer](../../../README.md#business-layer): what is computed and for whom.

What this role changes by the [guides](../guides/index.md): [a query to gold](../guides/query-gold.md); [a dbt model, metric or gold column](../guides/add-dbt-model.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
