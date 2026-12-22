# Facts behind the C4 System Context diagram (d01)

Scope: level 1 (C4 System Context) of marketplace-lakehouse. Title, purpose and level are written on the
diagram. The system boundary is the same as on d02: everything on d02 (replayer, PostgreSQL, Debezium,
Kafka, Spark, Iceberg, Lakekeeper, MinIO, Trino, dbt, Airflow, Superset, Grafana, Prometheus) is inside the one block.
Paths are relative to the repository root.

## Nodes

| Node or label on the diagram | Source (file:line) | Quote |
|---|---|---|
| marketplace-lakehouse, "Software system, one 16 GB laptop" | `ARCHITECTURE.md:6`, `README.md:15` | "on one 16 GB laptop", "It runs on a 16 GB laptop" |
| "Replays Olist history through PostgreSQL, captures every change with CDC, lands it in an Iceberg lakehouse and serves tested marts" | `ARCHITECTURE.md:5-6`, `README.md:11-14` | "Replay real marketplace history through an OLTP database, capture every change with CDC, land it in an Iceberg lakehouse, and serve tested analytics" |
| "Inside: replayer, PostgreSQL, Debezium, Kafka, Spark, Iceberg, Lakekeeper, MinIO, Trino, dbt, Airflow, Superset, Grafana, Prometheus" | `handbook/docs/diagrams/d02-containers/facts.md` (Nodes table), `ARCHITECTURE.md:24-54` | a short list of the main components; each has a row in the d02 facts (postgres-meta and the exporters are not named) |
| Olist Brazilian E-Commerce dataset, "External data, public" | `data/README.md:12-13`, `scripts/fetch_data.py:13` | "Brazilian E-Commerce Public Dataset by Olist, published on Kaggle as `olistbr/brazilian-ecommerce`"; `SLUG = "olistbr/brazilian-ecommerce"` |
| license CC BY-NC-SA 4.0 | `data/README.md:13` | "licensed CC BY-NC-SA 4.0" |
| 9 CSV files | `data/README.md:3`, `scripts/fetch_data.py:14-24` | "full Olist dataset, fetched by `make data`. 9 CSV files"; `FILES = (` with 9 names |
| about 100k orders | `DECISIONS.md:44` | "load the public Olist dataset (~100k orders" |
| Data analyst, "Gets: the Marketplace dashboard of 13 charts on tested gold marts" | `ARCHITECTURE.md:117-120`, `README.md:13-14` | "a dashboard `Marketplace` of 13 charts ... It reads `lake_ro.gold`"; "Trino and dbt build tested marts for Superset and Grafana" |
| Data / platform engineer, "Gets: Airflow DAGs to operate, Grafana health dashboards" | `docker/compose.yaml:541`, `:648`, `ARCHITECTURE.md:114` | Airflow UI on `:8090`, Grafana on `:3000`; "Grafana shows "Pipeline health" and "Infra"" |
| "16 alert rules to read in the UI" | `ARCHITECTURE.md:115-116`, `ARCHITECTURE.md:116` | "16 alert rules in `observability/prometheus/alerts.yml`"; "no Alertmanager, alerts are read in Prometheus and Grafana" |

## Edge labels

| Edge label | Source (file:line) | Quote |
|---|---|---|
| Olist to platform: "CSV files (make data) or the committed 2 000-order sample, replayed as real SQL DML" | `Makefile:19-20`, `README.md:84-85`, `DECISIONS.md:41-52`, `oltp/replayer/replay.py:1` | `data: ## download Olist dataset into data/raw`; "on the committed 2 000-order sample (no Kaggle account)"; `REPLAY_DATA` `raw` or `sample`; "bulk-load 80%, replay 20% on a virtual clock as real transactions"; "writing real INSERT, UPDATE and DELETE into `shop`" |
| analyst to platform: "views dashboards (Superset)" (same direction as d02) | `ARCHITECTURE.md:117`, `dbt/models/marts/_exposures.yml:4` | "Superset is the main BI layer"; exposure `marketplace_superset` |
| engineer to platform: "operates Airflow, watches Grafana" | `docker/compose.yaml:541`, `:648` | published UI ports of both (role link, as on d02) |

## Legend

Solid line: data flow. Dashed brown line: control and monitoring (the same meaning as on d02). Blue
block: software system. Light blue block: external data. Person shape: a role, not a service.

## Gaps

- The people are roles. No source names a user account type; the roles repeat d02 (`README.md:200`
  "New engineer, 1 h" is a weak source).
- superset-mcp, for MCP clients (`ARCHITECTURE.md:120`; `docker/compose.yaml:824` "MCP endpoint of
  Superset"), is a possible third consumer; it is not drawn as a person, it is inside the platform block (d02).
- The README says "about 99 000 orders, 7 tables" (`README.md:12`): the orders of the dataset; 96 163 is the row
  count of `fct_orders` (`docs/evidence.md:33`), a result of the platform, and 7 tables is the `shop` schema of the source. The dataset itself is 9 CSV files
  and about 100k orders (ADR-001), so the node uses those. `olist_geolocation_dataset.csv` is downloaded and
  not used by the platform (not verified here); the category translation is a dbt seed.
- The committed sample `data/sample` (2 000 orders, `data/README.md:4`) feeds the quick start; it is named
  in the edge label.
- The 80 % bulk load and the 20 % replay are in the edge label's source but only "replayed as real
  SQL DML" is drawn.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0,
`handbook/tools/versions.txt`) and a dark PNG from `dark.d2` into `handbook/.cache/media`; no `dark.svg`.
The same command by hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
