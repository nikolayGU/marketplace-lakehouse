# Operations

Entry page for operations: the working document is `OPERATIONS.md`, the step-by-step actions are in the runbooks. This page only links: it has no text of its own beyond the lists. Audience: platform engineers and on-call staff.

- [On-call: an alert fires](on-call.md): the 13 alerts with severity and first step, logs, reloading data, actions that need approval
- [OPERATIONS](../../../OPERATIONS.md): profiles, ports, daily commands, jobs, observability, maintenance, backup
- [Alerts](../reference/alerts.md): generated from the Prometheus rules, 16 rules and 13 names, each with a link to its runbook; alerts are not delivered, read them in the Prometheus UI (ADR-023)
- [Failure scenarios](../../../docs/failure-scenarios.md): eleven written scenarios, covered by ten chaos scripts, and their checks
- [Failure and recovery (D14)](../architecture/runtime.md#failure-and-recovery): the diagram of 4 of the 11 scenarios (1, 6, 7, 10b)
- [Evidence](../../../docs/evidence.md): measurements and status
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup): no regular backup, what a rebuild loses, where the `.env` copy is kept

## Runbooks

- [airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md)
- [connector-failed](../../../docs/runbooks/connector-failed.md)
- [containers](../../../docs/runbooks/containers.md)
- [disk-full](../../../docs/runbooks/disk-full.md)
- [dq-checks](../../../docs/runbooks/dq-checks.md)
- [freshness](../../../docs/runbooks/freshness.md)
- [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md)
- [spark-stalled](../../../docs/runbooks/spark-stalled.md)

## Sources

- [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)
- [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks)
