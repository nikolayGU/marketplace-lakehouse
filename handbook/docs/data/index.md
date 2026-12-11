# Data Reference

Entry page for the data reference: structure of silver, columns, business metrics, contracts and lineage. Audience: analysts and data engineers.

- [ERD](erd.md): silver and gold tables, keys and technical columns; the seven silver tables mirror the seven source tables plus technical columns (see `contracts/` and `oltp/migrations/001_schema.sql`)
- [Column dictionary](../reference/columns.md): generated from contracts and dbt files
- [Gold catalog](../reference/gold-catalog.md): one section for each gold mart (`fct_*`, `dim_*`, `mart_*`): description, columns and tests, upstream models, refresh, freshness and declared consumers; generated at build time
- [Business metrics](metrics.md): GMV, AOV and the other definitions
- [Marketplace dashboard](dashboard.md): the charts, metrics and filters of the Superset dashboard, and how the periods are counted from the anchor date
- [Data caveats](caveats.md): why a number does not match, and what gold does not have
- [Data contracts](../reference/contracts.md): generated from `contracts/*.json`
- [Lineage](lineage.md): table flow, column example for GMV
- [dbt docs and column lineage](../reference/dbt-docs.md): the full dbt graph, built by the manual `./build.sh dbt` against Trino

## Route for an analyst: GMV to a source column in three clicks

1. [Business metrics](metrics.md): find GMV, its model and column (`mart_daily_sales.gmv`) and its definition.
2. [Lineage](lineage.md): follow the nine hops of GMV from the mart back to `order_items.price` in Postgres.
3. [Column dictionary](../reference/columns.md): check each column on the path: the meaning from the descriptions, and for silver columns the type from the contract; the gold types are not in the dictionary, read them with `describe` as in [Lineage](lineage.md). For the full dbt graph use [dbt docs](../reference/dbt-docs.md).

## Sources

- [dbt/README.md](../../../dbt/README.md)
- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [contracts/README.md](../../../contracts/README.md)
- [README, Data](../../../README.md#data)
