# Add a source table up to silver

## When to use

A new table appears in the source database (schema `shop`) and its rows must reach silver, typed and reconciled against the source. The guide stops at silver. Staging and marts over the new table are a dbt change: see [Add a dbt model, metric or gold column](add-dbt-model.md). A new column in a table that already flows is a different task: see [Add or change a column](add-column.md).

No commit has ever added an eighth table. Every step that is not covered by a partial sample is marked `Not proven` and carries a line on how to check it on a copy of the stand.

## Level and prerequisites

Level: advanced. You write SQL migrations, JSON Schema contracts and a little Python, and you know which of your actions write to the source and to the lake.

Read first:

- [Architecture, Building blocks](../architecture/building-blocks.md) and [Architecture, Runtime](../architecture/runtime.md) for the path source, Debezium, Kafka, bronze, silver.
- [Data contracts](../reference/contracts.md) for what a silver contract holds.
- [Data Reference, ERD](../data/erd.md) for the seven tables that exist.
- [Change process](change-process.md) for the order of checks and when a decision record is needed.

## Files in edit order

1. `oltp/migrations/001_schema.sql:98` (`replica`): the model for a new table, including `replica identity full`. A new table goes into a new numbered file `oltp/migrations/00N_<name>.sql` (the existing second file is `oltp/migrations/002_debezium_signal.sql:1` (`Debezium`)). Open [the model](../../../oltp/migrations/001_schema.sql).
2. `oltp/init/01-debezium.sh:21` (`shop_publication`): the publication covers the whole schema `shop`, so a new table is captured without an edit. Nothing to change. Open [the file](../../../oltp/init/01-debezium.sh).
3. `connect/shop-connector.json:16` (`table.include.list`): add `shop.<table>` to the list. Then re-register with `connect/register.sh`. Open [the file](../../../connect/shop-connector.json) and [the script](../../../connect/register.sh).
4. `contracts/silver/<table>.json`: a new contract, written like `contracts/silver/orders.json:7` (`x-primary-key`). Silver creates the table from it, `streaming/spark_jobs/silver_upsert.py:192` (`ensure_table`). Open [the example](../../../contracts/silver/orders.json) and [the contract rules](../../../contracts/README.md).
5. `streaming/spark_jobs/silver_upsert.py:41` (`PARTITIONS`) and `streaming/spark_jobs/silver_upsert.py:43` (`PROPERTIES`): only for a table that needs a special layout. Open [the file](../../../streaming/spark_jobs/silver_upsert.py).
6. `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`): the primary key of the new table. `SOURCE_TABLES` at `airflow/dags/lakehouse/settings.py:40` (`SOURCE_TABLES`) and `MAINTENANCE_TABLES` at `airflow/dags/lakehouse/settings.py:44` (`MAINTENANCE_TABLES`) follow from it. Open [the file](../../../airflow/dags/lakehouse/settings.py).
7. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): the keys and columns of the new table, as the contract declares them. Open [the file](../../../airflow/dags/lakehouse/reconcile.py).
8. `scripts/verify.sh:70-74` (`tables`): a literal of the seven table names and the check `[ "$tables" = 7 ]`. Open [the file](../../../scripts/verify.sh).
9. `dbt/models/staging/_sources.yml:24` (`sellers`) and a new `dbt/models/staging/stg_sellers.sql:8` (`source`)-like file: only if gold needs the table. Open [the sources](../../../dbt/models/staging/_sources.yml).
10. Rows that already sit in the source table: the initial snapshot of the connector is long done, so an incremental snapshot is needed, `Makefile:115` (`cdc-snapshot`), see [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table). It writes to the source.
11. A writer for the new table. On the stand the writer is the replayer: `oltp/replayer/load.py:25-30` (`HISTORY`), the list of history files, and `oltp/replayer/state.py:25-28` (`replay`), the staging tables `replay.*`. A history table also needs an insert in `oltp/replayer/replay.py:62` (`order_items`) and a line in the reset list `oltp/replayer/__main__.py:13` (`truncate`); reference data goes to `oltp/replayer/load.py:20` (`REFERENCE`). Open [load.py](../../../oltp/replayer/load.py) and [state.py](../../../oltp/replayer/state.py).
12. `scripts/lakekeeper/protect.sh:2` (`protected`): run again for the new silver table, see `OPERATIONS.md:405` (`protect.sh`). Open [the script](../../../scripts/lakekeeper/protect.sh).

Tests that carry the number or the names of the seven tables, edited in the same change:

