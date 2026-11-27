# Facts behind the Failure and recovery diagram (d14)

Scope: four of the written failure scenarios, one column each, read top to bottom: symptom, alert and
runbook, diagnosis, action, verification command, measured result, and a separate box for the step
that is a manual decision. Title, purpose and level are written on the diagram. Paths are relative to
the repository root. The diagram has 28 scenario nodes (7 per scenario), 4 scenario groups and a legend
of 7 swatches and 1 arrow row. Dates are only here: the `.d2` files carry none. `docs/failure-scenarios.md`
is abbreviated `FS`, `docs/evidence.md` `EV`, `observability/prometheus/alerts.yml` `AL`.

## Scenario 1: Spark bronze killed mid-batch (measured 2026-10-07, `EV:160`)

| Node text | file:line | Quote |
|---|---|---|
| Symptom: spark-bronze exited after docker kill; the :4041 scrape fails (up = 0) | `FS:45-48` | "the container exits and stays down"; "the scrape fails (`up` = 0)" |
| Alert: SparkNoBatch5m (cause gone, for 5m); runbook spark-stalled.md | `AL:61-69`, `FS:50-52` | `absent(spark_streaming_last_batch_timestamp{...})`, `for: 5m`, `cause: gone`, `runbook_url: docs/runbooks/spark-stalled.md` |
| Diagnose: docker inspect State and RestartCount; make logs S=spark-bronze | `docs/runbooks/spark-stalled.md:12`, `:17` | "`docker inspect -f '{{.State.Status}} {{.RestartCount}}' lakehouse-spark-bronze-1`"; "Read `make logs S=spark-bronze`" |
| Action: docker start lakehouse-spark-bronze-1; Spark replays batch N from the checkpoint (log: Resuming at batch N) | `spark-stalled.md:12-14`, `:24-26`; `FS:56-57` | "`docker start lakehouse-spark-bronze-1`"; "The checkpoint replays the unfinished batch"; "Resuming at batch N" |
| Verify: bronze_offsets_report: no duplicate, no missing offset per partition | `spark-stalled.md:26-28`, `scripts/chaos/lib.sh:226` | "Verify ... `bronze_offsets_report`: no duplicates and no holes in any partition" |
| Measured: replayed batch committed 28 s after the kill; 0 duplicate or missing offsets, 21 partitions | `EV:160`, `FS:56-59`, `FS:68-69` | "replayed batch 80 committed at 18:10:12, 28 s after the kill"; "no duplicate or missing offset in any of the 21 topic partitions" |
| Manual decision, not automated: OffsetOutOfRange or data loss in the log: do not delete the checkpoint, see runbook | `spark-stalled.md:18-21` | "Do not delete the checkpoint ... the decision to skip the lost offsets is the owner's" |

## Scenario 6: Connector stopped, WAL grows (measured 2026-10-23 and 2026-10-29, `EV:166`)

| Node text | file:line | Quote |
|---|---|---|
| Symptom: connector stopped, slot inactive; retained WAL grows, bronze stops growing | `FS:322-326`, `connector-failed.md:3-5` | "turned the slot inactive 4 s later"; "bronze stops growing while the replayer writes" |
| Alerts: ConnectorNotRunning (1m), SlotWalRetainedHigh (5m), CdcStalledSourceWrites (about 20 min); runbooks connector-failed.md, slot-wal-growth.md | `AL:10-17`, `AL:21-31`, `AL:139-147`; `FS:327-330` | `for: 1m`; `for: 5m`; `min_over_time(lakehouse_dq_cdc_stalled[20m]) == 1`; "raises `CdcStalledSourceWrites` after about 20 minutes" |
| Diagnose: make connector-status; make status; slot state in make psql (pg_replication_slots) | `connector-failed.md:33-34`, `slot-wal-growth.md:17`, `:22-23` | "`make status` (Kafka healthy?), `make connector-status`, `make logs S=kafka-connect`"; "`select slot_name, active, ... from pg_replication_slots`" |
| Action: curl -X PUT .../shop-connector/resume (a stopped connector stays STOPPED) | `slot-wal-growth.md:17-19`, `FS:339-342` | "A connector stopped by hand (`PUT .../stop`) keeps that state across Connect restarts: `curl -X PUT http://127.0.0.1:8083/connectors/shop-connector/resume`" |
| Verify: bronze_offsets_ok and reconcile, 7 of 7 tables | `FS:343-344`, `FS:331-334`, `scripts/chaos/lib.sh:234`, `:264` | "checked by `bronze_offsets_ok` and `reconcile`"; "silver matching Postgres (rows, keys, sums) in all 7 tables" |
| Measured: ConnectorNotRunning 95 s, SlotWalRetainedHigh 326 s after the stop; after the 30 min hold reconcile 7 of 7 | `FS:327-328`, `FS:331-334`, `EV:166` | "`ConnectorNotRunning` 95 s after the stop ... `SlotWalRetainedHigh` 326 s after it" (2026-10-23); full 1800 s hold, `reconcile` 7 of 7 (2026-10-29) |
| Manual decision, not automated: never drop the slot or connect-offsets; skipping a record: see runbooks | `connector-failed.md:15-18`, `:28-29`; `slot-wal-growth.md:31-33` | "Ask the owner: the way out ... changes the connector or loses data"; "Never drop the replication slot or the `connect-offsets` topic"; "that is a decision for the owner" |

