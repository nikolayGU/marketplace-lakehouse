# Risks and limits

Chapter 11 of arc42: the production gap, what is not proven yet and the limits of a learning project. Audience: interviewers and platform engineers.

This page shows the limits as they are. Nothing here is softened: if a claim is not proven, it says so.

## Production gap

The project runs one instance of every service on one laptop. The eight dimensions where production differs are: high availability, scale, security, data governance, environments and deploy, observability and on-call, backup and disaster recovery, and cost. For each one the table in [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap) names what the project has, what is missing, the laptop stand-in and what production uses. The table stays there, it is not copied here.

What is deliberately absent, and why: [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent).

## Not proven yet

Label: **Not proven** for every item. The source is the list in [evidence](../../../docs/evidence.md#not-proven-yet):

- Live loss of the silver checkpoint. A unit test covers it ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)); a live run was not done because it would rewrite the rows that have no LSN ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- A 24 hour unattended run: not run, cancelled on 2026-11-04.
- A live schema change in the source: not done ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)); Spark unit tests cover it ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).
- `iceberg_orphans` on its weekly schedule: paused because `remove_orphan_files` deletes files and the lake has no regular backup ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance), [ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy)).
- `rewrite-position-deletes` on `silver.orders`: failed on 2026-10-23 and did not run live since ([OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet)).
- Chaos scenario 10, partial processing under Trino memory pressure: not done, optional ([evidence, Status](../../../docs/evidence.md#status)).
- Scenario 8 live against the alert `CdcStalledSourceWrites` (it is shorter than the alert window) and `SparkRestartLoop` as a live firing: not shown ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- The offline start of Grafana with a new `grafana` volume: not proven ([evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)).
- Trino authentication: not done. The user name is only a label ([OPERATIONS, Access control](../../../OPERATIONS.md#access-control)).

Every item of the evidence list is named above. Two more lists exist: [OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet) and the "Not proven live" paragraph of [OPERATIONS, Backup](../../../OPERATIONS.md#backup) (MinIO or Lakekeeper down while a job writes, a full disk, a restore from the copy).

## Recovery objectives are not defined

No RPO or RTO is defined. There is no regular backup, and no restore from a backup has been drilled. The restore procedure for a local lab is a rebuild (`make nuke && make bootstrap`), and what a rebuild loses includes the replay position, the Airflow history, unprovisioned Grafana state and any CDC still in Kafka (24 h retention). The state-by-state table is [OPERATIONS, Backup](../../../OPERATIONS.md#backup); the README lists the same gap as "Restore from a backup: not done" ([README, Limits and security](../../../README.md#limits-and-security)).

## Design limits that can produce a wrong or stale value

- **Ordering by LSN** is sound only with one writer per key. The source here has one, the replayer. With concurrent writers a re-insert could keep a deleted row deleted; the commit position that fixes it is already stored in bronze but silver does not use it ([ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table), [ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)).
- **Kafka retention** is 24 h or 2 GiB per partition with one broker and no failover. A consumer down longer needs an incremental snapshot, which restores keys silver does not hold; keys silver already holds with a streamed LSN stay stale until their next change ([ADR-003](../../../DECISIONS.md#adr-003-kafka-kraft-one-broker), [ADR-019](../../../DECISIONS.md#adr-019-incremental-snapshots-through-a-signal-table)).
- **Bronze snapshots are never expired**, because the silver read cannot survive the expiry of its first snapshot, and every run walks all retained snapshots, so run time has to be watched ([ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)).
- **Gold** can show a date missing for a moment between the two commits of `delete+insert`, and a soft-deleted order or a seller moved to another state leaves its old dates stale until `--full-refresh` ([ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)).
- **Silver latency** is minutes by design, not seconds. Label: **Implemented**, a 5 minute schedule in [`airflow/dags/silver_upsert.py`](../../../airflow/dags/silver_upsert.py) ([ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)).

## Security limits

A local lab, not a hardened system: loopback ports, no login on most services, shared accounts, root in two containers, a Docker socket mounted in two services, and images not scanned for CVEs. The list is [README, Security model](../../../README.md#security-model) and the decision is [ADR-029](../../../DECISIONS.md#adr-029-local-security-model). There is no threat model; ADR-029 states what the local model accepts.

## Sources

- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [README, Limits and security](../../../README.md#limits-and-security)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [evidence, Status](../../../docs/evidence.md#status)
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup)
- [DECISIONS, ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
- [DECISIONS, ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
- [OPERATIONS, Not proven yet](../../../OPERATIONS.md#not-proven-yet)
