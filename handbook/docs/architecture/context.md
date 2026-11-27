# Context and scope

Chapter 3 of arc42: who and what is outside the platform, and where its boundary runs, plus the order process of the marketplace in BPMN. Audience: business and system analysts, engineers new to the project.

## System context (D01)

![D01, system context](../diagrams/d01-context/enterprise.svg)

[Facts behind the diagram](../diagrams/d01-context/facts.md).

The diagram shows who and what sits outside the platform. The reading of it:

- The only external data input is the public Olist dataset. It is loaded into PostgreSQL and replayed from there, so the platform sees it as a live OLTP system ([ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)). Data licence and the sample: [README, Data](../../../README.md#data).
- The platform boundary is one laptop. Everything inside it runs on one host: the services in Docker Compose, the replay bursts as a host process ([Deployment](deployment.md), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)).
- Consumers read gold only: Superset and Grafana go through a read-only catalog and a Trino access rule ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 9). Label: **Measured**, 2026-10-29, `grafana` and `superset` read `lake_ro.gold` only ([evidence, Trino access control](../../../docs/evidence.md#trino-access-control)).
- The operator works on the same host. Most services have no login, which is the stated security model ([ADR-029](../../../DECISIONS.md#adr-029-local-security-model)).

The internal structure behind the boundary is the next level of detail: [Building blocks](building-blocks.md).

## Order process (D12)

<div class="bpmn-diagram" data-src="../diagrams/d12-order-process/order-process.bpmn"></div>

Static fallback: [order-process.svg](../diagrams/d12-order-process/order-process.svg). [Facts behind the diagram](../diagrams/d12-order-process/facts.md).

The process is the business view of the data that the replayer writes. Of the history, 80% is bulk-loaded as final rows and the remaining 20% is replayed: for that part each step of the process (created, approved, shipped, delivered, canceled) is written to the source as a real statement and travels the pipeline as a CDC change ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 1).

## Sources

- [README](../../../README.md)
- [DECISIONS, ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)
- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
- [README, Data](../../../README.md#data)