## Scenario 7: Corrupted event in the topic (measured 2026-10-23, `EV:167`)

| Node text | file:line | Quote |
|---|---|---|
| Symptom: a record that is not a Debezium envelope reaches oltp.shop.orders; bronze keeps raw text (op null) | `FS:366-368` | "one record that is not a Debezium envelope ... is produced into `oltp.shop.orders`. Bronze keeps it as raw text (`raw` set, `op` null)" |
| Detection: no alert, not exported to Prometheus; dq_checks log line dq quarantined_last_hour; Runbook: none | `FS:371-375`; `ls docs/runbooks` has no quarantine runbook | "`dq quarantined_last_hour=<n>`, task `report`. It is deliberately not exported to Prometheus and has no alert" |
| Diagnose: select reason, count(*) from silver.quarantine group by 1 | `FS:374-375` | "`select reason, count(*) from silver.quarantine group by 1`" |
| Action (automatic): next silver_upsert run routes it to silver.quarantine, merges the rest | `FS:368-370` | "The next `silver_upsert` run routes it to `silver.quarantine` ... and carries on with the rest of the batch" |
| Verify: one quarantine row after the first merge, still one after the second | `FS:380-381` | "one quarantine row for its marker after the first merge and still one after the second" |
| Measured: one quarantine row, rest of the batch merged | `EV:167` | "one `silver.quarantine` row after the first merge, still one after the second; the rest of the batch merged" |
| Manual decision, not automated: a human reads the payload and decides; nothing to recover | `FS:377` | "nothing to recover; a human reads the payload and decides" |

## Scenario 10b: Silver merge killed between tables (measured 2026-11-06, `EV:170`)

| Node text | file:line | Quote |
|---|---|---|
| Symptom: merge container killed after the first of 4 tables; task fails (StatusCode 137); 3 tables differ from Postgres | `FS:455-460`, `FS:466-468` | "killed `lakehouse-silver-merge` ... right after the first of the 4 tables with events"; "`StatusCode` 137"; "3 tables differed from Postgres" |
| Alert: AirflowDagFailed does not fire when the retry succeeds; the retry shows as try_number 2; runbook airflow-dag-failed.md | `FS:460-465`, `AL:198-208`, `docs/runbooks/airflow-dag-failed.md:5-6`, `:28-29` | "`AirflowDagFailed` did not fire, because the run ended `success`"; "A run that ends `success` after a task retry never fires it" |
| Diagnose: merge task log in Airflow; docker ps -a, filter name lakehouse-silver-merge | `airflow-dag-failed.md:22-25` | "the `merge` task log has the Spark error"; "`docker ps -a --filter 'name=^/lakehouse-silver-merge$' --format '{{.Status}}'`" |
| Action (automatic): Airflow retry (1 retry, 1 min delay) runs the merge again; MERGE is keyed by primary key | `airflow/dags/silver_upsert.py:36-37`, `FS:469-473` | `"retries": 1`, `"retry_delay": timedelta(minutes=1)`; "the MERGE is keyed by primary key" |
| Verify: reconcile 7 of 7; make verify-fast ends with verify ok | `FS:474-478`, `FS:482`, `Makefile:65-66` | "`reconcile` is 7 of 7"; "`make verify-fast` at 12:13 UTC: `verify ok`, 7 of 7" |
| Measured: silver level with Postgres about 86 s after the kill, of which 1 min is the retry delay | `FS:469-470`, `EV:170` | "about 86 s, of which one minute is the retry delay" |
| Manual decision, not automated: leftover Exited container: docker rm needs owner approval, see runbook | `airflow-dag-failed.md:25-27` | "`Exited` is a leftover, and `docker rm` is for the owner to approve" |

## Group labels and legend

| Text | Source |
|---|---|
| Group names | scenario headings `FS:31`, `FS:312`, `FS:360`, `FS:446` (shortened); the diagram uses the numbers of `FS`: 1, 6, 7, 10b |
| Legend: Symptom, Alert and runbook, Diagnose, Action, Manual decision (not automated), Verify command, Measured result, Next step | colour classes of this diagram; no fact |

## Gaps

- Only four of the eleven written scenarios are drawn (1, 6, 7, 10b). Scenarios 2a, 2b, 3, 4, 5, 8 and 9 are not on this diagram.
- The scenario 6 measured box combines two runs: 95 s and 326 s are from 2026-10-23, the full 1800 s hold and `reconcile` 7 of 7 from 2026-10-29 (`EV:166`).
- Scenario 10b: `ContainerRestarting` no longer fires for the merge (`FS:462-463`), so the box names only `AirflowDagFailed` and the retry counter.
- Scenario 7 has no alert and no runbook; the box says so. `docs/runbooks/dq-checks.md:120-121` only mentions the quarantine as a place to read.
- The Spark action box merges the manual `docker start` with the automatic batch replay; `FS:56` calls the recovery "automatic after the container starts".
- The manual decision box has no arrow: it is a branch of the Action step, placed last in each column to keep the flow arrows straight.
- Times are from single live runs, not averages.

## Render

`handbook/build.sh` draws `enterprise.svg` from `enterprise.d2` (d2 v0.9.0,
`handbook/tools/versions.txt`) and a dark PNG from `dark.d2` into `handbook/.cache/media`; no `dark.svg`.
The same command by hand, from this folder: `d2 enterprise.d2 enterprise.svg`.
