# Add a dbt model, metric or gold column

## When to use

You need a new column in a gold table, a new metric definition, or a new dbt model over silver, and a dashboard or analyst will read it. Gold is rebuilt by dbt only, so the change is a change to files under `dbt/`. A new column in silver or in the source is a different task: see [Add or change a column](add-column.md).

## Level and prerequisites

Level: intermediate. You write SQL and read YAML; you do not need Spark.

Both dbt targets, `dev` and `ci`, point at `lake.gold` (`dbt/profiles.yml:12` (`schema`), `dbt/profiles.yml:22` (`schema`)); there is no sandbox. Any `dbt build` on the stand writes to gold, which Superset and Grafana read. `make dbt-parse` (`Makefile:205` (`dbt-parse`)) writes nothing: it checks syntax and `ref`, not data. To see rows without materializing anything, run `cd dbt && uv run dbt show --profiles-dir . --target dev --select <model> --limit 20`: it compiles the model query, runs it in Trino and prints the rows; dbt does not select from the built table and does not write it (dbt documentation, [dbt show](https://docs.getdbt.com/reference/commands/show)). The models it reads through `ref` must already exist in gold. Not proven: not run on the stand.
A check "on a copy" in this guide means a copy of the stand: see [Change process, Where to check](change-process.md#where-to-check-a-copy-of-the-stand).

Read first:

- [Data Reference](../data/index.md), then [Business metrics](../data/metrics.md) for where a metric is defined and [Lineage](../data/lineage.md) for what feeds a gold table.
- [Column dictionary](../reference/columns.md) to see the column you want may already exist.
- [Architecture, Building blocks](../architecture/building-blocks.md) for where dbt sits between silver and the dashboards.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

1. `tests/unit/test_dbt_bi_columns.py:12` (`test_fct_order_items_selects_the_customer_state`): the test that pins the change, written first; `tests/unit/test_dbt_bi_columns.py:18` (`test_core_yml_describes_the_customer_state_of_order_items`) checks that the column is described. Open [the file](../../../tests/unit/test_dbt_bi_columns.py).
2. `dbt/models/marts/fct_order_items.sql:15` (`customer_state`): the model SQL. Select the new column in the final `select`. Open [the file](../../../dbt/models/marts/fct_order_items.sql).
3. `dbt/models/marts/_core.yml:120` (`customer_state`): the description of the column in the YAML of the model, next to its tests. Open [the file](../../../dbt/models/marts/_core.yml). Models of the other marts have their YAML in [`_marts.yml`](../../../dbt/models/marts/_marts.yml), for example `dbt/models/marts/_marts.yml:56` (`customer_state`).
4. `dbt/models/docs.md:8` (`gmv`): only for a new metric, a doc block that holds its definition; the YAML description points at it with `{{ doc('name') }}`. Open [the file](../../../dbt/models/docs.md).
5. `dbt/models/marts/_exposures.yml:4` (`marketplace_superset`) and `dbt/models/marts/_exposures.yml:39` (`marketplace_grafana`): only if a dashboard starts to read a new model. Open [the file](../../../dbt/models/marts/_exposures.yml).
6. `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:145` (`customer_state`): only if a Superset dataset should expose the column. Open [the file](../../../docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml).
7. `tests/unit/test_superset_bundle.py:151` (`EXPECTED_METRICS`): only for a new saved metric of a Superset dataset. The formula of each metric is pinned there, so a new metric is a red test until the dictionary has it. Open [the file](../../../tests/unit/test_superset_bundle.py).
8. `handbook/tests/test_gen_reference.py:313` (`headings`): only for a new gold model, see step 11 of [Steps](add-dbt-model.md#steps). Open [the file](../../../handbook/tests/test_gen_reference.py).

## Steps

The sample of each step is named in the step. Labels are in [Status](add-dbt-model.md#status), the commits in the [worked example](add-dbt-model.md#worked-example).

1. Pause the DAG `dbt_build` in Airflow before you touch a model: `dbt/` is mounted into the running Airflow, so a saved edit would otherwise reach `lake.gold` with the next run ([dbt README](../../../dbt/README.md)). The commands (`airflow dags pause dbt_build` in the scheduler container) are in [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). Sample: `scripts/chaos/silver-kill.sh:78` (`pause`), commit `85f84bb`. Check: the DAG shows as paused in the Airflow UI.
2. Write the test first, `tests/unit/test_dbt_bi_columns.py:12` (`test_fct_order_items_selects_the_customer_state`), and see it fail. Check: `uv run pytest tests/unit/test_dbt_bi_columns.py -q`, the last line shows `failed`.
3. Add the column to the final `select` of the model, `dbt/models/marts/fct_order_items.sql:15` (`customer_state`). If the value of the column is not in the input of the model, add it there first: `fct_orders` reads `dbt/models/intermediate/int_orders_enriched.sql:32` (`items`), where the aggregates of an order over its live items are computed, for example `items_count`. What feeds a table is in [Lineage](../data/lineage.md). Open [the file](../../../dbt/models/intermediate/int_orders_enriched.sql). Check: `make dbt-parse`, exit 0 with no `ERROR` line, see [Checks](add-dbt-model.md#checks).
4. Describe the column in the YAML of the model, `dbt/models/marts/_core.yml:120` (`customer_state`). The test `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) requires a description only for columns that a Superset dataset lists; a gold column that no dataset lists passes without one, so the test of step 2 is what holds a column that has none. Check: `make dbt-parse`, then `uv run pytest tests/unit/test_dbt_bi_columns.py -q`, last line `<n> passed in <t>s`.
5. If a Superset dataset should expose the column, add it to the dataset file, `docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_order_items.yaml:145` (`customer_state`). Sample: `4a237fe`. For a new saved metric of the dataset, first add its formula to `tests/unit/test_superset_bundle.py:151` (`EXPECTED_METRICS`): the test `tests/unit/test_superset_bundle.py:184` (`test_saved_metrics_have_the_expected_expressions`) is red until it is there. Check: `uv run pytest tests/unit/test_superset_bundle.py -q`, last line `<n> passed in <t>s`. A running Superset sees a dataset file only after the bundle is imported again: recreate the one-shot `superset-init` ([OPERATIONS, Superset](../../../OPERATIONS.md#superset-profile-bi), `OPERATIONS.md:471` (`superset-init`)); Trino must be up. The import runs with `overwrite=True` and replaces edits made to the dataset in the Superset UI. Check: the column is in the column list of the dataset in the Superset UI. Not proven: no commit records a repeated import. It changes the running stand, see [What writes data and who approves](add-dbt-model.md#what-writes-data-and-who-approves).
6. For a new metric, add a block to `dbt/models/docs.md:8` (`gmv`) and refer to it from the YAML with `{{ doc('name') }}`. For a new model add its SQL file and its YAML entry, and, if a dashboard reads it, its `ref` in `dbt/models/marts/_exposures.yml:4` (`marketplace_superset`) or `dbt/models/marts/_exposures.yml:39` (`marketplace_grafana`). The test file `tests/unit/test_dbt_exposures.py` requires three things: the refs of `marketplace_superset` equal the tables of the Superset dataset files, the refs of `marketplace_grafana` equal the gold tables in the SQL of the Grafana panels, and every metric of a Superset chart has a doc block that some YAML uses. Open [the file](../../../tests/unit/test_dbt_exposures.py). Samples: `580e608` (blocks, exposures, test) and `2d8d60e` (new models with their YAML). Check: `uv run pytest tests/unit/test_dbt_exposures.py -q`, last line `<n> passed in <t>s`.
7. Run the unit tests and lint: `make check` (it runs `make lint` and `make test`, `Makefile:157` (`check`)). Check: [Checks](add-dbt-model.md#checks).
8. Build gold: `make dbt-build`. Run it by hand only while `dbt_build` is paused and no `iceberg_maintenance` run is in flight ([dbt README](../../../dbt/README.md)). It writes to `lake.gold`; see [What writes data and who approves](add-dbt-model.md#what-writes-data-and-who-approves). Check: last line `Done. PASS=<n> WARN=<n> ERROR=0 ...`.
9. A column added to the incremental mart `mart_daily_sales` needs a full refresh: the model has `on_schema_change='fail'` (`dbt/models/marts/mart_daily_sales.sql:8` (`on_schema_change`)), so a plain build stops with an error at a changed schema (see `on_schema_change` in the dbt documentation, [incremental models](https://docs.getdbt.com/docs/build/incremental-models)). `make dbt-build` does not pass the flag (`Makefile:209` (`dbt`)). The command is `cd dbt && uv run dbt build --profiles-dir . --target dev --select mart_daily_sales --full-refresh`; it rebuilds the whole mart in `lake.gold` and needs the approval of the owner of the data platform. Not proven: no commit adds a column to that mart. Check on a copy of the stand: run step 8, read the error, run the command, expect `ERROR=0` on the last line.
10. Unpause `dbt_build` and trigger it once by hand, because Airflow queues no Asset event for a paused DAG: the commands are in [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). Sample: `scripts/chaos/silver-kill.sh:45` (`unpause`) and `scripts/chaos/silver-kill.sh:49` (`trigger`), commit `85f84bb`; the lost event is recorded in [failure scenarios](../../../docs/failure-scenarios.md), run of 2026-11-06. Check: the run ends green in the Airflow UI.
11. A new gold model changes the generated page of the gold catalog of this site. `test_real_repo_smoke` expects 9 `##` headings on it (`handbook/tests/test_gen_reference.py:313` (`headings`)), so change that number. The generator takes upstream and consumers from the dbt YAML and requires that every `ref` is a gold model, a staging or intermediate model or a seed (`handbook/tools/gen_reference.py:911` (`staging`)), and that every SQL file in `dbt/models/marts` has an entry in the YAML of that folder (`handbook/tools/gen_reference.py:862` (`yml`)). Check: `./build.sh --check` in `handbook/`. Not proven: no commit adds a gold model after the catalog existed. Check on a copy: add a model and read the failure of the test.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `make dbt-parse` | exit 0, no `ERROR` line; the exact last line is not recorded, `Not proven`. Target: `Makefile:205` (`dbt-parse`) | the project parses, refs and doc blocks resolve; needs no warehouse |
| `make check` | exit 0; the pytest summary `<n> passed in <t>s`, with `<m> skipped` where there is no Java 17 (`Makefile:154` (`skip`)); exact line not recorded, `Not proven`. Target: `Makefile:157` (`check`) | `make lint` (ruff, mypy, yamllint, and `sqlfluff lint models macros tests` in `dbt/`) and the unit tests, among them the two below |
| `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) | `<n> passed in <t>s` | every plain column of a Superset dataset has a description in the dbt YAML of its model |
| `tests/unit/test_superset_bundle.py:112` (`test_every_dataset_column_is_selected_by_its_model`) | `<n> passed in <t>s` | every plain column of a Superset dataset is selected by the final `select` of its model; names only, not types or values |
| `make dbt-build` | `Done. PASS=<n> WARN=<n> ERROR=0 ...`; the run of 2026-11-20 had 0 errors and 4 warnings ([evidence](../../../docs/evidence.md)). Target: `Makefile:208` (`dbt-build`) | models build and dbt tests pass on live data; needs `make start` |

`make dbt-parse` and `make check` need no running stand. `make lint` inside `make check` reads `.env` (`Makefile:2` (`COMPOSE`)) and needs the docker CLI; `make secrets` creates `.env` (`Makefile:13` (`secrets`)). Only `make dbt-build` needs the stand.

## What writes data and who approves

- Steps 2 to 4, 6, 7 and 11 change files only. Step 5 changes files, and its import into Superset changes the running stand, see below.
- `make dbt-build` writes to `lake.gold` through Trino. Every table model is `CREATE OR REPLACE TABLE`, so the table is rebuilt in full ([dbt README](../../../dbt/README.md)).
- Pausing and unpausing `dbt_build` change the running stand, and so does the trigger (steps 1 and 10; mount and pause rules in [dbt README](../../../dbt/README.md) and [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).
- Recreating `superset-init` (step 5) replaces the bundle in the running Superset.
- Approval: the owner of the data platform approves a build into `lake.gold`, the full refresh, the pause of a DAG and the recreation of `superset-init`; the owner of the data (the business owner of the metric) approves a changed metric definition and a new column with a new meaning, as in [Change process](change-process.md#what-writes-data-and-who-approves). Writing to `lake.gold` by hand, outside dbt, is not part of this guide.

## Rollback

1. Pause `dbt_build` first, as in step 1, so that the revert does not reach `lake.gold` with the next silver merge.
2. `git revert` the commit that changed the models and tests.
3. Run `make dbt-build` again. The table is replaced with the old columns because every table model is rebuilt in full. For the incremental `mart_daily_sales` use the full refresh command of step 9.
4. A model you added and then reverted leaves its table in `lake.gold`: dbt does not drop it. Dropping a table is a destructive action that needs the approval of the owner of the data platform; on Lakekeeper a drop keeps the files for 7 days ([dbt README](../../../dbt/README.md)).
5. Unpause `dbt_build` and trigger it once, as in step 10.

Not proven: no revert of a dbt change is recorded. Check it on a copy.

## Worked example

Main sample: commit `b279ae4` added the customer state to the items of an order so that Superset can filter by state. `git show --stat b279ae4`:

| File | Change | Guide step |
|---|---|---|
| `dbt/models/marts/fct_order_items.sql` | 1 line: `o.customer_state` | 3 |
| `dbt/models/marts/_core.yml` | 44 lines: the column and descriptions of the other columns | 4 |
| `dbt/models/marts/_marts.yml` | 21 lines: descriptions of columns that already existed in `mart_daily_sales` and `mart_delivery_sla`; not step 4, the new test `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) required them | Checks |
| `tests/unit/test_dbt_bi_columns.py` | new file, 2 tests | 2 |
| `tests/unit/test_superset_bundle.py` | 2 new tests, now at `tests/unit/test_superset_bundle.py:100` (`test_every_dataset_column_is_described_in_dbt`) and `tests/unit/test_superset_bundle.py:112` (`test_every_dataset_column_is_selected_by_its_model`) | Checks |

The test lines are as of the current tree: in `b279ae4` the two tests stood at lines 97 and 109, and the check that a column is selected by the final `select` took its present form in `4a237fe`.

Other commits that cover the steps `b279ae4` leaves out:

| Commit | What it changed | Guide step |
|---|---|---|
| `4a237fe` | adds `customer_state` to the Superset dataset `fct_order_items.yaml` | 5 |
| `580e608` | metric blocks in `dbt/models/docs.md` (+47 lines), YAML descriptions switched to `doc()`, new `_exposures.yml` (+50), new `tests/unit/test_dbt_exposures.py` (+72) | 6 |
| `2d8d60e` | new models `mart_daily_sales`, `mart_delivery_sla`, `mart_seller_performance`, `int_daily_sales`, with their YAML entries and a dbt test | 6 |
| `85f84bb` | `scripts/chaos/silver-kill.sh` pauses `dbt_build`, then unpauses and triggers it once | 1 and 10 |

The live run of 2026-11-06 in [failure scenarios](../../../docs/failure-scenarios.md) shows why step 10 is needed: the Asset event of a paused `dbt_build` was lost and gold lagged silver.

Not covered by any commit: the full refresh of an incremental mart (step 9) and the rollback.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Steps 2 to 7 and the two Superset bundle tests in [Checks](add-dbt-model.md#checks) | Verified: tests cover them; samples `b279ae4`, `4a237fe`, `580e608`, `2d8d60e` |
| Steps 1 and 10 | Implemented: the script `85f84bb` does it; the loss of the event without the trigger is recorded in the live run of 2026-11-06 |
| `make dbt-build`, step 8 | Measured: 2026-11-20, 0 errors, 4 warnings ([evidence](../../../docs/evidence.md)); not run for this guide |
| Step 9 and the rollback | Not proven: no sample, the check is given in the step |
| The re-import of the bundle in step 5 and the catalog of step 11 | Not proven: no commit records them, the check is given in the step |

The guide is Implemented and Verified for a column, a metric block, an exposure and a new model, and Not proven only for the full refresh of the incremental mart, the re-import of the bundle, the catalog step and the rollback. Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels).
