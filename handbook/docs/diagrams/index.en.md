# Diagram catalog { #diagram-catalog }

All diagrams of the handbook: what each one shows, for whom, in which notation, and where the source lives. One diagram answers one question at one level of detail. Reader: any role looking for a picture.

The source link leads to the `facts.md` of the diagram: nodes, labels, and sources. Generation: `./build.sh` (in `handbook/`) draws the SVG from `enterprise.d2` and the dark PNG from `dark.d2` into `.cache/media`; BPMN (D12) is drawn in the browser.

Statuses: `готова` (ready: final folder with the source and the SVG; D13 has no SVG: Mermaid in the page text and `facts.md`), `планируется` (planned: not drawn yet). Priority P1 matters for the first version, P2 is the second wave, P3 is optional.

| ID | Title | Notation | Audience | Source | Status |
|---|---|---|---|---|---|
| D01 | [System Context: people, Olist replay, platform, BI](d01-context/enterprise.svg) | C4 L1 | everyone, business analyst | [`d01-context/`](d01-context/facts.md) | ready |
| D02 | [Container view of the whole platform](d02-containers/enterprise.svg) | C4 L2 | data engineer, platform | [`d02-containers/`](d02-containers/facts.md) | ready |
| D03 | [Component: streaming bronze and silver_upsert](d03-components/enterprise.svg) | C4 L3 | data engineer | [`d03-components/`](d03-components/facts.md) | ready |
| D04 | [Deployment: profiles, memory limits, ports](d04-deployment/enterprise.svg) | deployment | platform | [`d04-deployment/`](d04-deployment/facts.md) | ready |
| D05 | [Data flow by layer](d05-data-flow/enterprise.svg) | data flow | analyst, data engineer | [`d05-data-flow/`](d05-data-flow/facts.md) | ready |
| D06 | [Column lineage of GMV](d06-lineage-gmv/enterprise.svg) | lineage | analyst, data engineer | [`d06-lineage-gmv/`](d06-lineage-gmv/facts.md) | ready |
| D07 | [Lineage of the purchase date and on-time rate](d07-lineage-date/enterprise.svg) | lineage | analyst | [`d07-lineage-date/`](d07-lineage-date/facts.md) | ready |
| D08 | [ERD silver](d08-erd-silver/enterprise.svg) | ERD | analyst, data engineer | [`d08-erd-silver/`](d08-erd-silver/facts.md) | ready |
| D09 | [ERD gold: dimensions, facts, marts](d09-erd-gold/enterprise.svg) | ERD | analyst | [`d09-erd-gold/`](d09-erd-gold/facts.md) | ready |
| D10 | [One order change from Postgres to silver](d10-cdc-sequence/sketch.svg) | UML sequence | data engineer, student | [`d10-cdc-sequence/`](d10-cdc-sequence/facts.md) | ready |
| D11 | [A silver_upsert and dbt_build run through an Asset](d11-silver-dbt-run/enterprise.svg) | UML activity | data engineer, platform | [`d11-silver-dbt-run/`](d11-silver-dbt-run/facts.md) | ready |
| D12 | [Marketplace order process](d12-order-process/order-process.svg) ([BPMN](d12-order-process/order-process.bpmn)) | BPMN 2.0 | business and systems analyst | [`d12-order-process/`](d12-order-process/facts.md) | ready |
| D13 | Order states (Mermaid in the page text) | state (Mermaid) | analyst | [`d13-order-states/`](d13-order-states/facts.md) | ready |
| D14 | [Failures and recovery, 4 scenarios](d14-failures/enterprise.svg) | flowchart | platform, data engineer | [`d14-failures/`](d14-failures/facts.md) | ready |
| D15 | Observability: metrics, alerts, dashboards, runbook | data flow | platform | `d15-*/` | planned, P3 |
| D16 | Access boundary: `lake_ro`, ports on 127.0.0.1 | context | platform | `d16-*/` | planned, P3 |
| D17 | Animated event path for a post | D2 boards, MP4 | channel reader | from D10 | planned, P3 |
| D18 | [Data path with quality checks](d18-quality-flow/enterprise.svg) | flowchart | platform, data engineer, recruiter | [`d18-quality-flow/`](d18-quality-flow/facts.md) | ready |
| D19 | [Anatomy of a CDC event: from a WAL record to a Kafka record](d19-cdc-event/enterprise.svg) | data flow | student, data engineer | [`d19-cdc-event/`](d19-cdc-event/facts.md) | ready |
| D20 | [Topic, partitions, and offset versus Spark checkpoint: who remembers what](d20-offsets-checkpoint/enterprise.svg) | data flow | student, data engineer | [`d20-offsets-checkpoint/`](d20-offsets-checkpoint/facts.md) | ready |
| D21 | [An Iceberg table from the inside: catalog, metadata, snapshots, manifests, files in MinIO](d21-iceberg-table/enterprise.svg) | structure | student, data engineer | [`d21-iceberg-table/`](d21-iceberg-table/facts.md) | ready |
| D22 | [Platform overview: the data path and the reconciliation in one picture](d22-overview/enterprise.svg) | data flow | everyone, first look | [`d22-overview/`](d22-overview/facts.md) | ready |


## Where the diagrams are used { #where-the-diagrams-are-used }

- [Architecture in 5 minutes](../start/architecture-in-5-minutes.md): D22, D01, D02
- [Home](../index.md): D22
- [Context and scope](../architecture/context.md): D01, D12, D13
- [Building blocks](../architecture/building-blocks.md): D02, D03
- [Runtime](../architecture/runtime.md): D10, D11, D14
- [Quality](../architecture/quality.md): D18
- [ERD](../data/erd.md): D08, D09
- [Lineage](../data/lineage.md): D05, D06, D07
- [Deployment](../architecture/deployment.md): D04
- [Business metrics](../data/metrics.md): link to D13
- [Operations](../operations/index.md): link to D14 in [Runtime](../architecture/runtime.md#failure-and-recovery)
- [Lesson 3, CDC](../learn/03-cdc.md): D19, D10
- [Lesson 4, Kafka](../learn/04-kafka.md) and [lesson 5, Spark and bronze](../learn/05-spark-bronze.md): D20
- [Lesson 6, Iceberg](../learn/06-iceberg.md) and [lesson 7, silver](../learn/07-silver.md): D21

## Sources { #sources }

- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
