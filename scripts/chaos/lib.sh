#!/usr/bin/env bash
# Helpers for scripts/chaos/*.sh. Sourced, not run.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
set -a
# shellcheck source=/dev/null
. "$ROOT/.env"
set +a
COMPOSE=(docker compose --env-file "$ROOT/.env" -f "$ROOT/docker/compose.yaml")

# Aligned table for people, bare values for scripts.
trino() { "${COMPOSE[@]}" exec -T trino trino --catalog lake --output-format ALIGNED --execute "$1"; }
trino_value() { "${COMPOSE[@]}" exec -T trino trino --catalog lake --output-format TSV --execute "$1"; }
psql_value() { "${COMPOSE[@]}" exec -T postgres-oltp psql -U "$OLTP_USER" -d "$OLTP_DB" -Atc "$1"; }
kafka() { "${COMPOSE[@]}" exec -T kafka "/opt/kafka/bin/$1" --bootstrap-server localhost:9092 "${@:2}"; }

# _probe <limit> <command...>: run the command under `timeout -k 2 <limit>` with stdin closed and
# its output in a temporary file (a child that lived on would keep a pipe open). Sets probe_rc and
# probe_err for the caller; probe_out, the file, is global for the INT trap of verify.sh to remove.
# timeout starts the command in a process group of its own and, on GNU, kills the group after the
# limit; uutils (the host) kills only the command after -k, so a child of `docker compose` can
# outlive it. Without --foreground a Ctrl+C does not reach timeout: verify.sh
# traps it and exits when the probe ends, <limit> + 2 s at most. Called directly, not inside
# $(...) (the trap would wait for the whole substitution), and without such a trap, the script
# would go on: bash takes the probe for having handled the signal.
_probe() {
  local limit=$1
  shift
  probe_out=$(mktemp -t trino_probe.XXXXXX.log)
  probe_rc=0
  timeout -k 2 "$limit" "$@" </dev/null >"$probe_out" 2>&1 || probe_rc=$?
  probe_err=$(cat "$probe_out")
  rm -f "$probe_out"
}

