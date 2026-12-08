# Add or change a column

## When to use

A table that already flows to silver gets a new column in the source, and the column must reach silver (and maybe gold). A column in gold only, computed from silver, is a dbt change: see [Add a dbt model, metric or gold column](add-dbt-model.md). A whole new table is a different task: see [Add a source table up to silver](add-source-table.md).

Only the source and the replayer part of this change has a sample. Everything after the source (contract, silver, dbt) is `Not proven`, and the guide says so at each step.

## Level and prerequisites

Level: advanced. You edit a source migration, a silver contract and the order in which a running pipeline accepts a new schema.

Read first:

- [Data contracts](../reference/contracts.md) for what a silver contract holds and how types map.
- [Architecture, Runtime](../architecture/runtime.md) and [Architecture, Cross-cutting concepts](../architecture/concepts.md) for how an event reaches silver and what a quarantine is.
- [Add a dbt model, metric or gold column](add-dbt-model.md) for everything after silver.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

1. A migration in the source: a new numbered file in `oltp/migrations/`, or, for a change that lands in the middle of the stream, `oltp/migrations/evolution/003_orders_sales_channel.sql:4` (`sales_channel`). Open [the sample](../../../oltp/migrations/evolution/003_orders_sales_channel.sql).
2. The replayer, if it writes the table: `oltp/replayer/replay.py:50` (`INSERT_ORDER_WITH_CHANNEL`) and the setting `oltp/replayer/settings.py:40` (`replay_schema_evolution_at`). Open [replay.py](../../../oltp/replayer/replay.py).
3. The silver contract `contracts/silver/<table>.json`: a new property with `type` and `x-silver-type`, the rules are at `contracts/README.md:37` (`ALTER`). The sample column `sales_channel` is not in `contracts/silver/orders.json` today. Open [the contract of orders](../../../contracts/silver/orders.json) and [the rules](../../../contracts/README.md).
4. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): the column of the table, as the contract declares it. For `orders`, `order_items`, `products` and `sellers` the gold pairs are built from `TABLES`, `airflow/dags/lakehouse/reconcile.py:142` (`GOLD_PAIRS`), so the gold model must select the column in the same change: `dbt/models/marts/fct_orders.sql:3` (`select`) for orders. Open [the file](../../../airflow/dags/lakehouse/reconcile.py).
5. The silver table itself: `ALTER TABLE lake.silver.<table> ADD COLUMN`. This is not a file. It is a statement that the owner of the data platform approves, see [What writes data and who approves](add-column.md#what-writes-data-and-who-approves).
6. The dbt layer: staging and marts, as in [Add a dbt model, metric or gold column](add-dbt-model.md). Required when the table feeds gold (see step 6 in Steps); optional only for `customers`, `payments` and `reviews`, which `GOLD_PAIRS` does not list.

Tests that guard the change:

- `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) and `tests/unit/test_contracts.py:153` (`test_evolution_migration_adds_sales_channel`).
- `tests/unit/test_replay_evolution.py:116` (`test_mark_behind_the_clock_applies_once_then_orders_carry_a_channel`), a test of the replayer part.
- `tests/unit/test_reconcile.py:27` (`test_columns_follow_the_contract`): the columns in `TABLES` follow the contract.
- `tests/unit/test_reconcile.py:41` (`test_gold_columns_exist_in_the_model`): a column in `GOLD_PAIRS` must be selected by the gold model.
- `tests/unit/test_reconcile_postgres.py:46` (`ROWS`): the seed of the CI job with a Postgres. It builds `shop` from the top level of `oltp/migrations` only (`tests/unit/test_reconcile_postgres.py:169` (`pending`)) and inserts the columns of `TABLES` (`tests/unit/test_reconcile_postgres.py:172` (`columns`)). Risk, from reading the code and not run: a column in `TABLES` whose migration lives in `evolution/` is missing from that database and the CI job fails. The test runs only in CI ([CI](../../../OPERATIONS.md#ci)).

Two limits of the contract test, both from `tests/unit/test_contracts.py`. It reads the source from `oltp/migrations/001_schema.sql` and from the `evolution/` folder, with a regex that knows only `varchar`, `text`, `integer` and `timestamp` (`tests/unit/test_contracts.py:26` (`ADD_COLUMN`)). A column from a regular `00N_*.sql`, or a `numeric` column, makes `test_contract_matches_the_source_table` fail until the test learns it. Extending the test is a strengthening. The `enum` of a contract is compared with the CHECK constraints of `001_schema.sql` only (`tests/unit/test_contracts.py:106` (`source_domains`)); the sample migration adds its own CHECK (`oltp/migrations/evolution/003_orders_sales_channel.sql:6` (`constraint`)), so a domain in the contract for such a column is not guarded by the test.

## Steps

Each step has a label in [Status](add-column.md#status) and in the [worked example](add-column.md#worked-example). The DAGs `silver_upsert`, `dq_checks` and `dbt_build` stay paused from step 4 to step 10: `airflow/dags` is mounted into the running Airflow (`docker/compose.yaml:571` (`airflow`) for the scheduler and `docker/compose.yaml:597` (`airflow`) for the DAG processor), so the `TABLES` edit reaches `dq_checks` as soon as it is saved, and `dq_checks` compares the column with silver and with the source.

1. Write the test first. For a new column in an existing table, extend the check of the source migration, as `tests/unit/test_contracts.py:153` (`test_evolution_migration_adds_sales_channel`) does for `sales_channel`. Run it and see it fail. Check: `uv run pytest tests/unit/test_contracts.py -q` fails on the new column. Verified for the source part: `db3e27f` added this kind of test.
2. Write the source migration, `oltp/migrations/evolution/003_orders_sales_channel.sql:4` (`sales_channel`): `alter table ... add column`, nullable and with no default, so rows written before stay null. A column that the source has and the contract does not know yet is ignored, not an error (`contracts/README.md:39` (`ignored`)), so the source may go first. Check: `uv run pytest tests/unit/test_contracts.py -q`, last line ends with `passed`. Verified for the evolution path by `db3e27f`. A regular numbered migration of an existing table is `Not proven`: no commit does it, and see the limits of the contract test above. Check on a copy: add the file, run `make migrate` against a copy of the source database and run the test.
3. Apply it to the source. On the sample path the replayer applies the file when its virtual clock reaches `REPLAY_SCHEMA_EVOLUTION_AT` (`oltp/replayer/settings.py:40` (`replay_schema_evolution_at`)); `make migrate` does not see that folder (`tests/unit/test_replay_evolution.py:48` (`test_migration_lives_outside_make_migrate`)). So set the variable and run the replayer; a replayer run writes to the source and spends the replay budget, and needs approval. Not proven on the stand: migration 003 has not run there (`OPERATIONS.md:252-253` (`003_orders_sales_channel`)). Check on a copy: set the variable to a time already passed and read `applied` in the replayer log.
4. Pause `silver_upsert`, `dq_checks` and `dbt_build` before any edit of the contract, of `TABLES` or of a gold model: `airflow dags pause <dag_id>` in the scheduler container (`OPERATIONS.md:572` (`pause`)), and wait for a running `merge` to end. Reason: from the moment the Spark image holds the new contract and the silver table has no such column, every run fails the schema check at `streaming/spark_jobs/silver_upsert.py:206-213` (`actual`); and `dq_checks` selects the new column from silver and the source. Pausing needs the approval of the owner of the data platform. A pause of `dq_checks` longer than 30 minutes fires `DqChecksStale` (`observability/prometheus/alerts.yml:114` (`DqChecksStale`)), so keep it short and expect the alert. Check: the three DAGs show as paused in the Airflow UI. Not proven: the pause as part of a column change is not recorded.
5. Add the property to `contracts/silver/<table>.json`. A contract change is recorded in `DECISIONS.md` (`contracts/README.md:3` (`DECISIONS.md`)); write the entry in the same change. Check: `uv run pytest tests/unit/test_contracts.py -q`; `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) compares the contract with the source table. Not proven: `sales_channel` is not in `contracts/silver/orders.json`, so no commit adds a column to a contract. Check on a copy: add a property to a copy of the contract and run the test.
6. Add the column to `TABLES` at `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`) and, for a table in `GOLD_PAIRS`, to the gold model in the same change, because `tests/unit/test_reconcile.py:41` (`test_gold_columns_exist_in_the_model`) fails until the model selects it, and the silver-gold compare in `dq_checks` needs it. For `orders` that is `dbt/models/marts/fct_orders.sql:3` (`select`) with its YAML, by the steps of [Add a dbt model, metric or gold column](add-dbt-model.md); `make dbt-build` for it writes to `lake.gold`, so the order is: contract, `TABLES`, model, then `ALTER TABLE` (step 8), then the build after the silver column exists. Check: `uv run pytest tests/unit/test_reconcile.py -q`; `tests/unit/test_reconcile.py:27` (`test_columns_follow_the_contract`) goes red until the contract and `TABLES` agree. Not proven: no sample edits `TABLES` or a gold model for a new column.
7. Rebuild the Spark image, because the contracts are copied into it (`streaming/Dockerfile:36` (`contracts`)). The recorded command is `docker compose ... --profile core build spark-bronze` (`OPERATIONS.md:777` (`build`), [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)); `make start` also rebuilds it (`Makefile:37` (`spark-bronze`)). Not proven: no rebuild for a changed contract is recorded. Check on a copy: with the DAG paused, stop the scheduler and run `make silver`, which needs approval; it must fail with the text of step 8 until the column exists.
8. Add the column to the silver table. By hand this is `ALTER TABLE lake.silver.<table> ADD COLUMN <name> <type>` ([contracts/README.md](../../../contracts/README.md)). The engine and the type name are open: the contract speaks Spark types (`string`, `timestamp_ntz`), `make trino` (`Makefile:86` (`trino`)) speaks Trino types, and no commit records the mapping. `ensure_table` does not add a column: it raises `RuntimeError` with the text `Align the contract and the table (ALTER TABLE ... ADD COLUMN) first.` at `streaming/spark_jobs/silver_upsert.py:212` (`Align`) when the sets differ (`streaming/spark_jobs/silver_upsert.py:208` (`actual`)). An `ALTER TABLE` by hand is forbidden without the approval of the owner of the data platform: do not run it before that approval is written down. Not proven: no run of this ALTER is recorded. Check on a copy: run it on a stack copy, then let the next merge run after a new bronze snapshot (the DAG skips the merge without one, `airflow/dags/silver_upsert.py:44` (`bronze_has_new_snapshot`)) and read the column with `select` in `lake_ro.silver.<table>`, connected as in [Connect and query gold](query-gold.md#steps) but without `--user superset`, which may read only the gold marts.
9. The pause holds through steps 7 and 8: with the old image and the new column the check fails on `unexpected` as well (`streaming/spark_jobs/silver_upsert.py:211` (`unexpected`)), so the order of the two steps does not matter while all three DAGs are paused.
10. Unpause `dbt_build` and `dq_checks`, then `silver_upsert`: `airflow dags unpause <dag_id>`; trigger `dbt_build` once by hand, because Airflow does not queue the Asset event of a paused DAG (step 10 of the guide Add a dbt model, metric or gold column). Check: the next run of each ends green. Not proven: not recorded.
11. Old rows. New events fill the column, older rows stay null (`contracts/README.md:37` (`ALTER`)). Do not expect an incremental snapshot to fill them: a key for which silver already holds a streamed position is never changed by a snapshot ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)). A backfill is an `UPDATE` in the source: it flows through CDC with its own position and reaches silver; it writes to the source and needs the approval of the owners of the data and of the data platform. A column filled by a `DEFAULT` on existing rows is not carried by a snapshot for such keys, and `make reconcile` then reports a difference (reading of ADR-019, not run). Not proven for a column. Check on a copy: backfill one row, run the merge and read the row in silver.
12. dbt for the tables outside `GOLD_PAIRS` and for the marts built on the new column: the steps of [Add a dbt model, metric or gold column](add-dbt-model.md). Not proven: no commit carries a column from the source to gold.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `uv run pytest tests/unit/test_contracts.py tests/unit/test_replay_evolution.py tests/unit/test_reconcile.py -q` | last line ends with `passed` | contract against source, replayer evolution, `TABLES` against the contract, gold columns against the model |
| `make check` `Makefile:157` (`check`) | exit 0 | `lint` and the unit tests; the Postgres job of `tests/unit/test_reconcile_postgres.py` runs only in CI |
| `make test-spark SPARK_TESTS=test_silver_upsert.py` `Makefile:167` (`test-spark`) | exit 0 | `ensure_table` and the merge in the Spark image |
| `make verify` `Makefile:62` (`verify`) | `verify ok` ([OPERATIONS](../../../OPERATIONS.md#daily-commands)) | bronze, silver and the source agree on rows, keys, sums and values |
| `make verify-fast` `Makefile:65` (`verify-fast`) | `verify ok` | the same, reads only, no merge |

A change in `contracts/` is proven by the full `make verify` only after the image rebuild of step 7, because code and contracts are baked into the image and only the full run merges bronze into silver with them; `make verify-fast` does not. The full verify writes to silver, and it refuses with exit 2 while `airflow-scheduler` runs (`scripts/verify.sh:43` (`scheduler`)): stop the scheduler first, with `silver_upsert` paused, which needs the approval of the owner of the data platform ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).

## What writes data and who approves

| Action | Writes to | Approves |
|---|---|---|
| Edits of files outside `airflow/dags`, `make check` | the working tree | nobody beyond review |
| A saved edit in `airflow/dags` (`TABLES`) | the running Airflow at once: the mount is live | the owner of the data platform, with `dq_checks` paused first |
| A saved edit under `dbt/` (`docker/compose.yaml:572` (`dbt`)) | the running Airflow at once: the mount is live | the owner of the data platform; pause `dbt_build` as in step 1 of [Add a dbt model, metric or gold column](add-dbt-model.md#steps), unpause and trigger it as in its step 10 |
| Source migration (`make migrate` or the evolution file through the replayer) | the source database; the replayer spends the replay budget | the owner of the data platform and the owner of the data |
| Pause and unpause of `silver_upsert`, `dq_checks` and `dbt_build`, rebuild of the Spark image, stop of the scheduler | the stand | the owner of the data platform |
| `ALTER TABLE lake.silver.<table> ADD COLUMN` | the silver table | the owner of the data platform; forbidden by hand without it |
| A backfill `UPDATE` in the source | the source database and the CDC stream | the owners of the data and of the data platform |
| `make verify` (full) | silver, if bronze is newer | the owner of the data platform |

The contract change is a gate of its own: `OPERATIONS.md:252-253` (`003_orders_sales_channel`) records that the contract change waits for the owner. Between the rebuild of the image with the new contract and the `ALTER TABLE` every run of `silver_upsert` fails the schema check, which is why the DAGs are paused first.

## Rollback

1. Decide first: keep the column in silver, or drop it. The schema check also fails on an unexpected column (`streaming/spark_jobs/silver_upsert.py:211` (`unexpected`)), so a reverted contract with the column still in silver fails every run. Dropping a column is a destructive action and needs the approval of the owner of the data platform.
2. Pause `silver_upsert`, `dq_checks` and `dbt_build`.
3. `git revert` the commit with the contract, `TABLES`, the gold model and the tests, and rebuild the image. For a table in `GOLD_PAIRS` revert the dbt change in the same step and rebuild gold by the steps of [Add a dbt model, metric or gold column](add-dbt-model.md#rollback).
4. A source column is removed by a new migration, not by deleting the old file; the old file stays in the record of applied files.
5. Unpause `dbt_build` and `dq_checks`, then `silver_upsert`; trigger `dbt_build` once by hand.

Not proven: no rollback of a column is recorded. Check it on a copy of the stand.

## Worked example

Commit `db3e27f` made `orders` gain a column `sales_channel` in the middle of the replay. `git show --stat db3e27f` lists 9 files:

| File | Change | Guide step |
|---|---|---|
| `oltp/migrations/evolution/003_orders_sales_channel.sql` | new file, 7 lines | 2 |
| `oltp/replayer/replay.py` | 41 lines: apply the file at a virtual time, insert with the channel | 3 |
| `oltp/replayer/settings.py` | 12 lines: `replay_schema_evolution_at` | 3 |
| `tests/unit/test_contracts.py` | 45 lines, among them the check of the evolution migration | 1, 2 |
| `tests/unit/test_replay_evolution.py` | new file, 157 lines | 1, 3 |
| `tests/unit/test_settings.py`, `oltp/README.md`, `.env.example` and one planning note | settings test and documentation | 3 |

The commit proves the source side: the migration, the replayer that applies it once, and the tests. It contains no contract, no silver and no dbt change. What is not proven, as a fact from the repository:

- Steps 4 to 10: the pause, the contract property, `TABLES` with the gold model, the image, the `ALTER TABLE` and the unpause. `contracts/silver/orders.json` has no `sales_channel`, and `OPERATIONS.md:252-253` (`003_orders_sales_channel`) says migration 003 has not run on the stand.
- Step 11: old rows.
- Step 12: dbt.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Source migration and replayer (steps 1 to 3, evolution path) | Verified: tests cover them and `db3e27f` is the sample; not run on the stand (step 3 on the stand: Not proven) |
| A regular numbered migration, the contract test for it, the Postgres job of CI | Not proven: no sample, the check is given in the step |
| Pause, contract, `TABLES` with the gold model, image, `ALTER TABLE`, unpause (steps 4 to 10) | Not proven: no sample, the check is given in the step |
| Old rows, dbt (steps 11 and 12), rollback | Not proven |

Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels). Everything after the source is Not proven.
