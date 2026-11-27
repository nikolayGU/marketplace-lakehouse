# Runtime

Chapter 6 of arc42: how a single change travels from PostgreSQL to silver in time, how `silver_upsert` and `dbt_build` run, and what happens on failure. Audience: data engineers.

## CDC sequence (D10)

![D10, one order change from Postgres to silver](../diagrams/d10-cdc-sequence/sketch.svg)

The activity view of `silver_upsert` and `dbt_build` (D11) and the failure flowcharts (D14) are planned.

## Sources

- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)
- [DECISIONS, ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
- [DECISIONS, ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)
- [failure scenarios](../../../docs/failure-scenarios.md)

Content: planned.