- `tests/unit/test_contracts.py:78` (`test_every_source_table_has_exactly_one_contract`), `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`) and `tests/unit/test_contracts.py:144` (`test_contracts_cover_the_connector_table_list`).
- `tests/unit/test_reconcile.py:36` (`test_all_seven_source_tables_are_covered`).
- `tests/unit/test_dags.py:94` (`test_silver_keys_are_the_primary_keys_of_the_contracts`).
- `tests/unit/test_reconcile_sql.py:159` (`test_contracts_directory_of_the_repo_is_the_seven_tables_reconcile_knows`) and `tests/unit/test_reconcile_sql.py:174` (`test_cli_refuses_a_contract_set_that_is_not_the_seven_tables`).
- `tests/unit/test_reconcile_sql.py:98` (`test_cli_prints_one_tab_separated_line_per_silver_contract`): a literal list of the seven names.
- `tests/unit/test_verify_script.py:388` (`test_verify_script_table_literal_is_the_seven_contracts`) and the fake stack at `tests/unit/test_verify_script.py:61` (`echo`), which answers 7.
- `tests/unit/test_chaos_silver_kill.py:17` (`TABLES`) and `tests/unit/test_chaos_silver_kill.py:313` (`test_the_tables_of_the_fake_are_the_contracts`).
- `tests/unit/test_reconcile_postgres.py:46` (`ROWS`), `tests/unit/test_reconcile_postgres.py:102` (`LOAD_ORDER`) and `tests/unit/test_reconcile_postgres.py:206` (`test_the_seed_covers_every_table_reconcile_knows`). These need a Postgres and run only in CI.

The names and numbers "seven" in these tests and in `verify.sh` are places to edit, not checks to weaken. They compare one list with another (contracts against the connector, against `TABLES`, against `SILVER_KEYS`, against the literal in `verify.sh`). When you add a contract the list on one side grows and the other side must follow. The test fails first, and that is the point: it tells you which place you forgot. Do not loosen an assertion to make it pass.

## Steps