# trino_up: three probes in a row, each with its own limit of TRINO_PROBE_WAIT seconds (default 20),
# so a refusal comes within 3 * (TRINO_PROBE_WAIT + 2) s at most. First `select 1` (Trino itself),
# then `show schemas` in catalog lake (Trino to Lakekeeper), then a health check of MinIO run
# inside the trino container against $S3_ENDPOINT, the endpoint of its catalog
# (docker/trino/etc/catalog/lake.properties). The second is needed because `select 1` passes while
# Lakekeeper is down, the third because `show schemas` lists namespaces and does not read MinIO:
# with MinIO down every bronze query fails, and a caller that waits on bronze reads that as Kafka
# lagging for its whole limit. The third is no query on a table: Trino caches table metadata
# (manifest lists, manifests, row counts; `iceberg.metadata-cache.enabled`, true by default), and
# `select 1 from bronze.cdc_events limit 1` reads no data file (`explain analyze` with MinIO up:
# `Input: 70 rows (0B)`, no physical input). Seen: `$manifests` answered with MinIO down.
# What it shows: MinIO answers from the host of Trino by the endpoint of its
# catalog. What it does not: credentials, permissions, that the bucket or the files of a table
# exist. It needs curl in the trino image (without it the refusal reads "object store (MinIO)
# fails: ...curl: command not found"). curl gets the same limit (-m, passed as $1), since timeout
# ends the exec on the host and not curl in the container. $S3_ENDPOINT stays literal here, the
# shell in the container expands it.
# On failure the reason is left in trino_up_err (not on stderr: no redirect is then open when a
# trap fires) and the status is 1. Call it directly, not inside $(...), so that a trap runs
# between the probes.
trino_up() {
  local limit=${TRINO_PROBE_WAIT:-20}
  # timeout 0 means no limit, and a word is its own error: both are refused before any probe.
  if ! [[ $limit =~ ^[0-9]+(\.[0-9]+)?$ ]] || ! awk -v n="$limit" 'BEGIN { exit !(n >= 1) }'; then
    trino_up_err="TRINO_PROBE_WAIT must be a number of seconds, at least 1: got '$limit'"
    return 1
  fi
  _probe "$limit" "${COMPOSE[@]}" exec -T trino trino --execute 'select 1'
  # 124: the limit ended it, 137: it ignored that and was killed 2 s later. Anything else is an
  # answer, an error such as a container that is not running.
  case $probe_rc in
    0) ;;
    124 | 137)
      trino_up_err="Trino does not answer within $limit s: ${probe_err:-no output}"
      return 1
      ;;
    *)
      trino_up_err="Trino probe failed: ${probe_err:-no output}"
      return 1
      ;;
  esac
  _probe "$limit" "${COMPOSE[@]}" exec -T trino trino --catalog lake --execute 'show schemas'
  case $probe_rc in
    0) ;;
    124 | 137)
      trino_up_err="Trino answers, but catalog lake does not answer within $limit s:"
      trino_up_err+=" ${probe_err:-no output}"
      ;;
    *)
      trino_up_err="Trino answers, but catalog lake fails (Lakekeeper?):"
      trino_up_err+=" ${probe_err:-no output}"
      ;;
  esac
  [ "$probe_rc" = 0 ] || return 1
  _probe "$limit" "${COMPOSE[@]}" exec -T trino sh -c \
    'curl -sfS -o /dev/null -m "$1" "$S3_ENDPOINT/minio/health/live"' _ "$limit"
  case $probe_rc in
    0) return 0 ;;
    124 | 137)
      trino_up_err="Trino and catalog lake answer, but the object store (MinIO) does not answer"
      trino_up_err+=" within $limit s: ${probe_err:-no output}"
      ;;
    *)
      trino_up_err="Trino and catalog lake answer, but the object store (MinIO) fails:"
      trino_up_err+=" ${probe_err:-no output}"
      ;;
  esac
  return 1
}

# wait_until <seconds> <what> <command...>: run the command every 3 s until it succeeds. On a
# timeout the last attempt's error output is shown, since that is usually the real cause.
wait_until() {
  local limit=$1 what=$2 err=""
  local deadline=$((SECONDS + limit))
  shift 2
  until err=$("$@" 2>&1 >/dev/null); do
    if ((SECONDS >= deadline)); then
      echo "timed out after $limit s waiting for $what${err:+: $err}" >&2
      return 1
    fi
    sleep 3
  done
}

# Silent on success. The container is removed on exit, so the log is kept in a file and its
# path printed with the last lines when the run fails.
run_silver() {
  local log
  log=$(mktemp -t silver_upsert.XXXXXX.log)
  if ! make -C "$ROOT" --no-print-directory silver >"$log" 2>&1; then
    tail -40 "$log" >&2
    echo "silver_upsert failed, full log: $log" >&2
    return 1
  fi
  rm -f "$log"
}

# merge_silver [run id]: bring silver up to bronze with its one writer. While the Airflow scheduler
# runs that is silver_upsert, triggered here (the DAG must not be paused: run_dag waits
# for a queued run until it times out); with the scheduler stopped it is `make silver`.
merge_silver() {
  local ids
  ids=$("${COMPOSE[@]}" --profile '*' ps -q airflow-scheduler) || {
    echo "docker compose ps failed: cannot tell who writes silver, not merging" >&2
    return 2
  }
  if [ -n "$ids" ]; then
    run_dag silver_upsert "${1:-chaos-$(date -u +%Y%m%dT%H%M%S)}"
  else
    run_silver
  fi
}

# fail <message...>: the message after FAIL: on stderr, then exit 1.
fail() { echo "FAIL: $*" >&2; exit 1; }

