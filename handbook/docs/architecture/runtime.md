# Runtime

Chapter 6 of arc42: how a single change travels from PostgreSQL to silver in time, how `silver_upsert` and `dbt_build` run, and what happens on failure. Audience: data engineers.

## CDC sequence (D10)

[![D10, one order change from Postgres to silver](../diagrams/d10-cdc-sequence/sketch.svg)](../diagrams/d10-cdc-sequence/sketch.svg)

[Facts behind the diagram](../diagrams/d10-cdc-sequence/facts.md).

How to read D10: the notes on the diagram mark where a repeat of an event arises and where it is absorbed. A repeat is allowed in bronze and is absorbed in silver by the key and the LSN guard. The facts behind each element of the diagram are in its `facts.md` in the diagrams folder. The step list of the same path is [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), items 1 to 4.

## A silver run in time

Three things decide what a `silver_upsert` run does, and none of them is visible in the sequence diagram:

- **A gate before the job.** The first task of the DAG asks Trino for the latest bronze snapshot and skips the run when there is no new one, so no Spark JVM starts for nothing. The Spark job itself reads everything bronze has committed since its own checkpoint; the gate only decides whether to start it ([interview notes, question 28](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state), [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).
- **One writer at a time.** The DAG allows one active run, and the merge container has a fixed name, so a second merge fails at once while the first exists. Pools serialise silver and gold writers. Label: **Implemented** (`airflow/dags/silver_upsert.py`, fixed container name and `max_active_runs`), and `make dags-check` in CI checks the fixed name ([OPERATIONS, CI](../../../OPERATIONS.md#ci)); a second merge failing was not shown live ([interview notes, question 28](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state), [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator)).
- **A merge is repeatable.** A crash in the middle replays the unfinished batch, and the replay changes nothing that the first attempt already merged ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). Label: **Verified**, by `tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing` ([ADR-021, Consequences](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)). Changes of one key are ordered by LSN, which is sound with a single writer; the commit position that would hold with several writers is already stored in bronze ([ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)).

## From silver to gold

[![D11, a silver_upsert run and the dbt_build run it starts through the Asset](../diagrams/d11-silver-dbt-run/enterprise.svg)](../diagrams/d11-silver-dbt-run/enterprise.svg)

[Facts behind the diagram](../diagrams/d11-silver-dbt-run/facts.md).

D11 is an activity diagram of one `silver_upsert` run and the `dbt_build` run that its Asset event starts, with the branches: no new snapshot, a failed merge, a paused `dbt_build`, failed tests. The retry is shown in the header of the DAG, not as a loop; a manual `dbt_build` run with variables is not drawn; its timeouts are configured limits, not measured durations (see [Gaps in the D11 facts](../diagrams/d11-silver-dbt-run/facts.md#gaps)).

A successful merge publishes the Asset `lake.silver`, which triggers `dbt_build`. dbt builds the models and runs its tests in the same run ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 6; [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)). Label: **Implemented** (`airflow/dags/dbt_build.py:15`); the chain is shown by dated manual runs, not by CI ([evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)), live runs from 2026-10-29 ([evidence, Status](../../../docs/evidence.md#status)).

One behaviour is easy to miss. A paused `dbt_build` misses the Asset event of a merge and does not catch up when it is unpaused, so gold stays behind silver until the DAG is triggered by hand; the reason and the detection are in [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 6. The alert `GoldStaleAtRest` is **Verified** by promtool only, it has not been shown firing live ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)).

Delay from a write in Postgres to a row in gold, end to end: **Not proven**, it is listed as not measured in [evidence, Performance](../../../docs/evidence.md#performance-on-the-laptop). Durations of the two batch steps are **Measured**, 2026-11-21, in the same section.

## Failure and recovery

[![D14, four failure scenarios and how each is recovered](../diagrams/d14-failures/enterprise.svg)](../diagrams/d14-failures/enterprise.svg)

[Facts behind the diagram](../diagrams/d14-failures/facts.md).

D14 draws four of the eleven written scenarios, one column each, from symptom to measured result: [1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch), [6](../../../docs/failure-scenarios.md#6-connector-stopped-for-30-minutes-wal-growth), [7](../../../docs/failure-scenarios.md#7-corrupted-event-in-topic) and [10b](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables). The diagram uses the same numbers. Times on it come from single live runs, not averages, and scenario 7 has no alert and no runbook.

Ten chaos scripts cover the eleven written scenarios (2a and 2b are one script, `connect-restart.sh` with `MODE=restart` or `kill`; scenario 10, Trino memory pressure, has no script). Each script breaks one thing and ends in a check of its own invariant. The table of dates and measured results is [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios) and the write-ups are in [failure scenarios](../../../docs/failure-scenarios.md). Two paths show the shape of recovery:

- **Spark bronze killed mid-batch.** Spark replays the batch from the checkpoint; no duplicate and no missing offset. Label: **Measured**, 2026-10-07, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 1 write-up](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch). The skip of an already committed epoch is **Verified** by a unit test (`tests/unit/test_iceberg_sink.py`), not by a live run ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).
- **Silver merge killed between two tables.** Silver is partly merged right after the kill and level again after the Airflow retry. Label: **Measured**, 2026-11-06, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 10b write-up](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables).

Late events: an old change re-sent after a newer one does not overwrite it, because the guard drops it. Label: **Measured**, 2026-10-07, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [scenario 4 write-up](../../../docs/failure-scenarios.md#4-late-events).

What was not run live (scenario 10, loss of the silver checkpoint, a 24 hour unattended run) is in [Risks and limits](risks.md).

## Sources

- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)
- [DECISIONS, ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
- [DECISIONS, ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)
- [failure scenarios](../../../docs/failure-scenarios.md)
- [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)
- [evidence, Performance on the laptop](../../../docs/evidence.md#performance-on-the-laptop)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS, ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator)
- [DECISIONS, ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)