Each step has a label in [Status](add-source-table.md#status) and in the [worked example](add-source-table.md#worked-example). The order matters in three places: the silver table must exist before the Airflow settings name it, the image with the contract must exist before the connector sends events of the new table, and the DAGs that read the settings stay paused until the first reconcile is green.

1. Write the test first. Start with a place that counts tables, for example `tests/unit/test_reconcile.py:36` (`test_all_seven_source_tables_are_covered`): rename it and let it expect the new contract. Run `uv run pytest tests/unit/test_reconcile.py -q` and see it fail. Not proven: no commit adds a table, so no red run of this kind is recorded. Check on a copy: add `contracts/silver/<table>.json` and read which tests of the list above go red.
2. Write the migration `oltp/migrations/00N_<name>.sql` after `oltp/migrations/001_schema.sql:98` (`replica`): `create table shop.<table>`, primary key, `alter table shop.<table> replica identity full`. Not proven: no commit adds a source table through a migration. Note that `tests/unit/test_contracts.py:18` (`SCHEMA_SQL`) reads only `001_schema.sql`, and `source_tables()` at `tests/unit/test_contracts.py:44` (`source_tables`) matches only the types its regex knows (`tests/unit/test_contracts.py:22` (`COLUMN`)). A table from a later file is invisible to `tests/unit/test_contracts.py:78` (`test_every_source_table_has_exactly_one_contract`) and `tests/unit/test_contracts.py:88` (`test_contract_matches_the_source_table`), so that test must learn the later migrations. Extending it is a strengthening, not a weakening. Check on a copy: add the migration and run `uv run pytest tests/unit/test_contracts.py -q`.
3. Apply it: `make migrate` (`Makefile:22` (`migrate`)); the line it prints for a file is `applied <file>` (`oltp/replayer/migrations.py:59` (`applied`)). It writes to the source database and needs approval, see [What writes data and who approves](add-source-table.md#what-writes-data-and-who-approves). Not proven: no run for a new table is recorded. Check on a copy of the source database: `psql` lists the table in `shop`.
4. Write `contracts/silver/<table>.json`: `x-source-table`, `x-primary-key`, `required`, and for each column `type` and `x-silver-type` by the table in [contracts/README.md](../../../contracts/README.md). Add `shop.<table>` to `table.include.list` at `connect/shop-connector.json:16` (`table.include.list`) in the file only; it is not registered yet. Check: `uv run pytest tests/unit/test_contracts.py -q`; `tests/unit/test_contracts.py:144` (`test_contracts_cover_the_connector_table_list`) compares the two. A contract change is recorded in `DECISIONS.md` (`contracts/README.md:3` (`DECISIONS.md`)); write the entry in the same change. Not proven: the seven contracts come with `d8b00cd`, so the format is proven and the addition is not. Check on a copy: add the file and run the test.
5. Only for a table with a layout of its own: `streaming/spark_jobs/silver_upsert.py:41` (`PARTITIONS`) and `streaming/spark_jobs/silver_upsert.py:43` (`PROPERTIES`); today only `orders` has one. Check: `make test-spark SPARK_TESTS=test_silver_upsert.py`. Not proven: no sample adds a table with a layout.
6. Edit the literal and the number in `scripts/verify.sh:70-74` (`tables`): the new name, `[ "$tables" = 8 ]` and the text `of the 8 source tables`, which `tests/unit/test_verify_script.py:388` (`test_verify_script_table_literal_is_the_seven_contracts`) also reads. Then the other places that hold the seven names, listed above. Check: `uv run pytest tests/unit -q -k "verify_script or reconcile_sql or reconcile or chaos_silver_kill"`. Not proven: no sample edits these places. Risk, from reading the code and not run: the fake stack in `tests/unit/test_verify_script.py:61` (`echo`) answers 7 to the count of tables, so the healthy-stack tests may need the fake to answer 8. Check on a copy.
7. Rebuild the Spark image, because the contracts are copied into it (`streaming/Dockerfile:36` (`contracts`), named build context at `docker/compose.yaml:308` (`contracts`)). The recorded command is `docker compose ... --profile core build spark-bronze` (`OPERATIONS.md:777` (`build`), in [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)); `make start` also rebuilds it (`Makefile:37` (`spark-bronze`)). Do this before the connector is registered: silver sends the events of a table without a contract to the quarantine as `no_contract` (`streaming/spark_jobs/silver_upsert.py:294` (`no_contract`)), and quarantined events are not retried ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). Not proven: no rebuild for a new contract is recorded. Check on a copy: after step 12 run in Trino `select source_table, reason, count(*) from silver.quarantine group by 1, 2` and see no `no_contract` row for the new table.
8. Create the silver table. `ensure_table` creates it for every contract at the start of a merge (`streaming/spark_jobs/silver_upsert.py:315` (`ensure_table`)). The DAG skips the merge unless bronze has a snapshot that silver has not merged (`airflow/dags/silver_upsert.py:44` (`bronze_has_new_snapshot`), `airflow/dags/lakehouse/checks.py:14` (`remembered`)), so the table appears with the first merge after a new bronze snapshot, not on a bare trigger. Check, read only: `select count(*) from lake_ro.silver.<table>` in the read-only catalog, connected as in [Connect and query gold](query-gold.md#steps) but without `--user superset` and with `--catalog lake_ro --schema silver`: `superset` may read only the gold marts (`docker/trino/etc/rules.json:12` (`superset`)), and for the default CLI user `lake_ro` is read-only too (`OPERATIONS.md:319` (`everyone`)); it returns 0 until rows arrive. Not proven: no run for a new contract is recorded.
9. Pause `dq_checks` before the next edit. `airflow/dags` is mounted into the running Airflow (`docker/compose.yaml:571` (`airflow`) for the scheduler and `docker/compose.yaml:597` (`airflow`) for the DAG processor), so a saved edit is live. `dq_checks` reads `SILVER_KEYS` and `TABLES`; while the new table has no rows, or the source has rows that silver has not got, its reconcile can fail (inference from the code, not run). `iceberg_maintenance` reads the same settings for its `optimize`; with the table from step 8 in place it has nothing to fail on. Pausing it as well needs the approval of the owner of the data platform (ADR-025, [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)). A pause of `dq_checks` longer than 30 minutes fires `DqChecksStale` (`observability/prometheus/alerts.yml:114` (`DqChecksStale`)), so keep it short and expect the alert. Check: the DAG shows as paused in the Airflow UI. Not proven: the pause is not recorded for a table change.
10. Edit `SILVER_KEYS` at `airflow/dags/lakehouse/settings.py:30` (`SILVER_KEYS`) and `TABLES` at `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`). Check: `uv run pytest tests/unit/test_dags.py::test_silver_keys_are_the_primary_keys_of_the_contracts tests/unit/test_reconcile.py -q`, last line ends with `passed`. Not proven: no sample adds an entry to either. If the table feeds gold, `GOLD_PAIRS` is built from `TABLES` (`airflow/dags/lakehouse/reconcile.py:142` (`GOLD_PAIRS`)); the gold side is step 16.
11. Register the connector with the new list: `bash connect/register.sh`. It creates the Kafka topic of the table from `table.include.list` (`connect/register.sh:20` (`table.include.list`)); bronze reads every topic that matches `streaming/spark_jobs/settings.py:24` (`bronze_topic_pattern`), so it takes the topic without a code edit. This changes the Debezium connector and needs approval. Check: `make connector-status` (`Makefile:118` (`connector-status`)) shows `RUNNING`. Not proven: re-registration with a changed list is not recorded. Check on a copy: register and run `make kafka-topics` (`Makefile:89` (`kafka-topics`)).
12. Give the table a writer. Without one it stays empty, and `make reconcile` compares nothing against nothing, so a green result proves nothing. Reference data without timestamps goes to `oltp/replayer/load.py:20` (`REFERENCE`) and straight into `shop`. A history table goes to `oltp/replayer/load.py:25-30` (`HISTORY`), has a staging table in `oltp/replayer/state.py:25-28` (`replay`), an insert in `oltp/replayer/replay.py:62` (`order_items`) like the children of an order, and a line in the reset list `oltp/replayer/__main__.py:13` (`truncate`) used by `make replay-reset`. A replayer run writes to the source and spends the replay budget, so it needs approval. Not proven: no table was added to the replayer. Check on a copy: load a short history file and see rows in `shop.<table>`, then in silver, before you trust a reconcile.
13. Load the rows that already sit in the source table with `make cdc-snapshot TABLES="shop.<table>"` (`Makefile:115` (`cdc-snapshot`); the script is `connect/snapshot.sh:2` (`snapshot`)). It inserts a row into the signal table, so it writes to the source and needs approval. For a new table silver holds no streamed position for any key, so the snapshot fills it; a key that silver already has from the stream is never changed by a snapshot ([ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)). The path is proven by `1029e48`; the new table through it is `Not proven`. Check on a copy: Trino `select count(*)` of the table equals the source count.
14. Protect the new table. OPERATIONS says to run `scripts/lakekeeper/protect.sh` again when a new silver table appears (`OPERATIONS.md:405` (`protect.sh`)); it only sets the `protected` flag in the catalog and reads it back, and it needs approval. Not proven: not recorded for a new table. Check on a copy: run it and read the flag of the new table.
15. Verify, then unpause. The full `make verify` refuses with exit 2 while `airflow-scheduler` runs (`scripts/verify.sh:43` (`scheduler`)), so it needs `silver_upsert` paused and the scheduler stopped first. That is an action on the stand and needs the approval of the owner of the data platform ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). Without that approval run `make verify-fast`; it reads only and does not run the merge, so the new contract is not exercised by it. Last line `verify ok`. Then start the scheduler, unpause `silver_upsert` and last `dq_checks` (and `iceberg_maintenance` if you paused it). Not proven: no run on 8 tables.
16. If gold needs the table: `dbt/models/staging/_sources.yml:24` (`sellers`) and a `stg_<table>.sql` like `dbt/models/staging/stg_sellers.sql:8` (`source`), then the steps of [Add a dbt model, metric or gold column](add-dbt-model.md). Not proven: no sample adds a source or a staging model for a new silver table.

