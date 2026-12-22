# Connect and query gold

## When to use

You want to read the gold tables with SQL: check a number from a dashboard, look at a few rows, or build a query before it becomes a chart. This guide only reads. It does not add a table, a column or a metric: for those see [Add a dbt model, metric or gold column](add-dbt-model.md).

## Level and prerequisites

Level: basic. You know `select`, `where`, `order by` and `limit`. You do not need Spark, dbt or Airflow.

Read first:

- [Data Reference](../data/index.md), then [Business metrics](../data/metrics.md) for what `gmv` and the other numbers mean, the [column dictionary](../reference/columns.md) for the columns, and the [gold catalog](../reference/gold-catalog.md) for what each gold model is, how it is refreshed and who reads it.
- [Ports and profiles](../engineering/ports-profiles.md): Trino belongs to the profile `query`, and the stand must be up.
- [Change process](change-process.md) if you plan to change anything afterwards.

## Files in edit order

This guide edits no file. The files below are the ones that decide what you may read, in the order you meet them.

1. `Makefile:86` (`trino`): the target `make trino` opens the catalog `lake`, the writable one. Do not use it for analysis. Open [the file](../../../Makefile).
2. `docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`): the read-only catalog `lake_ro`, same tables as `lake`, no copies. Open [the file](../../../docker/trino/etc/catalog/lake_ro.properties).
3. `docker/trino/etc/rules.json:12` (`SELECT`): the access rule for the users `grafana` and `superset`: `select` on `fct_*`, `dim_*` and `mart_*` of `lake_ro.gold`. Open [the file](../../../docker/trino/etc/rules.json).
4. `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:8` (`allow_dml`): the Superset database, with SQL Lab on and writes off. Open [the file](../../../docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml).
5. `dbt/models/marts/_core.yml:114` (`is_deleted`): the soft delete column of `fct_order_items`. Open [the file](../../../dbt/models/marts/_core.yml).

## Steps

The label of each step is in [Status](query-gold.md#status) and in the [worked example](query-gold.md#worked-example).

### Which catalog

Use `lake_ro`, not `lake`. Both names point at the same Iceberg tables in the same warehouse; nothing is copied ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)). The difference is what the session may do:

- `lake_ro` has `iceberg.security=read_only` (`docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security`)). The connector refuses DDL, DML and table procedures for every user, so a typing mistake cannot change a table.
- `lake` is the writable catalog. `make trino` opens it with no user name (`Makefile:86` (`trino`)), so the session is "everyone else" in the access table, with all table privileges on `lake`. The table procedures `expire_snapshots`, `remove_orphan_files` and `optimize` pass on `lake` whatever the rules say, and the first two delete files ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)).

### Query steps

1. Connect to `lake_ro`. Trino has no authentication and the user name is only a label (`OPERATIONS.md:72` (`label`)). Use the name `superset`: the rules give it `select` on the gold tables and nothing else. Run the command from the repository root: it reads `.env` and `docker/compose.yaml`, so `.env` must exist.

    ```
    docker compose --env-file .env -f docker/compose.yaml exec trino trino --user superset --catalog lake_ro --schema gold
    ```

    Check: an interactive prompt opens (its exact text is not recorded, `Not proven`). At the prompt each query ends with `;` (Trino CLI). For one query without the prompt, add `-T` after `exec` and `--execute "<select>"` at the end; the output is quoted CSV.