# container_of <service>: the id of the running container of a compose service, found through
# compose so it works under any COMPOSE_PROJECT_NAME. Returns 1 with the service name on stderr
# when none runs (ps -q lists running containers only; a stopped one needs `docker start`).
container_of() {
  local id
  id=$("${COMPOSE[@]}" --profile '*' ps -q "$1") && [ -n "$id" ] || {
    echo "no running container for service $1" >&2
    return 1
  }
  printf '%s\n' "$id"
}

healthy() { [ "$(docker inspect -f '{{.State.Health.Status}}' "$1" 2>/dev/null)" = healthy ]; }

# service_healthy <service>: the container of a compose service reports healthy. Looked up by id,
# so it works under any COMPOSE_PROJECT_NAME (a fresh clone runs as lakehouse-fresh).
service_healthy() {
  local id
  id=$("${COMPOSE[@]}" --profile '*' ps -q "$1") && [ -n "$id" ] && healthy "$id"
}

# replay_burst <real seconds> [VAR=value ...]: play the schedule on the host, then stop. The
# replayer resumes from its saved virtual clock, so a burst spends only what it plays. It never
# exits by itself, so any status but timeout's 124 is a failure and shows the log tail.
# --foreground keeps timeout in the caller's process group, so a script that runs the burst as a
# job of its own group stops all of it with one kill.
replay_burst() {
  local seconds=$1 rc=0 log
  shift
  log=$(mktemp -t replay_burst.XXXXXX.log)
  (cd "$ROOT" && env REPLAY_SPEED="${CHAOS_REPLAY_SPEED:-720}" "$@" PYTHONPATH=oltp \
    timeout --foreground "$seconds" .venv/bin/python -m replayer start >"$log" 2>&1) || rc=$?
  if [ "$rc" -ne 124 ]; then
    tail -20 "$log" >&2
    echo "replayer exited $rc, full log: $log" >&2
    return 1
  fi
  rm -f "$log"
}

# The replayer's virtual clock; fails when there is no replay state (`replayer status` exits 1).
virtual_now() {
  (cd "$ROOT" && PYTHONPATH=oltp .venv/bin/python -m replayer status) |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["virtual_now"])'
}

# Returns 2, so a script under set -e stops with 2 before it touches anything.
no_other_replayer() {
  if curl -sf -o /dev/null --max-time 2 http://127.0.0.1:8000/health; then
    echo "a replayer already answers on :8000 (oltp-replayer or make replay-start); stop it" \
      "first: the burst cannot bind the port and that replayer keeps playing at REPLAY_SPEED" >&2
    return 2
  fi
}

# Bronze has caught up with Kafka: the end offset of each non-empty partition equals bronze's
# highest offset there plus one. A failed or empty Kafka listing counts as not caught up.
kafka_ends() {
  kafka kafka-get-offsets.sh --topic 'oltp\.shop\..*' --time -1 | awk -F: '$3 > 0' | sort
}
bronze_ends() {
  trino_value "select topic || ':' || cast(kafka_partition as varchar) || ':'
                      || cast(max(kafka_offset) + 1 as varchar)
               from bronze.cdc_events group by topic, kafka_partition" | sort
}
bronze_caught_up() {
  local k b
  k=$(kafka_ends) && [ -n "$k" ] && b=$(bronze_ends) || return 1
  [ -z "$(comm -23 <(printf '%s\n' "$k") <(printf '%s\n' "$b"))" ]
}

# Per topic partition: copies of one offset, and holes between the lowest and highest offset.
bronze_offsets_report() {
  trino "select topic, kafka_partition, count(*) - count(distinct kafka_offset) as duplicates,
                max(kafka_offset) - min(kafka_offset) + 1 - count(distinct kafka_offset) as missing
         from bronze.cdc_events group by 1, 2 order by 1, 2"
}

