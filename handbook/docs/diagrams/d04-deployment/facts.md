# Facts behind the Deployment diagram (d04)

Scope: one host, Docker Compose profiles as groups, containers inside with the memory limit and the
published port. Title, purpose and level are written on the diagram. Paths are relative to the
repository root. The diagram shows 27 container nodes (one per service of `docker/compose.yaml`, kafka-ui included), 8 profile groups, 1 host zone, 1 note and a legend.
Memory is the `deploy.resources.limits.memory` line of the service; the port is the `ports:` line, always
`${BIND_IP:?set BIND_IP in .env}` and `BIND_IP=127.0.0.1` (`.env.example:6`).

## Containers (memory limit, port, profile)

| Node | Profile (file:line) | Memory (file:line) | Port (file:line) |
|---|---|---|---|
| postgres-oltp | core `:60` | 768M `:83` | 5432 `:74` |
| postgres-meta | core `:504` | 512M `:522` | 5433 `:513` |
| kafka | core `:88` | 1280M `:120` | 9092 to 29092 `:111`, host listener `OPERATIONS.md:82-84` |
| kafka-connect | core `:128` | 1792M `:166` | 8083 `:156` |
| minio | core `:180` | 512M `:198` | 9000, 9001 `:188-189` |
| lakekeeper | core `:250` | 256M `:269` | 8181 `:259` |
| spark-bronze | core `:311` | 2560M `:345` | 4040, 4041 `:328-329` |
| oltp-replayer (dashed) | core `:431` | 256M `:455` | 8000 `:445`; "not started by make start": `Makefile:36` "core without the replayer container", `:77` `replay-live` |
| minio-init (dashed, one-shot) | core `:207` | no limit, `compose.yaml:5-6` | none |
| lakekeeper-migrate (dashed, one-shot) | core `:228` | 128M `:244` | none |
| lakekeeper-bootstrap (dashed, one-shot) | core `:278` | 128M `:299` | none |
| trino | query `:461` | 3584M `:496` | 8080 `:485` |
| airflow-api-server | orchestrate `:530` | 700M `:555` | 8090 `:541` |
| airflow-scheduler | orchestrate `:561` | 900M `:584` | none |
| airflow-dag-processor | orchestrate `:590` | 500M `:607` | none |
| spark-silver (dashed, one-shot) | jobs `:401` | 2048M `:422` | 4042 declared `:414` (comment "Spark UI while the run lasts"); publishing at run time not verified, see Gaps |
| spark-orders-per-minute | stateful `:355` | 1792M `:391` | 4043 `:377` |
| prometheus | obs `:613` | 300M `:630` | 9090 `:621` |
| grafana | obs `:635` | 512M `:662` | 3000 `:648` |
| kafka-exporter | obs `:667` | 64M `:684` | none |
| postgres-exporter | obs `:689` | 64M `:708` | none |
| statsd-exporter | obs `:714` | 64M `:726` | none |
| container-exporter | obs `:736` | 128M `:752` | none |
| superset | bi `:762` | 1280M `:791` | 8088 `:781` |
| superset-mcp | bi `:838` | 512M `:864` | 5008 `:854` |
| superset-init (dashed, one-shot) | bi `:797` | 1024M `:821` | none |
| kafka-ui | tools `:870` | 400M `:881` | 8085 `:877` |

All lines are in `docker/compose.yaml`. "no port" means the service has no `ports:` key.
One-shot jobs: `compose.yaml:3-6`, `ARCHITECTURE.md:194-195`.

## Group labels and notes

