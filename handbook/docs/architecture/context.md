# Context and scope

Chapter 3 of arc42: who and what is outside the platform, and where its boundary runs, plus the order process of the marketplace in BPMN and the order states. Audience: business and system analysts, engineers new to the project.

## System context (D01)

[![D01, system context](../diagrams/d01-context/enterprise.svg)](../diagrams/d01-context/enterprise.svg)

[Facts behind the diagram](../diagrams/d01-context/facts.md).

The diagram shows who and what sits outside the platform. The reading of it:

- Three parties sit outside: the public Olist dataset (external data), the data analyst (gets the Marketplace dashboard of 13 charts) and the data or platform engineer (operates the Airflow DAGs, reads Grafana and the alerts in the Prometheus UI). Superset, Grafana and the other services are inside the boundary.
- The only external data input is the public Olist dataset. It is loaded into PostgreSQL and replayed from there, so the platform sees it as a live OLTP system ([ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)). Data licence and the sample: [README, Data](../../../README.md#data).
- The platform boundary is one laptop. Everything inside it runs on one host: the services in Docker Compose, the replay bursts as a host process ([Deployment](deployment.md), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)).
- The analyst gets data from gold only: Superset and the Trino datasource of Grafana go through a read-only catalog and a Trino access rule ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 9). Label: **Measured**, 2026-10-29, `grafana` and `superset` read `lake_ro.gold` only ([evidence, Trino access control](../../../docs/evidence.md#trino-access-control)).
- The operator works on the same host. Most services have no login, which is the stated security model ([ADR-029](../../../DECISIONS.md#adr-029-local-security-model)).

The internal structure behind the boundary is the next level of detail: [Building blocks](building-blocks.md).

## Order process (D12)

<div class="bpmn-diagram" data-src="../diagrams/d12-order-process/order-process.bpmn"></div>

Static fallback: [order-process.svg](../diagrams/d12-order-process/order-process.svg). [Facts behind the diagram](../diagrams/d12-order-process/facts.md).

Level: business process, one order across four participants. The lanes of the process are customer, marketplace, seller and carrier. The process is the business view of the data that the replayer writes. Of the history, 80% is bulk-loaded as final rows and the remaining 20% is replayed: for that part each step of the process (created, approved, shipped, delivered, canceled) is written to the source as a real statement and travels the pipeline as a CDC change ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), item 1).

## Order states (D13)

```mermaid
stateDiagram-v2
    direction LR
    [*] --> created: INSERT into shop.orders
    created --> approved: 19 815 orders
    created --> canceled: 73
    approved --> shipped: 19 655
    approved --> canceled: 90
    approved --> invoiced: 39
    approved --> unavailable: 30
    approved --> processing: 1
    shipped --> delivered: 19 501

    note right of shipped
        Replayed share of the history only.
        154 orders stay in shipped.
        The other 80% are loaded at once
        with the final status, no transitions.
        Canceled before shipping also deletes the items.
    end note
```

[Facts behind the diagram](../diagrams/d13-order-states/facts.md).

The source allows eight order statuses. The diagram shows the transitions observed in the replayed part of the history, the 20% that the replayer writes step by step; the other 80% is loaded at once with its final status, so it has no transitions to draw. The replayer changes the status when its virtual clock (history time that the replayer runs faster than real time; speed `replay_speed` in [`settings.py`](../../../oltp/replayer/settings.py)) reaches a timestamp of the order in the dataset: `order_approved_at` gives approved, `order_delivered_carrier_date` gives shipped, `order_delivered_customer_date` gives delivered ([`load.py`](../../../oltp/replayer/load.py), `SCHEDULE`). Most replayed orders walk created, approved, shipped, delivered; canceled, unavailable, invoiced and processing are reached by one extra update one minute after the last step when the dataset ends on one of them. invoiced and processing have no timestamp of their own in the dataset: each is the last known status of an order with no carrier date ([D12 facts](../diagrams/d12-order-process/facts.md)). The code allows more than the data shows, for example a skipped step or other targets of the extra update; those paths are listed under [Gaps in the D12 facts](../diagrams/d12-order-process/facts.md#gaps), together with the orders that stay in shipped.

## Sources

- [README](../../../README.md)
- [DECISIONS, ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay)
- [ARCHITECTURE, Diagram](../../../ARCHITECTURE.md#diagram)
- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)
- [README, Data](../../../README.md#data)