# bronze_offsets_report for scripts: 1 when some topic partition holds an offset twice or misses
# one between its lowest and highest offset, 2 when the query fails.
bronze_offsets_ok() {
  local bad
  bad=$(trino_value "select count(*) from (
                       select 1 from bronze.cdc_events group by topic, kafka_partition
                       having count(*) > count(distinct kafka_offset)
                          or max(kafka_offset) - min(kafka_offset) + 1
                            > count(distinct kafka_offset))") || return 2
  [ "$bad" = 0 ]
}

connector_running() {
  curl -sf http://127.0.0.1:8083/connectors/shop-connector/status | python3 -c '
import json, sys
d = json.load(sys.stdin)
running = d["connector"]["state"] == "RUNNING"
sys.exit(not (running and d["tasks"] and all(t["state"] == "RUNNING" for t in d["tasks"])))'
}

# slot_reattached <pid>: a walsender other than <pid> streams shop_slot. After a kill,
# connect-status can still hold the dead worker's RUNNING records; Postgres cannot.
slot_reattached() {
  [ "$(psql_value "select active and active_pid <> $1 from pg_replication_slots
                   where slot_name = 'shop_slot'")" = t ]
}

# Every silver contract, Postgres against silver's live rows (scripts/reconcile_sql.py): row count,
# md5 of the sorted primary keys, the sum of each decimal column, and the row fingerprint of the
# dq_checks DAG (airflow/dags/lakehouse/reconcile.py): every column of every row, so a changed
# value under the same keys is a difference too. 1 when any table differs, 2 when a query fails or
# returns nothing. Counts alone miss a lost row that an undeleted one offsets.
reconcile() {
  local t pg_sql lake_sql pg_values_sql lake_values_sql pg lake pg_values lake_values sql status=0
  local -a p l
  sql=$(python3 "$ROOT/scripts/reconcile_sql.py" "$ROOT/contracts/silver") || return 2
  # fd 3: docker compose exec inside the loop would otherwise read the remaining lines.
  while IFS=$'\t' read -r -u 3 t pg_sql lake_sql pg_values_sql lake_values_sql; do
    pg=$(psql_value "$pg_sql") || return 2
    lake=$(trino_value "$lake_sql") || return 2
    pg_values=$(psql_value "$pg_values_sql") || return 2
    lake_values=$(trino_value "$lake_values_sql") || return 2
    # Two empty answers are equal: a query that returned nothing is not a match.
    [ -n "$pg" ] && [ -n "$lake" ] && [ -n "$pg_values" ] && [ -n "$lake_values" ] || {
      echo "$t: a reconcile query returned nothing" >&2
      return 2
    }
    read -r -a p <<<"$pg"
    read -r -a l <<<"$lake"
    printf '%-12s postgres %8s  silver %8s  rows %-4s keys %-4s sums %s  values %s\n' "$t" \
      "${p[0]}" "${l[0]}" "$([ "${p[0]}" = "${l[0]}" ] && echo ok || echo DIFF)" \
      "$([ "${p[1]}" = "${l[1]}" ] && echo ok || echo DIFF)" \
      "$(if [ ${#p[@]} -eq 2 ]; then echo -; elif [ "${p[*]:2}" = "${l[*]:2}" ]; then
           echo "ok (${p[*]:2})"; else echo "DIFF (postgres ${p[*]:2}, silver ${l[*]:2})"; fi)" \
      "$([ "$pg_values" = "$lake_values" ] && echo ok || echo DIFF)"
    [ "$pg" = "$lake" ] || status=1
    [ "$pg_values" = "$lake_values" ] || status=1
  done 3<<<"$sql"
  return "$status"
}

# Events bronze holds more than once with the same LSN, ingested since <utc 'YYYY-MM-DD HH:MM:SS'>.
# Both copies must be ingested after that time: after a Connect kill the first copy can be up to
# offset.flush.interval.ms (60 s) older than the kill, so start the window before that.
lsn_duplicates_since() {
  trino "select source_table, count(distinct key) as keys_repeated, count(*) as events_repeated,
                sum(copies - 1) as extra_events
         from (select source_table, key, lsn, count(*) as copies from bronze.cdc_events
               where ingest_ts >= timestamp '$1' and lsn is not null
               group by 1, 2, 3 having count(*) > 1)
         group by 1 order by 1"
}

