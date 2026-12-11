# What this platform is and who it is for { #что-это-за-платформа-и-для-кого }

A short explanation of the platform's purpose: which problem it solves, what is deliberately missing and who can use its materials. Audience: a newcomer and a recruiter who need the point in a couple of minutes.

## The point { #суть }

Marketplace Lakehouse (mini) is a small but real data platform. It takes the public dataset of real Olist marketplace orders, replays it through PostgreSQL as a stream of real `INSERT`, `UPDATE` and `DELETE` statements, captures every change with Debezium and turns it into a data lake (lakehouse) through the chain Kafka, Spark and Iceberg. On top of the lake, Trino and dbt build verified marts, which Superset and Grafana read. All of it runs on one laptop with 16 GB of memory ([README](../../../README.md)).

The goal of the project in one phrase from the architecture document: pass a real history through an OLTP database, capture the changes with CDC, store them in Iceberg and serve verified analytics, and treat operations, observability and recovery from failures as a full part of the work ([ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)).

The main question the platform answers: after breakage (a killed Spark, a restarted Connect, a failed Kafka), can you show that the warehouse still matches the source. For this there is the `reconcile` check and the failure scenarios, and every result carries the date of its run ([evidence](../../../docs/evidence.md#status)).

## What you can learn here { #что-здесь-можно-изучить }

- How changes get from the database to the lake tables and why no duplicates remain at the end: [architecture in 5 minutes](architecture-in-5-minutes.md), then the [arc42 chapters](../architecture/index.md).
- How the bronze, silver and gold layers are built and why there are three: [Glossary](glossary.md), [ARCHITECTURE, Layers](../../../ARCHITECTURE.md#layers).
- How the marts work and where the metrics come from: [data reference](../data/index.md), [metric definitions](../../../dbt/models/docs.md).
- How to run it and break it on purpose: [OPERATIONS](../../../OPERATIONS.md), [failure scenarios](../../../docs/failure-scenarios.md).

## What is deliberately missing { #чего-здесь-намеренно-нет }

The platform does not pretend to be production. These are absent on purpose: multi-broker Kafka, a Spark cluster, Schema Registry, ClickHouse, Kubernetes, Terraform, Ansible, Loki and a managed cloud. Each of them is beyond what one laptop and the goals of the project need. The reasons are recorded in decisions ADR-003 (one Kafka broker), ADR-006 (Spark in `local[2]`), ADR-012 (no Schema Registry) and ADR-015 (ClickHouse, Kubernetes, Terraform, Ansible, Loki) ([ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent), [DECISIONS](../../../DECISIONS.md)).

## The gap to production { #разрыв-с-продакшеном }

The `ARCHITECTURE.md` document compares the project with production honestly along eight directions: high availability, scale, security, data governance, environments and releases, observability and on-call, backup and recovery, cost. For each there is what is done here, what is missing and what is usually installed in production ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)). The security model is named separately as a lab model, not hardened: ports are bound to `127.0.0.1`, but many services have no login ([README, Limits and security](../../../README.md#limits-and-security), ADR-029).

## What is proven and what is not { #что-доказано-и-что-нет }

The handbook labels: Implemented (code exists), Verified (a test or check in the repository), Measured (numbers of a live run with a date), Not proven (not checked, with a reason). Measured and Verified by a run point to an entry in [evidence, Status](../../../docs/evidence.md#status), Implemented to code, Verified by a test to that test; Not proven means there is no entry in evidence. Evidence names the same statuses differently: `done` is Implemented and Verified, `measured` is Measured, `not done` and the section Not proven yet are Not proven.

| Claim | Label | Where to see it |
|---|---|---|
| Silver matches Postgres on 7 tables: rows, keys, decimal sums, column values | Measured, 2026-10-29 and 2026-10-30 | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| Failure scenarios with results | Measured, each scenario has a date | [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios) |
| Gold build in dbt | Measured, 2026-11-20 | [evidence, Status](../../../docs/evidence.md#status) |
| The path from a clean clone to silver | Measured, 2026-10-29; gold is not covered by this run | [README, Quick start](../../../README.md#quick-start), [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke) |
| Unattended run for 24 hours, recovery from a backup, the `iceberg_orphans` schedule | Not proven | [README, Limits and security](../../../README.md#limits-and-security), [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

The word "effectively-once" means one thing in the project: the final state of silver equals the source. It is not an end-to-end transactional guarantee ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).

## Who this handbook is for { #для-кого-этот-справочник }

The site is in two languages, with a switch in the header ([how to read](../index.md#как-читать)). Own pages have a translation, except lessons 1-10. Repository documents and generated reference pages are in English only. Glossary: the English term and the explanation in the language of the page. The handbook explains what the repository documents say briefly. Facts, commands and numbers stay in the repository documents, and the handbook pages link to them.

- A newcomer and a student: go through [Start Here](index.md) in order, then the [learning path](../learn/index.md). Route pages: [newcomer](../roles/newcomer.md), [student](../roles/student.md).
- A business analyst and an analyst: [metric definitions](../../../dbt/models/docs.md) and the [analyst route](../roles/analyst.md), the [business analyst route](../roles/business-analyst.md).
- A data engineer and a platform engineer: the [arc42 chapters](../architecture/index.md), the [data engineer route](../roles/data-engineer.md), the [platform route](../roles/platform.md).
- A recruiter and an interviewer: this page and [evidence](../../../docs/evidence.md) are enough to understand the scale and the limits; for questions there are the [interview notes](../../../docs/interview-notes.md).

The list of all routes: [roles](../roles/index.md).

## Sources { #sources }

- [README](../../../README.md): description and the list of what is proven
- [ARCHITECTURE, Goal](../../../ARCHITECTURE.md#goal)
- [ARCHITECTURE, What is deliberately absent](../../../ARCHITECTURE.md#what-is-deliberately-absent)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [ARCHITECTURE, Delivery guarantees: effectively-once](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)
- [README, Limits and security](../../../README.md#limits-and-security)
- [evidence, Status](../../../docs/evidence.md#status)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
- [DECISIONS](../../../DECISIONS.md)
