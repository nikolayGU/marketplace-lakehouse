# Route: newcomer { #маршрут-новичок }

For someone who sees the project for the first time and wants to go from a safe first run to the full cycle.

## First hour { #первый-час }

The first two steps need no stack. From the third step on you need a running one: if there is none, bring it up first as in [If there is no stack yet](../start/first-run.md#если-стенда-ещё-нет), which takes extra time.

1. 5 minutes: [what this platform is](../start/what-is-this.md).
2. 10 minutes: [architecture in 5 minutes](../start/architecture-in-5-minutes.md), the diagram and the data path by layer.
3. 15 minutes: [safe first run](../start/first-run.md), up to and including the section "Order of the first session"; run only level 1 commands (`make status`, `make verify-fast`).
4. 15 minutes: read gold through `lake_ro`, as in [a query to gold](../guides/query-gold.md).
5. 10 minutes: three rows per layer. Commands from the repository root, they need the profile `query` up and the file `.env`; the catalog `lake_ro` only reads:

    ```
    q() { docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --output-format ALIGNED --execute "$1"; }
    q "select source_table, count(*) as events from bronze.cdc_events group by 1 order by 1"
    q "select _is_deleted, count(*) as orders from silver.orders group by 1"
    q "select purchase_date, sum(gmv) as gmv from gold.mart_daily_sales group by 1 order by 1 desc limit 3"
    ```

    Run of 2026-12-11: bronze has seven rows (one per source table), silver has 96358 orders with `_is_deleted = false` and none deleted, gold has the three latest days, the freshest is `2026-07-18`. While no replay is running, the data stays. More examples by layer: [lesson 7, read commands](../learn/07-silver.md#команды-на-чтение).

6. 5 minutes: the [Marketplace dashboard](../data/dashboard.md) in Superset, if the profile `bi` is up.

By the end you know: what parts the platform has and where the data goes, which commands are safe, how to read bronze, silver and gold without write access, and where to see the business numbers.

## Full route { #полный-маршрут }

[OPERATIONS](../../../OPERATIONS.md) and the [Glossary](../start/glossary.md) are references, not to be read in order: open them as needed.

1. [What this platform is and who it is for](../start/what-is-this.md): the purpose in a couple of minutes.
2. [Architecture in 5 minutes](../start/architecture-in-5-minutes.md): the main parts.
3. [Safe first run](../start/first-run.md): what you can and cannot do.
4. [README, Quick start](../../../README.md#quick-start): the startup commands themselves.
5. [Glossary](../start/glossary.md): the words you need to know (a reference, not to be read in order).
6. [Marketplace dashboard](../data/dashboard.md): Superset shows the marts and the business numbers.
7. [OPERATIONS, Dashboards](../../../OPERATIONS.md#dashboards): Grafana shows the pipeline health and the same GMV from `mart_daily_sales`.
8. [Learning path](../learn/index.md): to begin with, [lesson 1](../learn/01-platform.md) (the platform and the result), [lesson 2](../learn/02-source.md) (the source) and [lesson 3](../learn/03-cdc.md) (CDC).
9. [OPERATIONS](../../../OPERATIONS.md): a reference for daily work (a reference, not to be read in order).

What this role changes by the [guides](../guides/index.md): nothing; to look at the data, [a query to gold](../guides/query-gold.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
