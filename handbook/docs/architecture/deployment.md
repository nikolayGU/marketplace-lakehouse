# Deployment

Chapter 7 of arc42: compose profiles, memory limits and ports on one laptop. Audience: platform engineers.

## Deployment by compose profile (D04)

[![D04, deployment by compose profile](../diagrams/d04-deployment/enterprise.svg)](../diagrams/d04-deployment/enterprise.svg)

[Facts behind the diagram](../diagrams/d04-deployment/facts.md).

The diagram groups the containers by compose profile. The profile table with the commands and the memory of each combination stays in [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together); the port of each service is in [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001) and, generated from `docker/compose.yaml`, on [Ports and profiles](../engineering/ports-profiles.md).

## Why profiles

The memory limits of all profiles add up to more than the 12 GB that WSL2 is capped at, so compose profiles split the platform into groups that are started on purpose; at rest, all profiles but `tools` did run together (below) ([ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request), [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model)). Label: **Implemented**, profiles and memory limits in [`docker/compose.yaml`](../../../docker/compose.yaml), the sums of the limits in [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together); all profiles but `tools` running together: **Measured**, 2026-11-21, 20 of 20 containers healthy after a stop and start of the whole stack ([evidence, Status](../../../docs/evidence.md#status)); their memory at rest is recorded only in OPERATIONS (below). The idea in one list:

- `core` is the always-on base: source database, Kafka and Connect, object storage, the catalog and the bronze job. `make start` brings it up without the replayer container, plus `trino` from `query`.
- `query`, `orchestrate`, `stateful`, `obs` and `bi` add one concern each, and `jobs` holds the one-shot silver merge that Airflow launches.
- The replayer container is not part of the default start: it spends the replay budget, so it starts only through `make replay-live` ([ADR-016](../../../DECISIONS.md#adr-016-compose-profiles-the-replayer-container-only-on-request)).

Memory limits, log rotation, loopback ports, healthchecks and restart policy are set per service, with a few exceptions; the list is in [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model). Label: **Implemented** in [`docker/compose.yaml`](../../../docker/compose.yaml).

## What was measured

- Running all profiles except `tools` together: [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together) records a run on 2026-11-10 with its conditions. The record is in OPERATIONS, not in evidence, so it carries no label here.
- Stop and start of the whole stack with volumes kept, ending in `verify ok`: **Measured**, 2026-11-21 ([evidence, Status](../../../docs/evidence.md#status)).

Deployment is one host and one instance of every service ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)). High availability, environments and infrastructure as code are not part of the project; see [Risks and limits](risks.md).

## Sources

- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001)
- [ARCHITECTURE, Resource model](../../../ARCHITECTURE.md#resource-model)
- [Ports and profiles](../engineering/ports-profiles.md)