2. List the gold tables.

    ```
    select table_name from lake_ro.information_schema.tables where table_schema = 'gold' order by 1
    ```

    Check: 8 gold tables visible to the user `superset`, see [Query 0](query-gold.md#query-0-the-gold-tables).

3. Read the sales of the latest days from the mart.

    ```
    select purchase_date, seller_state, orders_count, canceled_orders, gmv
    from mart_daily_sales order by purchase_date desc, gmv desc limit 5
    ```

    Check: 5 rows, see [Query 1](query-gold.md#query-1-sales-per-day-and-seller-state). The newest date is the replay date, not today.

4. Read the newest orders.

    ```
    select order_id, order_status, order_purchase_timestamp, customer_state, items_value, payment_value
    from fct_orders order by order_purchase_timestamp desc limit 5
    ```

    Check: 5 rows, see [Query 2](query-gold.md#query-2-the-newest-orders). `fct_orders` has one row per live order (`dbt/models/marts/_core.yml:4` (`live`)).

5. Read the items and drop the soft deleted ones.

    ```
    select order_id, order_item_id, product_category, seller_state, price, freight_value, is_deleted
    from fct_order_items where not is_deleted order by order_id, order_item_id limit 5
    ```

    Check: 5 rows, `is_deleted` is `false` in each, see [Query 3](query-gold.md#query-3-live-items). Deletes are soft: `fct_order_items` keeps the deleted items, "kept for canceled GMV; live metrics filter it" (`dbt/models/marts/_core.yml:115` (`filter`)). Without `where not is_deleted` a sum over `price` counts deleted items too. This is not GMV yet. GMV also drops orders whose `order_status` is `canceled` or `unavailable` ([Business metrics, Filters](../data/metrics.md#filters)): for a sum over `price` write `where not is_deleted and order_status not in ('canceled', 'unavailable')`, or read `gmv` from `mart_daily_sales`. In `mart_daily_sales`, `gmv` and `freight_value` count live items of orders that are neither canceled nor unavailable (`dbt/models/docs.md:9` (`GMV`), `dbt/models/marts/_marts.yml:39` (`Freight`)); `canceled_gmv` counts every item of canceled orders, deleted ones included (`dbt/models/docs.md:19` (`Canceled`)). Its `orders_count` counts live orders of every status, canceled included, and puts an order in the state of each of its sellers, deleted items too (`dbt/models/marts/_marts.yml:32` (`deleted`)); an order with sellers in two states lands in both rows. So `orders_count` summed over states exceeds the orders of the day; count orders with `count(*)` on `fct_orders`.

6. Always add `limit` or a `where` on a date. A query with no limit returns every row of the table. Superset caps a result at 10000 rows for the same reason, see below. In SQL Lab write the table as `gold.fct_orders` or pick the schema `gold` in the editor; the CLI session of step 1 already has the schema.

### Superset SQL Lab

The same read is possible in the browser, in Superset SQL Lab, without a terminal. The database `Lakehouse (Trino lake_ro)` connects as `trino://superset@trino:8080/lake_ro` (`OPERATIONS.md:463` (`superset`)).

- Allowed: `select` on `fct_*`, `dim_*` and `mart_*` of `lake_ro.gold` (`OPERATIONS.md:503` (`select`)). SQL Lab is exposed on this database (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:4` (`expose_in_sqllab`)).
- Forbidden: DML (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:8` (`allow_dml`)) and CTAS (`docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml:6` (`allow_ctas`)). Trino refuses the staging views `stg_*` and `int_*` and the seed `category_translation` too (`OPERATIONS.md:319` (`stg_`)).
- Limits: 10000 rows per result (`docker/superset/superset_config.py:24` (`SQL_MAX_ROW`)); chart data is cached for 300 s, so a chart can lag by that much (`OPERATIONS.md:499` (`300`)).
- Periods: relative periods such as "Last quarter" count from the data anchor `SUPERSET_DATA_ANCHOR`, not from today (`docker/superset/superset_config.py:100` (`DEFAULT_RELATIVE_START_TIME`), default `2026-07-01` in `docker/compose.yaml:775` (`SUPERSET_DATA_ANCHOR`)). A query you write for "last quarter" must use the same dates, see [Dashboard](../data/dashboard.md).

### From your own SQL client

Trino is published on the host, so a client outside Docker can read gold without `docker compose exec`. The stand must be up (profile `query`). The settings:

| Setting | Value | Where it is written |
|---|---|---|
| Host | `127.0.0.1` | `.env.example:6` (`BIND_IP`); the dbt profile default is the same, `dbt/profiles.yml:9` (`127.0.0.1`). Your `.env` can differ: this guide did not read it |
| Port | `8080` | `docker/compose.yaml:485` (`8080`), `dbt/profiles.yml:10` (`8080`) |
| User | `superset` | a label, there is no password (`OPERATIONS.md:72` (`label`)) |
| Catalog and schema | `lake_ro`, `gold` | the same as in the CLI of step 1 |

A JDBC URL in the format of the Trino driver is `jdbc:trino://127.0.0.1:8080/lake_ro/gold?user=superset`. This URL was not run: no JDBC client was tried, `Not proven`. What was run, on 2026-12-08 at 11:05 UTC from the host, is plain HTTP, with no password: `curl -s 127.0.0.1:8080/v1/info` answered with `"starting":false`, and this Python script (standard library only) ran a `select` as the user `superset` in `lake_ro.gold`. On a failed query the script prints the error text and exits with code 1; with a typo in the table name (`fct_order`) it printed `line 1:22: Table 'lake_ro.gold.fct_order' does not exist` (2026-12-08 UTC):

```
import json, sys, urllib.request
def run(sql):
    req = urllib.request.Request("http://127.0.0.1:8080/v1/statement", data=sql.encode(), method="POST",
        headers={"X-Trino-User": "superset", "X-Trino-Catalog": "lake_ro", "X-Trino-Schema": "gold"})
    page, rows = json.load(urllib.request.urlopen(req)), []
    while True:
        if "error" in page:
            sys.exit(page["error"]["message"])
        rows += page.get("data", [])
        if "nextUri" not in page:
            return rows
        page = json.load(urllib.request.urlopen(page["nextUri"]))
print(run("select count(*) from fct_orders"))
```

Example output, 2026-12-08 UTC:

```
[[96358]]
```

The count is the row count of `fct_orders` on that day. Other clients (DBeaver, the Python package `trino`) were not tried here, `Not proven`; they need the same five settings. Anyone who can reach port 8080 can set any user name, see [What writes data and who approves](query-gold.md#what-writes-data-and-who-approves).

### How fresh is the data

Three read-only queries answer "how old is this number". Run on 2026-12-08 at 11:04 UTC as the user `superset`; example output, 2026-12-08 UTC.

1. When dbt last wrote the table, from the Iceberg metadata table of `fct_orders`. The rules let `superset` read it, because its name matches `fct_.*` (`docker/trino/etc/rules.json:12` (`fct`)).

    ```
    select max(committed_at) from "fct_orders$snapshots"
    ```

    ```
    "2026-11-20 20:28:20.248 UTC"
    ```

    It is the commit time of the newest snapshot: the last gold build that wrote `fct_orders`.

    The same query on the incremental `mart_daily_sales` can show an old date although the mart is current: a run writes a snapshot only when at least one date changed. For this mart compare its watermark `source_updated_at` (`dbt/models/marts/_marts.yml:44` (`source_updated_at`)) with `updated_at` of `fct_orders` (`dbt/models/marts/mart_daily_sales.sql:30` (`updated_at`)). Run on 2026-12-11 as the user `superset`; the data stand still while the replay is not running:

    ```
    select (select max(source_updated_at) from mart_daily_sales) as mart_watermark, (select max(updated_at) from fct_orders) as orders_updated
    ```

    ```
    "2026-11-06 16:20:25.939239 UTC","2026-11-06 16:20:25.939239 UTC"
    ```

    The two are equal, so the mart has caught up, although `select max(committed_at) from "mart_daily_sales$snapshots"` answers `"2026-11-06 16:20:50.759 UTC"`, two weeks before the `fct_orders` snapshot. A watermark older than `updated_at` means the mart is behind; this is the rule "mart caught up" of the GMV comparison (`docs/runbooks/dq-checks.md:110` (`caught`)).

2. How new the rows are.

    ```
    select max(updated_at) from fct_orders
    ```

    ```
    "2026-11-06 16:20:25.939239 UTC"
    ```

    `updated_at` is the newest change time of an order, its items or its payments (`dbt/models/marts/fct_orders.sql:36` (`greatest`)). It is processing time, not business time (`dbt/models/marts/fct_orders.sql:2` (`processing`)). It is read from gold, so it is the last change that already reached gold: if `dbt_build` is paused or red, it stands although silver is newer.

3. Where the data ends in business time.

    ```
    select max(purchase_date) from fct_orders
    ```

    ```
    "2026-07-18"
    ```

    The newest purchase date, the replay date, not today.

The three differ and that is normal: here gold was built on 2026-11-20, the newest row change is from 2026-11-06 and the newest purchase is from 2026-07-18. The first answers "when was gold last written", the second "when did the data that is already in gold change", the third "what period do the numbers cover". Whether gold lags behind silver these queries do not show: the alert `GoldStaleAtRest` (`observability/prometheus/alerts.yml:172` (`GoldStaleAtRest`), metric `lakehouse_dq_gold_stale_runs` at `observability/prometheus/alerts.yml:173` (`lakehouse_dq_gold_stale_runs`)) shows it, or ask the owner of the data platform.

### Accounts and edits in Superset

Superset has one login, `admin`, with the password from `.env` (`README.md:103` (`admin`)). On a stand you did not start yourself, ask the owner of the data platform for the password. The decision record states the model: one user on one laptop (`DECISIONS.md:537` (`laptop`)). Everyone who logs in is the same user, so there are no personal accounts. The bundle is imported with `overwrite=True` (`docker/superset/import_bundle.py:56` (`overwrite`)): a UI edit of a bundled chart or dataset is replaced by the next import (`OPERATIONS.md:467` (`overwrite`)). Do your own work in a copy of the chart under another name; a copy is not tried here, `Not proven`.

## Checks

| Check | Expected | What it proves |
|---|---|---|
| Step 1 | an interactive prompt | the stand and the catalog are reachable |
| Step 2 | the 8 names of [Query 0](query-gold.md#query-0-the-gold-tables) | you are in `lake_ro.gold` |
| `uv run pytest tests/unit/test_trino_access.py -q` | exit 0, `passed` (the exact last line is not recorded, `Not proven`) | the rules and `lake_ro.properties` are what this guide says; the test does not run Trino (`OPERATIONS.md:327` (`does`)) |
| `uv run pytest tests/unit/test_superset_bundle.py -q` | exit 0, `passed` (the exact last line is not recorded, `Not proven`) | the Superset database has no write flags (`tests/unit/test_superset_bundle.py:48` (`test_database_allows_no_writes`)) |

The limits are enforced twice, by the access rules and by the read-only connector. Where and how: [OPERATIONS, Access control](../../../OPERATIONS.md#access-control). There is nothing to try here: this guide only reads.

## What writes data and who approves

- Every step of this guide is a `select`. It writes nothing: no table, no file, no checkpoint.
- What an analyst must not do:
    - open `make trino` and run table procedures on `lake` (`expire_snapshots`, `remove_orphan_files`, `optimize`). The first two delete files, and the lake has no regular backup ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control));
    - pass `--user dbt` or another name with rights on `lake`. Trino has no authentication, so any client that reaches port 8080 can do it, and the rules do not stop it (`OPERATIONS.md:341` (`Residual`)). This is a known residual risk, not a permission;
    - change a gold table by hand. Gold is written by dbt only, see [Add a dbt model, metric or gold column](add-dbt-model.md#what-writes-data-and-who-approves).
- Approval: the owner of the data platform approves any write to `lake`, and any change of the access rules (they are read at the start of Trino and need a restart). The owner of the data approves a changed metric definition. Reading with `lake_ro` needs no approval.

## Rollback

There is nothing to roll back: the guide changes no state. If a session was opened on `lake` by mistake, close it and open `lake_ro` again. If a write was run on `lake`, stop and tell the owner of the data platform; do not repair it yourself.

## Worked example

Three commits built what this guide relies on. Commit `46f5282` added the catalog `lake_ro` and access rules for the user `grafana` only (the rule `select` on all of `lake_ro.gold`). Commit `116fb3c` narrowed that to the tables `fct_*`, `dim_*` and `mart_*`: `git show --stat 116fb3c` changes `docker/trino/etc/rules.json` by 2 lines and adds tests in `tests/unit/test_trino_access.py`. Commit `bd8ad43` added the Trino user `superset` with the rights of `grafana` and the Superset database `Lakehouse (Trino lake_ro)`: its stat lists `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml` (14 lines) and `tests/unit/test_superset_bundle.py` (71 lines). `git show --stat 46f5282` lists 10 files, among them:

| File | Change | Guide step |
|---|---|---|
| `docker/trino/etc/catalog/lake_ro.properties` | new file, 20 lines | Which catalog |
| `docker/trino/etc/rules.json` | new file, 32 lines; later changed by `116fb3c` (the `fct`, `dim`, `mart` filter) and `bd8ad43` (the user `superset`) | Which catalog, steps 2 and 5 |
| `docker/trino/etc/access-control.properties` | new file, 7 lines | Which catalog |
| `tests/unit/test_trino_access.py` | new file, 257 lines | Checks |
| `OPERATIONS.md` | 82 lines: the section "Access control" | Which catalog, What writes data |

Together the three commits prove the catalog, the rules, the Superset database and the tests that pin them. None of them shows a person running the queries below.

The queries were run on 2026-12-02 on the live stand, read only, as the user `superset` in `lake_ro.gold`. The data ends at 2026-07-18 because that is the replay date, not the day of the run. Each output is "example output, 2026-12-02 UTC". The numbers will differ when the replay moves.

### Query 0, the gold tables

Run at 15:19:07 UTC. Example output, 2026-12-02 UTC:

```
"dim_customers"
"dim_products"
"dim_sellers"
"fct_order_items"
"fct_orders"
"mart_daily_sales"
"mart_delivery_sla"
"mart_seller_performance"
```

### Query 1, sales per day and seller state

Run at 15:19:14 UTC. Example output, 2026-12-02 UTC (`purchase_date`, `seller_state`, `orders_count`, `canceled_orders`, `gmv`):

```
"2026-07-18","SP","9","0","738.54"
"2026-07-18","RJ","3","0","165.70"
"2026-07-18","MA","1","0","122.99"
"2026-07-18","SC","1","0","89.90"
"2026-07-18","MG","1","0","69.00"
```

### Query 2, the newest orders

Run at 15:19:16 UTC. Example output, 2026-12-02 UTC (`order_id`, `order_status`, `order_purchase_timestamp`, `customer_state`, `items_value`, `payment_value`):

```
"569cb3533c4e55e00e6194974c746ec0","approved","2026-07-18 04:47:13.898000","SP","55.00","62.65"
"7b35b8f7e47a6895e3fc370d47dde02d","created","2026-07-18 03:29:46.898000","SP","124.99","143.08"
"e406f3cf4b3e23077d22eb4346d6471c","approved","2026-07-18 03:05:20.898000","SP","65.90","84.46"
"aa55fe8ca349feb37768777a5908d285","approved","2026-07-18 02:55:33.898000","RJ","72.00","88.69"
"dd24afdeaec4b19f1252b69021aa4ab8","approved","2026-07-18 01:23:00.898000","RJ","29.90","37.53"
```

### Query 3, live items

Run at 15:19:18 UTC. Example output, 2026-12-02 UTC (`order_id`, `order_item_id`, `product_category`, `seller_state`, `price`, `freight_value`, `is_deleted`):

```
"00010242fe8c5a6d1ba2dd792cb16214","1","cool_stuff","SP","58.90","13.29","false"
"00018f77f2f0320c557190d7a144bdd3","1","pet_shop","SP","239.90","19.93","false"
"000229ec398224ef6ca0657da4fc703e","1","furniture_decor","MG","199.00","17.87","false"
"00024acbcdf0a6daa1e931b038114c75","1","perfumery","SP","12.99","12.79","false"
"00042b26cf59d7ce69dfabb4e55b4fd9","1","garden_tools","PR","199.90","18.14","false"
```

Not covered by the example:

- SQL Lab: no query was run in the browser. The limits and flags above come from files and `tests/unit/test_superset_bundle.py`. `Not proven` as a session. Check it on the stand: open SQL Lab on the database `Lakehouse (Trino lake_ro)` and run step 3.
- A rejected write on `lake_ro`: the commands are in OPERATIONS, and this guide did not run them.

## Status

| Part | Label |
|---|---|
| Files, rules, catalog and Superset flags | Implemented: the files exist |
| Rules and `lake_ro` properties pinned by tests | Verified: `tests/unit/test_trino_access.py` and `tests/unit/test_superset_bundle.py` cover them, and `46f5282`, `116fb3c` and `bd8ad43` are the samples; the tests do not run Trino |
| Steps 2 to 5 | Measured: the four `select` of 2026-12-02 (15:19 UTC) ran on the live stand with `exec -T ... --execute` and returned the rows above as quoted CSV |
| Step 1, the interactive session | Not proven: it was not run; its output is a table, not CSV. Check it by opening the session and running step 2 |
| Superset SQL Lab session | Not proven: no run in the browser; the check is given above |
| What a write on `lake` would do | Not proven here by design: the guide never runs it |
| Connect from the host, three freshness queries | Measured: the HTTP check and the three `select` ran on 2026-12-08 (11:04 and 11:05 UTC); JDBC and other clients are Not proven |

Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
