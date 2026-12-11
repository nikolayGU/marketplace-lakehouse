# Container restarted or target down (ContainerRestarting, ScrapeTargetDown)

## ContainerRestarting

Symptom: alert `ContainerRestarting` (warn): `docker_container_start_time_seconds` of a compose
container changed in the last 15 minutes. `docker restart` moves the start time, while
`RestartCount` follows only the restart policy. The label `name` says which container. It does
not count the one-shot services (`minio-init`, `lakekeeper-migrate`, `lakekeeper-bootstrap`,
`superset-init`), nor `lakehouse-silver-merge` and `docker compose run` containers: their names do
not end in a number. `spark-bronze` in a loop also fires `SparkRestartLoop`
([`spark-stalled.md`](spark-stalled.md)).

1. Which one and why: `docker inspect -f '{{.RestartCount}} {{.State.OOMKilled}}' <name>`.
   `OOMKilled` true: the memory limit; `docker stats --no-stream` shows use against it. A limit
   change is a compose change for the owner. `RestartCount` above 0: the restart policy ran; read
   `make logs S=<service>`. Both 0: someone ran `docker restart` or `compose up` recreated it.
2. Planned restarts, nothing to fix (the alert is noisy by design, 15 minutes after each):
   the verify cycle stops the scheduler (`make verify` refuses while it runs,
   `scripts/verify.sh:43-50`) and starts it again; `superset` is restarted after an edit of
   `superset_config.py` (OPERATIONS.md, "Superset").
3. After a Docker restart `kafka-exporter` and `lakekeeper` start before their dependencies are
   healthy and start again, so the alert burns for 15 minutes. Wait, then `make status`
   until all are `healthy`; `make report` lists containers that stayed down.
4. The stateful job (`spark-orders-per-minute`, profile `stateful`) was seen failing after a
   host sleep, with `RestartCount` 1: the restart policy brought it back and its checkpoint was
   intact. Check the log for `Resuming at batch N` ([`spark-stalled.md`](spark-stalled.md), step 4).
5. A merge killed by a chaos script or a timeout starts again under the same name; it is not
   counted. The retry shows in Airflow as `try_number` 2 (OPERATIONS.md, scenario 10b).

Reproduce: `docker restart <name>` of any compose container; the alert fired 15 s after the
restart (OPERATIONS.md, scenarios 5 and 8).

## ScrapeTargetDown

Symptom: alert `ScrapeTargetDown` (warn): `up == 0` for 2 minutes for a Prometheus target. The job
`spark-orders-per-minute` is excluded: it is down by design without `PROFILE=stateful`. A target
that is down silences its own alerts, so fix this first.

1. Which target: `curl -s 127.0.0.1:9090/api/v1/targets | python3 -c 'import json,sys; t=json.load(sys.stdin)["data"]["activeTargets"]; print(sorted((x["labels"]["job"], x["health"]) for x in t if x["health"] != "up"))'`
2. The container behind the job: `make status`. Down or unhealthy: `make logs S=<service>`.
3. `container-exporter` down with a permission error in its log: `DOCKER_GID` in `.env`; an empty
   container list fails the scrape too, which means `COMPOSE_PROJECT_NAME` does not match the stack.
   Exporter healthchecks and what else can fail: [`observability/README.md`,
   Notes](../../observability/README.md#notes).
4. Prometheus itself down: no rule is evaluated and nothing is delivered (no Alertmanager).
   `make report` lists project containers that are down although their policy is
   `unless-stopped`.

What goes quiet while a target is down (jobs in `observability/prometheus/prometheus.yml:10-33`
(`job_name`), rules in `observability/prometheus/alerts.yml`):

| Target (job) | Alerts that stay silent while it is down |
|---|---|
| `postgres-exporter` | `SlotWalRetainedHigh`, `SlotWalHeldIdle`. CDC does not depend on the exporter: look at the slot by hand, step 3 of [`slot-wal-growth.md`](slot-wal-growth.md) |
| `statsd-exporter` | `AirflowDagFailed`, `SilverGoldNotCompared`, `GoldStaleAtRest`, `CdcStalledSourceWrites`; by the rules (a reading, no exact time promised): the `absent` rules of `FreshnessAbove15m` and `DqChecksStale` fire after their `for: 15m` (`observability/prometheus/alerts.yml:102` (`15m`)), the `last_over_time` rules keep the last value for up to an hour (`observability/prometheus/alerts.yml:91` (`last_over_time`)), and `DqChecksStale` with `cause="stale"` fires once the last stamp is 30 minutes old |
| `container-exporter` | `ContainerRestarting`, `SparkRestartLoop` |
| `spark-bronze` | `SparkNoBatch5m` (stuck rule); its `gone` rule fires after 5 minutes |
| `kafka-connect` | none: `ConnectorNotRunning` is an `absent()` rule and fires, so read the connector before trusting its cause |
| `kafka-exporter` | none: no rule reads its metrics |

The reverse case: `/metrics` of `postgres-exporter` answers 200 with the database down
(`docker/compose.yaml:700` (`pg_up`)), so `ScrapeTargetDown` stays quiet and the slot metrics are
missing. Check `pg_up` in Prometheus. No rule watches `pg_up` or the absence of the slot metrics
(`observability/prometheus/alerts.yml`): adding one is the owner's decision. The container healthcheck does look for `pg_up 1`, so `make status` shows `postgres-exporter` as unhealthy (`docker/compose.yaml:701` (`pg_up`)).

Reproduce: stop an exporter and wait 2 minutes. Not run live: covered by promtool
(`make alerts-test`).

## After a host or Docker Desktop restart

A restart of the host or of Docker Desktop can leave containers that look alive and are not.
On 2026-12-11 `postgres-exporter`, which mounts a single file, stopped with `Exited (127)`; other containers that mount a single file may behave the same. Containers that mount a folder can
stay `Up` with an empty folder. Airflow then lists 0 DAGs, so `silver_upsert` and `dq_checks` are
not scheduled and `DqChecksStale` and `FreshnessAbove15m` follow. Seen on 11.12.2026.

1. Stopped containers: `make report` (section "stopped containers", `scripts/report.sh:26-52`) or `docker ps -a`.
2. Folder mounts that may be empty (`docker/compose.yaml:538` (`airflow/dags`), `docker/compose.yaml:539` (`dbt`), `docker/compose.yaml:483` (`trino`), `docker/compose.yaml:618` (`prometheus`), `docker/compose.yaml:644` (`provisioning`), `docker/compose.yaml:645` (`dashboards`)): the Airflow trio `airflow-api-server`, `airflow-scheduler` and `airflow-dag-processor` (DAGs and dbt), `trino`, `prometheus`, `grafana` (provisioning and dashboards). Check, for example, `docker exec lakehouse-airflow-dag-processor-1 ls /opt/airflow/dags` (it must list `dq_checks.py`) and `docker exec lakehouse-airflow-scheduler-1 ls /opt/dbt`.
3. `make report` does not see an empty folder: it reads only name, policy, state and exit code of stopped containers.
4. The fix is `docker restart <names>` for an empty folder and `docker start <name>` for `Exited (127)`. Both need the approval of the owner of the data platform.