# The Airflow CLI inside the scheduler container.
airflow_cli() { "${COMPOSE[@]}" exec -T airflow-scheduler airflow "$@"; }

# dag_run_state <dag_id> <run_id>: queued, running, success or failed; missing before it exists.
dag_run_state() {
  airflow_cli dags list-runs "$1" -o json 2>/dev/null | python3 -c '
import json, sys
lines = sys.stdin.read().splitlines()
start = next((i for i, line in enumerate(lines)
              if line.strip() in ("[", "[]") or line.lstrip().startswith("[{")), None)
runs = json.loads("\n".join(lines[start:])) if start is not None else []
print(next((r["state"] for r in runs if r["run_id"] == sys.argv[1]), "missing"))' "$2"
}

# run_dag <dag_id> <run_id> [conf json]: trigger one run and wait up to RUN_DAG_WAIT seconds
# (default 900) for it to end: 0 on success, 1 when it failed or did not end in time. It never
# unpauses: a run of a paused DAG stays queued, and unpausing silver_upsert is the caller's call.
run_dag() {
  local dag=$1 run=$2 conf=${3:-"{}"} state limit=${RUN_DAG_WAIT:-900}
  local deadline=$((SECONDS + limit))
  # Called as `run_dag ... || true`, errexit is off here: a failed trigger must return itself,
  # or the loop below waits the whole limit for a run that does not exist.
  airflow_cli dags trigger "$dag" --run-id "$run" --conf "$conf" >/dev/null || {
    echo "could not trigger $dag run $run" >&2
    return 1
  }
  while :; do
    state=$(dag_run_state "$dag" "$run") || state=unknown
    case $state in
      success) return 0 ;;
      failed)
        echo "$dag run $run failed" >&2
        return 1
        ;;
    esac
    if ((SECONDS >= deadline)); then
      echo "$dag run $run still $state after $limit s (a paused DAG keeps runs queued)" >&2
      return 1
    fi
    sleep 10
  done
}

# airflow_api_get <path>: GET <path> under /api/v2 of the api-server. No login: /auth/token hands
# out a token.
airflow_api_get() {
  local api="http://${BIND_IP:-127.0.0.1}:8090" token
  token=$(curl -sf "$api/auth/token" | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])') || return 1
  curl -sf -H "Authorization: Bearer $token" -H 'Accept: application/json' "$api/api/v2/$1"
}

# task_log <dag_id> <run_id> <task_id> [try]: the task's log lines through the REST API of the
# api-server, as the UI shows them.
task_log() {
  airflow_api_get "dags/$1/dagRuns/$2/taskInstances/$3/logs/${4:-1}" | python3 -c '
import json, sys
for entry in json.load(sys.stdin).get("content") or []:
    print(entry.get("event", "") if isinstance(entry, dict) else entry)'
}

# alert_firing <name> <seconds>: poll Prometheus every 5 s until the alert is firing, print
# `alert <name> firing after <n> s`, 1 on a timeout. A pending alert does not count.
alert_firing() {
  local name=$1 limit=$2 started=$SECONDS
  while :; do
    if curl -sf 127.0.0.1:9090/api/v1/alerts | python3 -c '
import json, sys
alerts = json.load(sys.stdin)["data"]["alerts"]
sys.exit(not any(a["labels"]["alertname"] == sys.argv[1] and a["state"] == "firing" for a in alerts))' "$name"; then
      echo "alert $name firing after $((SECONDS - started)) s"
      return 0
    fi
    if ((SECONDS - started >= limit)); then
      echo "alert $name not firing after $limit s" >&2
      return 1
    fi
    sleep 5
  done
}

