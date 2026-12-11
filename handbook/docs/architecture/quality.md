# Quality

Chapter 10 of arc42: how correctness is checked (verify, reconcile, dbt tests, dq_checks) and which indicators are watched. Audience: engineers and on-call staff.

## Layers of checks

Each check catches a different kind of fault. What each one covers is summarised in [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci); here is why there are several.

| Check | Catches | Runs |
|---|---|---|
| Contracts and quarantine | events that cannot be typed | inside every silver merge ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)) |
| `make verify` and `make verify-fast` | an offset taken twice, or a gap between the first and the last offset bronze took per partition; silver differing from Postgres | on demand, ends with `verify ok` ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci), output in [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) |
| `reconcile` | loss and drift that no single layer sees: row count, set of primary keys, decimal sums and a fingerprint of every column, 7 tables | part of verify and of some chaos scripts; every script ends in a check of its own invariant, seven also check bronze offsets or reconcile ([README, What is proven](../../../README.md#what-is-proven), [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) |
| dbt tests | broken keys, relationships, ranges and soft-delete rules in the marts | with every gold build ([dbt/README.md](../../../dbt/README.md)) |
| `dq_checks` | a duplicate key in silver, silver differing from Postgres at rest, fingerprints source to silver and silver to gold | every 15 minutes; says `in flight` instead of a false failure while CDC stands ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)) |
| `make check` and CI | code, lint, unit tests, Spark tests, alert rules | six CI jobs ([OPERATIONS, CI](../../../OPERATIONS.md#ci)) |

A count alone is not enough: a lost row can be offset by a row that should have been deleted, so `reconcile` compares keys, sums and values as well ([interview notes, Data quality](../../../docs/interview-notes.md#data-quality)).

State of each check:

- `reconcile`: **Measured**, 2026-10-29 for rows, keys and sums and 2026-10-30 for the values of every column ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)).
- `dbt build`: **Measured**, 2026-11-20 ([evidence, Status](../../../docs/evidence.md#status)).
- `dq_checks`: **Measured**, 2026-10-29 16:45, every `reconcile_*_differing` at 0 ([evidence, First live run](../../../docs/evidence.md#first-live-run-2026-10-29)). Saying `in flight` instead of a false red while CDC stands is **Measured**, 2026-10-29, scenario 6 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)).
- CI proves lint, unit tests, Spark tests and `dbt parse`. It does not prove gold, the Asset chain, `dq_checks` or the dashboards: the clean-clone smoke stops at silver, and those parts are proven by the dated manual runs in [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke). Label: **Verified** for the CI parts; the manual runs are **Measured**, from 2026-10-29.

## Indicators

What is watched in operation is the list of SLIs in [OPERATIONS, SLIs and thresholds](../../../OPERATIONS.md#slis-and-thresholds): freshness of bronze, silver and gold, CDC state and replication slot. They are targets for a laptop, not SLOs with an error budget; the page says so itself and this handbook keeps that wording. No SLO, no error budget and no alert delivery exist ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)).

The alert rules are tested by promtool, and some of them were shown firing live with the time to fire. Label: **Verified** by promtool (`make alerts-test`, 2026-11-06), **Measured** for the live firings, 2026-10-23 and 2026-10-29 ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)). The remaining rules were not shown firing live.

Numbers of the batch steps and the volumes of the tables are in [evidence, Performance on the laptop](../../../docs/evidence.md#performance-on-the-laptop), **Measured** on 2026-11-21. The end-to-end delay from a write in Postgres to gold is **Not proven**: it was not measured.

## Data path with quality gates (D18)

The diagram is drawn at its natural size so the text stays readable, and it scrolls in both directions inside the frame below; the frame opens at the start of the path, in the middle of the top edge. [Open full size](../diagrams/d18-quality-flow/enterprise.svg).

<div class="diagram-scroll" style="overflow:auto; max-height:85vh"><object data="../diagrams/d18-quality-flow/enterprise.svg" type="image/svg+xml" style="width:2607px; height:5926px; max-width:none"><img src="../diagrams/d18-quality-flow/enterprise.svg" alt="D18, data path with quality gates"></object></div>

D18 shows the data path from PostgreSQL to Superset and Grafana with six checks and six of the 13 alerts, each on the step it belongs to. It is a selection: not every step has a check, and not every failure raises an alert (the quarantine does not). Click a check or an alert to open its page, or a logo to open the project site.

[Facts behind the diagram](../diagrams/d18-quality-flow/facts.md).

Apache Kafka, Spark, Airflow, Superset and Iceberg are trademarks of the Apache Software Foundation, and Prometheus is a trademark of The Linux Foundation. The logos identify the tools and imply no endorsement; see [logo licences](../diagrams/_icons/LICENSES.md).

## Sources

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, SLIs and thresholds](../../../OPERATIONS.md#slis-and-thresholds)
- [evidence](../../../docs/evidence.md)
- [evidence, Alerts and time to fire](../../../docs/evidence.md#alerts-and-time-to-fire)
- [OPERATIONS, CI](../../../OPERATIONS.md#ci)
- [dbt/README.md](../../../dbt/README.md)
- [interview notes, Data quality](../../../docs/interview-notes.md#data-quality)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [README, What is proven](../../../README.md#what-is-proven)