| Text on the diagram | Source | Quote |
|---|---|---|
| Host: one laptop, WSL2 capped at 12 GB | `README.md:76`, `ARCHITECTURE.md:196` | "use WSL2 with 12 GB (`.wslconfig`)"; "WSL2 is capped at 12 GB" |
| Every published port is bound to 127.0.0.1 (BIND_IP) | `OPERATIONS.md` section "Ports (all on 127.0.0.1)", `docker/compose.yaml:1-2` | "every published port is bound to `${BIND_IP}`" |
| core: make start; 7680M without oltp-replayer and one-shot jobs (OPERATIONS.md gives the date 2026-11-10; the diagram has no dates) | `Makefile:36-37`, `OPERATIONS.md:27` | "`core` without `oltp-replayer` 7680 ... one-shot jobs not counted" |
| query: with make start; 3584M | `Makefile:37`, `OPERATIONS.md:27` | `--profile core --profile query up -d ... trino`; "`trino` 3584" |
| orchestrate: make up PROFILE=orchestrate; 2100M (2026-11-10) | `OPERATIONS.md:26`, `:27` | "`make start && make up PROFILE=orchestrate`"; "`orchestrate` 2100" |
| obs: make up PROFILE=obs; 1132M (2026-11-10) | `OPERATIONS.md:27` | "`make up PROFILE=orchestrate,obs`"; "`obs` 1132" |
| bi: make up PROFILE=bi; 1792M = superset 1280M + superset-mcp 512M; superset-init (1024M, one-shot) is not in the sum (OPERATIONS.md says "~1.8 GB", "1024M while `superset-init` runs") | `OPERATIONS.md:28` | "~1.8 GB of limits (superset 1280M, superset-mcp 512M)" |
| stateful: make up PROFILE=stateful; +1792M (OPERATIONS.md says "+1.75 GB") | `OPERATIONS.md:29` | "+1.75 GB limit" |
| tools: make up PROFILE=tools; +400M (OPERATIONS.md says "+0.4 GB") | `OPERATIONS.md:30` | "`make up PROFILE=tools` ... +0.4 GB" |
| jobs: Airflow silver_upsert every 5 min, or make silver | `ARCHITECTURE.md:189`, `airflow/dags/silver_upsert.py:30`, `:52`, `Makefile:113` | "`jobs` for the one-shot `spark-silver` that Airflow launches"; `schedule="*/5 * * * *"`; `merge = DockerOperator(`; `make silver` runs the same container by hand (`$(COMPOSE) --profile core run --rm --no-deps spark-silver`) |
| Note: all profiles except tools together, 20 containers, measured at rest (the diagram gives no date or figure; OPERATIONS.md: 2026-11-10, 6.0 GiB) | `OPERATIONS.md:32` | "All profiles except `tools` ran together on 2026-11-10: 20 containers, 6.0 GiB in `docker stats` at rest" |
| Note: 14496 MiB of limits | `OPERATIONS.md:27` | "14.2 GB limits (14496 MiB on 2026-11-10: `core` without `oltp-replayer` 7680, `trino` 3584, `orchestrate` 2100, `obs` 1132" |

The per-service limits add up to those sums: orchestrate 700+900+500=2100, obs 300+512+3x64+128=1132.

## Gaps

- spark-silver port 4042 is declared in compose (`docker/compose.yaml:414`). `make silver` runs
  `docker compose run` (`Makefile:113`), which does not publish service ports without `--service-ports`,
  and the DockerOperator (`airflow/dags/silver_upsert.py:52`) sets no port binding. Whether 4042 is
  published in a real run: not verified.
- Dashed style rule: one-shot services (`restart: "no"`: minio-init, lakekeeper-migrate,
  lakekeeper-bootstrap, spark-silver, superset-init; `docker/compose.yaml:3-6`) and oltp-replayer, which
  `make start` does not bring up (`Makefile:36`). superset-mcp, spark-orders-per-minute and kafka-ui are
  long-running and drawn solid.
- Limits are the compose caps, not real use; the real figure is the note (6.0 GiB at rest).
- No network, volumes, health checks or dependencies between containers are drawn.
- `make up PROFILE=obs` is the pattern of `Makefile:39`; the docs show `PROFILE=orchestrate,obs`.
- The host box does not model Docker itself or WSL2 internals.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0,
`handbook/tools/versions.txt`) and a dark PNG from `dark.d2` into `handbook/.cache/media`; no `dark.svg`.
The same command by hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