# alerts_in_window <seconds>: every alert that was firing in the last <seconds>, one per line, as
# name and series labels. Prints `none` for a quiet window.
alerts_in_window() {
  curl -sf 127.0.0.1:9090/api/v1/query --data-urlencode "query=max_over_time(ALERTS{alertstate=\"firing\"}[${1}s])" |
    python3 -c '
import json, sys
rows = json.load(sys.stdin)["data"]["result"]
for r in sorted(rows, key=lambda r: r["metric"]["alertname"]):
    labels = {k: v for k, v in r["metric"].items() if k not in ("__name__", "alertname", "alertstate", "severity")}
    print(r["metric"]["alertname"], labels or "")
if not rows:
    print("none")'
}

# alert_quiet <name>: the alert is neither firing nor pending, so a later `alert_firing` proves
# this scenario and not a leftover of the last one.
alert_quiet() {
  curl -sf 127.0.0.1:9090/api/v1/alerts | python3 -c '
import json, sys
alerts = json.load(sys.stdin)["data"]["alerts"]
sys.exit(any(a["labels"]["alertname"] == sys.argv[1] for a in alerts))' "$1"
}

# slot_retained_bytes: WAL the slot of the connector holds back, as the alert reads it.
slot_retained_bytes() {
  psql_value "select pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint
              from pg_replication_slots where slot_name = 'shop_slot'"
}

# require_cdc <from ms> <to ms> <what>: exit 1 unless bronze holds a change Postgres committed in
# [from, to). Without one a scenario converges by itself and proves nothing. source_ts_ms is the
# commit time: kafka_ts is when Connect produced the record, later for a resend or after an outage.
# It polls for CDC_WAIT seconds (default 60, 0 for one look): a backlog takes a moment to reach
# bronze once Connect is back.
require_cdc() {
  local n deadline=$((SECONDS + ${CDC_WAIT:-60}))
  while :; do
    n=$(trino_value "select count(*) from bronze.cdc_events
                     where op in ('c', 'u', 'd') and source_ts_ms >= $1 and source_ts_ms < $2") ||
      fail "could not count the CDC events committed $3"
    if [[ $n =~ ^[0-9]+$ ]] && [ "$n" -gt 0 ]; then break; fi
    if ((SECONDS >= deadline)); then break; fi
    sleep 3
  done
  echo "CDC events committed $3: $n"
  if ! [[ $n =~ ^[0-9]+$ ]] || ! [ "$n" -gt 0 ]; then
    echo "inconclusive: no CDC event committed $3 (schedule drained?); run again" >&2
    exit 1
  fi
}

# require_merged_keys_changed <utc 'YYYY-MM-DD HH:MM:SS'>: exit 1 unless both an update and a
# delete were ingested since that time for keys bronze held before it. With a merge of everything
# older done by then, such events can only go through `when matched` of the silver MERGE.
require_merged_keys_changed() {
  local counts updates="" deletes="" missing=""
  counts=$(trino_value "
    select count_if(e.op = 'u'), count_if(e.op = 'd') from bronze.cdc_events e
    where e.op in ('u', 'd') and e.ingest_ts >= timestamp '$1 UTC'
      and exists (select 1 from bronze.cdc_events p
                  where p.source_table = e.source_table and p.key = e.key
                    and p.ingest_ts < timestamp '$1 UTC')") ||
    fail "could not count the changes of keys silver had merged"
  read -r updates deletes <<<"$counts"
  echo "changes since $1 UTC of keys silver had merged: ${updates:-?} updates," \
    "${deletes:-?} deletes"
  [[ $updates =~ ^[0-9]+$ ]] && [ "$updates" -gt 0 ] || missing="no update"
  [[ $deletes =~ ^[0-9]+$ ]] && [ "$deletes" -gt 0 ] ||
    missing="${missing:+$missing and }no delete"
  if [ -n "$missing" ]; then
    echo "inconclusive: $missing of a key silver had merged since $1 UTC" >&2
    exit 1
  fi
}
