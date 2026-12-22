# A safe first run { #безопасный-первый-запуск }

What you can do on the stack without risk (read-only commands), and what needs separate approval and leads to writes or data loss. Audience: a newcomer who is about to run the project. Unfamiliar words: [Glossary](glossary.md).

The stack is a set of containers on your machine with real state: Postgres data, Kafka topics, lake files, Spark checkpoints. Some commands read this state, some change it, some destroy it, and the name of a command does not always show which. The rule of the first session: read only at first, write only on purpose, destroy only after you understand what exactly will be lost. Full descriptions of the commands stay in [OPERATIONS](../../../OPERATIONS.md); this page names them and sorts them by risk.

## If there is no stack yet { #если-стенда-ещё-нет }

The code is in the [repository on GitHub](https://github.com/nikolayGU/marketplace-lakehouse). You can bring the stack up from a clean clone on a small sample from the repository by following [README, Quick start](../../../README.md#quick-start). These commands create state from scratch, they do not change someone else's. `make bootstrap` does a lot: it starts the stack, applies migrations, registers the Debezium connector, loads data into the source, runs `make verify` (which does a silver merge) and sets table protection through `scripts/lakekeeper/protect.sh`. No step deletes anything ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)). Which profiles to start together and how much memory they need: [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together). Before changing anything in the network settings, read [README, Limits and security](../../../README.md#limits-and-security): all ports are bound to `127.0.0.1`, and this should not be changed.

Docker needs a Compose version that understands optional `depends_on` entries with `required: false` (`docker/compose.yaml:359`). The stack runs on Docker Compose v5.5.1 (measured 2026-12-08, `docker compose version`). The minimum version is not checked: the [Compose reference on `depends_on`](https://docs.docker.com/reference/compose-file/services/#depends_on) describes `required` without a version. Not proven.

## Level 1: read only { #уровень-1-только-чтение }

These commands write nothing to Postgres, Kafka, bronze, silver or gold. Start with them.

| What | Why | Described in |
|---|---|---|
| `make verify-fast` | check bronze and compare silver with Postgres without a merge; the last line is `verify ok` | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| `make reconcile` | compare Postgres with silver on 7 tables; read only | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver), [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make report` | facts about the state of the stack, including containers that fell over after the laptop slept | [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts) |
| `make status`, `make logs S=<service>`, `make kafka-topics`, `make connector-status`, `make replay-status` | look at containers, logs, topics, the connector, the replayer position | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --execute "<select>"` (catalog `lake_ro`, no `--user`) | read tables of all layers, bronze, silver and gold; the connector only reads. With `--user superset` only the gold marts are visible. `make trino` is not needed for reading: it opens the writable catalog `lake` | [Read commands](../learn/07-silver.md#команды-на-чтение), [Query gold](../guides/query-gold.md), [OPERATIONS, Access control](../../../OPERATIONS.md#access-control) |
| Interfaces: Grafana, Superset, Airflow, Lakekeeper UI | look at dashboards, DAGs and catalog tables | [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001) |

What to know about these commands:

- `make verify-fast` and `make verify` are not the same. `make verify` runs a silver merge before checking and writes to silver: that is already level 2.
- `make psql` and `make trino` open a session in which you can also write. Only what you type yourself is safe: `select`, `show`, `describe`.
- The Airflow and Lakekeeper interfaces open without a login, and every Airflow visitor is an administrator ([README, Limits and security](../../../README.md#limits-and-security)). Browse, but do not press Trigger or Unpause: this starts writes (level 2). Of the lake tables, Superset and Grafana read only the gold marts, through the catalog `lake_ro`; Grafana also shows Prometheus metrics ([README, What is proven](../../../README.md#what-is-proven), [OPERATIONS, Access control](../../../OPERATIONS.md#access-control), [evidence, Status](../../../docs/evidence.md#status)).
- If `make verify-fast` refuses before the checks, it says the reason: Trino, the catalog or MinIO do not answer, or the replayer answers on port 8000. This is a refusal to start, not broken data ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)).

## Level 2: writes data { #уровень-2-пишет-данные }

These commands are needed in the work, but each writes something. Run them knowing where they write, and one at a time.

| What | Where it writes | Described in |
|---|---|---|
| `make secrets`, `make start`, `make up PROFILE=<name>` | create `.env` and the containers; `make up` is never called with the profile `jobs`: its only service `spark-silver` does the silver merge, and it is started only by `make silver` or a DAG; the profile `stateful` starts `orders_per_minute`, and it writes to `lake.silver.orders_per_minute` | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together), [OPERATIONS, Stateful job](../../../OPERATIONS.md#stateful-job) |
| `make bootstrap` | migrations and initial source data, registering the Debezium connector, the silver merge through `make verify`, Lakekeeper table protection | [README, Quick start](../../../README.md#quick-start), [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make replay-burst SECONDS=<n>`, `make replay-start`, `make replay-live` | change Postgres, spend the limited replay budget ([Glossary, Replay budget](glossary.md#источник-и-поток-изменений)), the changes go further down the chain | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together) |
| `make silver`, `make verify` | the merge into silver | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert) |
| `make dbt-build` | the `lake.gold` tables; there must be one writer to gold | [README, Quick start](../../../README.md#quick-start) |
| Unpause or trigger a DAG in Airflow | start silver merges and the gold build; `iceberg_maintenance` runs optimize on silver at night | [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow), [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance) |
| `make cdc-snapshot` | rereads the source into Kafka topics | [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest) |
| `make iceberg-demo` | starts the container `spark-silver`, but writes only to the sandbox `lake.demo` and does not touch bronze or silver; needs a filled silver | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |

Spending the replay budget and writes to silver and bronze are the steps worth agreeing with the owner of the data platform ([who approves](../guides/change-process.md#what-writes-data-and-who-approves)). The chain of writes goes further: a change in Postgres leads to bronze, then to silver, then to gold ([architecture in 5 minutes](architecture-in-5-minutes.md)).

## Level 3: breaks state or deletes data { #уровень-3-ломает-состояние-или-удаляет-данные }

Do not run these on a stack that has anything to lose until you have read the description and understood what cannot be brought back.

| What | What happens | Described in |
|---|---|---|
| `make chaos-<name>` | deliberately breaks services (kills Spark, Connect, Kafka, Postgres) and checks recovery | [OPERATIONS, Failure scenarios](../../../OPERATIONS.md#failure-scenarios) |
| `make replay-reset` | clears the `shop` tables with `TRUNCATE`; Debezium skips such events, bronze and silver stay, and `make reconcile` turns red on the row count (so OPERATIONS says; evidence has no run of this scenario, Not proven) | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make nuke` | deletes volumes, checkpoints and data; asks for confirmation | [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks), [OPERATIONS, Backup](../../../OPERATIONS.md#backup) |
| `make down` | stops and removes the containers of the chosen profiles: while they are gone, changes are not ingested; volumes and data stay. Without `PROFILE` it stops only `core`, so first read what is running | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `DROP TABLE` and REST `DELETE` in Lakekeeper | an ordinary delete is soft: the files are deleted after 7 days, until then the table, per the Lakekeeper documentation, can be restored (undrop was not tried on this stack); `DROP ... PURGE` and `force=true` delete the files at once, with no way back; the bronze and silver tables are protected (`make bootstrap` protects the 9 that exist when it runs; `silver.orders_per_minute` appears only with the profile `stateful` and stays unprotected until `protect.sh` is run again), and the catalog answers an ordinary delete with 409, but `force=true` bypasses the protection | [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog), [evidence, ADR-005](../../../docs/evidence.md#adr-005-catalog-side-by-side-and-cutover) |
| `expire_snapshots`, `remove_orphan_files`, `maintenance` commands | delete snapshots and files; there is no regular backup | [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance) |
| Deleting a Spark checkpoint prefix | for silver the next run rereads all of bronze (long, same result); a new bronze checkpoint reads Kafka from `earliest` and appends everything again: bronze is append-only, so duplicates appear, and `make verify` fails on the offsets check. This is a manual decision (including `make cdc-snapshot` for what left Kafka by retention), nothing is restored automatically; not checked on a live stack | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert), [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest), [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

About recovery, honestly: there is no regular backup, RPO and RTO are not defined, recovery from a backup was not checked. The "recovery" procedure is `make nuke && make bootstrap`, that is, a rebuild from scratch ([OPERATIONS, Backup](../../../OPERATIONS.md#backup), [README, Limits and security](../../../README.md#limits-and-security)).

## Order of the first session { #порядок-первой-сессии }

1. Read [what this platform is](what-is-this.md) and [architecture in 5 minutes](architecture-in-5-minutes.md).
2. Make sure the stack is up: `make status`.
3. `make verify-fast`: it must end with `verify ok` ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)).
4. Read the data through the catalog `lake_ro`: the command from level 1, examples by layer in [lesson 7, read commands](../learn/07-silver.md#команды-на-чтение), the gold marts in [Query gold](../guides/query-gold.md#query-steps). Do not open `make trino` for analysis: it connects the catalog `lake`, which can write.
5. Open Superset (the marts and the business numbers, the [Marketplace dashboard](../data/dashboard.md)) and Grafana (the pipeline health and its own dashboard `Marketplace` over the whole history, do not compare its numbers with Superset, see [the Grafana dashboard with the same name](../data/dashboard.md#the-grafana-dashboard-with-the-same-name)) if their profiles are up.
6. Only then decide whether a write is needed, and go through level 2 one command at a time.

Look up an unfamiliar term in the [Glossary](glossary.md).

## Sources { #sources }

- [README, Quick start](../../../README.md#quick-start)
- [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)
- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [README, Limits and security](../../../README.md#limits-and-security)
- [OPERATIONS, Failure scenarios](../../../OPERATIONS.md#failure-scenarios)
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