## Checks

| Command | Expected last line | What it proves |
|---|---|---|
| `make lint` `Makefile:138` (`lint`) | exit 0, no last line recorded, `Not proven` | style of the changed Python, SQL and YAML |
| `make test` `Makefile:154` (`test`) | exit 0, the pytest summary `<n> passed` | the unit tests above, including those that carry the seven tables; the tests of `tests/unit/test_reconcile_postgres.py` need a Postgres and run only in CI ([CI](../../../OPERATIONS.md#ci)) |
| `make check` `Makefile:157` (`check`) | exit 0 | `lint` and `test` together |
| `make test-spark SPARK_TESTS=test_silver_upsert.py` `Makefile:167` (`test-spark`) | exit 0 | `ensure_table` and the merge with the new contract, in the Spark image |
| `make verify` `Makefile:62` (`verify`) | `verify ok` ([OPERATIONS](../../../OPERATIONS.md#daily-commands)) | bronze holds every Kafka record once, silver matches Postgres on 8 tables, the literal of `scripts/verify.sh:70-74` (`tables`) matches |
| `make verify-fast` `Makefile:65` (`verify-fast`) | `verify ok` | the same, reads only, no merge |

A change in `contracts/` or `streaming/` is proven by the full `make verify` only after the image rebuild of step 7, because code and contracts are baked into the image and only the full run merges bronze into silver with them; `make verify-fast` does not. The full verify writes to the lake and refuses while the scheduler runs, see step 15.

The `reconcile` result is empty evidence while the table has no rows on either side. Check the row count of the new table in the source before you read `verify ok` as proof. This is step 12.

## What writes data and who approves

| Action | Writes to | Approves |
|---|---|---|
| Edits of files in `contracts/`, `streaming/`, `tests/`, `scripts/` and `make check` | the working tree | nobody beyond review |
| A saved edit in `airflow/dags` | the running Airflow at once: the mount is live | the owner of the data platform, with the DAGs paused first (steps 9 and 10) |
| `make migrate` | the source database: a new table | the owner of the data platform and the owner of the data |
| `bash connect/register.sh` | the Debezium connector configuration and the Kafka topics | the owner of the data platform |
| `make cdc-snapshot` | the signal table in the source, then the CDC stream | the owner of the data platform and the owner of the data |
| Rebuild of the Spark image, pause and unpause of DAGs, stop of the scheduler | the stand | the owner of the data platform |
| The first `silver_upsert` run | creates `lake.silver.<table>` through `ensure_table` | the owner of the data platform |
| `scripts/lakekeeper/protect.sh` | the `protected` flag in the catalog | the owner of the data platform |
| A replayer run that loads the new table | the source database, the replay budget | the owner of the data platform and the owner of the data |
| `make verify` (full) | silver, if bronze is newer | the owner of the data platform |

Writing into the source is a gated action. The owner of the data platform and the owner of the data approve it before it runs. The connector settings are on the same list. Silver is created only from the contract by `ensure_table`; creating or altering the silver table by hand is not part of this guide.

## Rollback

1. Pause `dq_checks` and `silver_upsert`, then `git revert` the commit with the migration, contract, settings, `TABLES`, `verify.sh` and tests, and rebuild the image. Unpause both when the table is out of the settings.
2. A table that was created in the source stays there: the migration runner records files and has no down step. Dropping a table in the source or in silver is a destructive action that needs the approval of the owner of the data platform. On Lakekeeper a drop of a silver table removes its files after the 7-day soft delete, and at once with `PURGE`; a protected table refuses a drop (step 14). See [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog).
3. Remove `shop.<table>` from `connect/shop-connector.json` and re-register with approval.

Not proven: no rollback of a source table is recorded. Check it on a copy of the stand, not on the live one.

## Worked example

No commit added an eighth table. Three commits did the parts that this guide repeats. They prove the form of each part, not the addition.

| Commit | `git show --stat` | Guide steps |
|---|---|---|
| `d8b00cd` | 7 files under `contracts/silver/`, `contracts/README.md`, `streaming/spark_jobs/contracts.py`, `tests/unit/test_contracts.py` (219 lines), envelope fixtures | 4: the format of a contract and the tests that compare it with the source |
| `1ec9df4` | `streaming/spark_jobs/silver_upsert.py` (184 lines), `streaming/Dockerfile` (the `COPY --from=contracts` line), `tests/unit/test_silver_upsert.py` (338 lines), `OPERATIONS.md`, `docker/compose.yaml` | 8: `ensure_table` creates silver tables from the contracts, and the image gets the contracts (`COPY --from=contracts`, the fact of step 7) |
| `1029e48` | `connect/snapshot.sh`, `oltp/migrations/002_debezium_signal.sql`, `connect/register.sh`, `connect/shop-connector.json` (1 line), `DECISIONS.md` (ADR-019) | 2, 11, 13: the form of a migration file under `oltp/migrations`, `connect/register.sh` with the connector line, and the incremental snapshot |

What is not proven, step by step:

- Steps 1 to 3: the migration of a new `shop` table. `002` creates a signal table outside `shop`, not a captured table.
- Steps 5 to 7: a table layout, the literal of `verify.sh` and the other places with seven names, the image rebuild for a new contract.
- Steps 8 to 10: the first run for a new contract, the pause of `dq_checks`, the entries in `SILVER_KEYS` and `TABLES`.
- Step 11: re-registration with a changed list.
- Step 12: the replayer for a new table. This is the step most likely to be forgotten, and the reconcile hides it.
- Steps 14 to 16: `protect.sh`, the verify on 8 tables, dbt over the new table.

## Status

| Part | Label |
|---|---|
| Files and line anchors | Implemented: the code exists |
| Contract format, `ensure_table` for the seven contracts, the signal table and the incremental snapshot (steps 4 and 13) | Verified: tests cover them and `d8b00cd`, `1ec9df4`, `1029e48` are the samples; the new table through them is Not proven |
| The tests that count seven tables | Verified: they exist; they are the places to edit, not changed for an eighth table |
| Steps 1 to 3, 5 to 12, 14 to 16 | Not proven: no commit adds a table, the check is given in the step |
| Rollback | Not proven: no sample |

Labels are defined in [Architecture, Status labels](../architecture/index.md#status-labels). The guide as a whole is Not proven for the addition of a new table.
