# Marketplace Lakehouse: Handbook { #marketplace-lakehouse-справочник }

A local handbook for the marketplace-lakehouse project: a learning data platform that replays two years (2016-2018, about 100 thousand) of real Olist marketplace orders ([ADR-001](../../DECISIONS.md#adr-001-real-data-via-olist-replay)) through PostgreSQL, Debezium, Kafka and Spark into an Iceberg data lake, then builds verified dbt marts on Trino from it. The handbook explains how it works, shows diagrams and points to the repository documents, which remain the source of truth. The site is built locally, is not published and does not touch the running stack.

## How to read { #как-читать }

- The handbook's own pages (lessons, glossary, architecture chapters, diagrams) explain and connect. They do not restate facts, they link to a repository document: [README](../../README.md), [ARCHITECTURE](../../ARCHITECTURE.md), [OPERATIONS](../../OPERATIONS.md), [DECISIONS](../../DECISIONS.md), [evidence](../../docs/evidence.md).
- On the architecture pages, statements about reliability and speed have a status label and a source: an entry in [evidence](../../docs/evidence.md#status) (what is done, what is measured with a date, what is not proven yet: [Not proven yet](../../docs/evidence.md#not-proven-yet)), code or a test in the repository.
- Language: the site is in two languages, with a "Русский / English" switch in the header. Own pages have a translation; the exception is lessons 1-10, which are in Russian only. Repository documents (README, ARCHITECTURE, OPERATIONS, DECISIONS, evidence, runbooks) and generated reference pages (alerts, columns, contracts, gold catalog, DAGs, make commands, ports) are in English only. The glossary gives the English term and the explanation in the language of the page.

## Routes by role { #маршруты-по-ролям }

| If you are | Start here |
|---|---|
| learning the platform to explain it in an interview | [Learning path](learn/index.md), ten lessons about the journey of one order; role route: [student](roles/student.md) |
| new to the project | [Start Here](start/index.md), then the [glossary](start/glossary.md); role route: [newcomer](roles/newcomer.md) |
| a data analyst or BI developer | [Analyst route](roles/analyst.md) |
| a data engineer | [Data engineer route](roles/data-engineer.md) |
| a platform engineer, on call | [Platform/DevOps route](roles/platform.md) |
| a business or systems analyst | [Business analyst route](roles/business-analyst.md) |

All roles: [Routes by role](roles/index.md).

## Sections { #разделы }

| Section | What is inside | Original language |
|---|---|---|
| [Start Here](start/index.md) | what the platform is, architecture in 5 minutes, a safe first run, glossary | RU |
| [Learning path](learn/index.md) | 10 lessons | RU |
| [Routes by role](roles/index.md) | one page per role | RU |
| [Architecture](architecture/index.md) | arc42 chapters | EN |
| [Data Reference](data/index.md) | ERD, metrics, contracts, lineage | EN |
| [Operations](operations/index.md) | profiles, ports, alerts, runbooks, on-call page | EN |
| [Engineering Reference](engineering/index.md) | repository map, conventions, DAGs, make commands, ports, tests | EN |
| [Guides](guides/index.md) | how to change the platform and read its data: the change process and guides G1-G10 | EN |
| [Diagrams](diagrams/index.md) | catalog of all diagrams | RU |
| [Evidence](../../docs/evidence.md) | measurements, failure scenarios, what is not proven | EN |

## Diagram prototypes { #прототипы-схем }

Draft diagram variants and the style choice: [Diagram prototypes](prototypes.md).
