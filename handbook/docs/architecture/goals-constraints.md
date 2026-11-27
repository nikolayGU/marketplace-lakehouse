# Goals and constraints

Chapters 1 and 2 of arc42: what the platform is for and what limits it. Audience: engineers and interviewers who need the frame before the details.

## Sources

- [README](../../../README.md)
- [ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
- [DECISIONS, ADR-029](../../../DECISIONS.md#adr-029-local-security-model)

## Goals

The platform replays two years of real marketplace history through an OLTP database, captures every change with CDC, lands it in an Iceberg lakehouse and serves tested analytics. Operations, observability and failure recovery are treated as part of the product, not as extras ([ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)). It is a learning project: it is meant to be broken on purpose and explained ([README](../../../README.md)).

The one guarantee the design is built around is that silver ends up equal to the source. How that is defined, and what it depends on, is in [Cross-cutting concepts](concepts.md).

## Constraints

| Constraint | Effect on the design | Where it is decided |
|---|---|---|
| One 16 GB laptop | The memory limits of all profiles add up to more than the laptop gives, so services run in compose profiles started on purpose | [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [Deployment](deployment.md) |
| Real data, finite replay budget | 80% of the Olist history is bulk-loaded and 20% is replayed as real INSERT, UPDATE and DELETE statements; the unplayed part is a budget, so traffic comes in short bursts (`make replay-burst`) and the replayer container only on request | [ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay), [ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request) |
| Local security model | Loopback ports, no authentication on most services, shared accounts | [ADR-029](../../../DECISIONS.md#adr-029-local-security-model), [README, Security model](../../../README.md#security-model) |
| Components left out on purpose | Multi-broker Kafka, Spark cluster, Schema Registry, Kubernetes and others are absent | [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent) |

What a production deployment adds on top of these constraints is listed in [Risks and limits](risks.md).
