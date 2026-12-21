# Why docs-as-code

Why the handbook is a static site built from the repository and not a data catalog such as OpenMetadata or DataHub. Audience: engineers and interviewers who ask "why not a catalog?". The decision is [ADR-031](../../../DECISIONS.md#adr-031-handbook-docs-as-code-not-a-data-catalog-service).

## The decision

The handbook is built from the repository by `handbook/build.sh`: pages in Markdown, reference pages generated from the dbt yml, the contracts, the alert rules and the DAGs, diagrams from D2 and BPMN sources, column lineage from dbt-colibri. It has no long-running service and no metadata store. For one team and one repository this covers the catalog functions its readers use, at no memory cost at rest; what it leaves out is listed below. A platform with several teams and sources needs a catalog, see [When to revisit](docs-as-code.md#when-to-revisit).

## What a catalog would cost here

| | This handbook | OpenMetadata | DataHub |
|---|---|---|---|
| What has to run | nothing at rest; a build of about 20 s on a warm cache | MySQL or PostgreSQL, OpenMetadata-Server, OpenMetadata-Ingestion, Elasticsearch | MySQL, OpenSearch, Kafka, GMS, frontend, actions (containers of the quickstart example) |
| Memory by the documentation | none at rest | at least 6 GiB of memory and 4 vCPUs allocated to Docker | tested config: 2 CPUs, 8 GB RAM, 2 GB swap, 13 GB disk |
| Where the metadata lives | in git, next to the code | in the services listed above | in the services listed above |
| How it stays true to the code | the page changes in the same commit and is checked by the build | metadata is ingested from the sources | metadata is ingested from the sources |

The stand itself peaked at 8.33 GiB of the 11.7 GiB that WSL sees ([OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)), which leaves about 3.4 GiB. Neither catalog fits next to it. The numbers of both catalogs are the quickstart ones, not production ones.

## What the handbook covers instead

| Catalog function | Where it is in the handbook |
|---|---|
| Catalog of tables | [Gold catalog](../reference/gold-catalog.md): one section per mart, generated at build time from the dbt files and exposures |
| Columns and contracts | [Column dictionary](../reference/columns.md) and [Data contracts](../reference/contracts.md), generated from the contracts and the dbt yml |
| Entity model | [ERD](../data/erd.md) |
| Metric definitions | [Business metrics](../data/metrics.md), one source file: `dbt/models/docs.md` |
| Lineage | [Lineage](../data/lineage.md) by layer and for GMV; [dbt docs and column lineage](../reference/dbt-docs.md) for the full graph |
| Caveats of the data | [Data caveats](../data/caveats.md) |
| Search | the text search of the site (Zensical), not a search over metadata |

## What is not covered

- Search across all assets by metadata, with facets.
- Automatic ingestion of metadata from the running systems on a schedule.
- Lineage taken from runs; the column lineage comes from the SQL (dbt-colibri), not from executions.
- Profiling and the history of quality tests.
- Owners, domains and a glossary edited in a UI; owners are declared only for the consumers in the dbt exposures ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), and the [glossary](../start/glossary.md) is a static page.
- Discussions and tasks on assets.
- An API over the metadata.

## How the pages stay true

`./build.sh --check` fails on:

- a broken link, offline, also inside the SVG diagrams;
- a typo;
- a diagram whose rendered SVG drifted from its source;
- a gold column that is not declared in the dbt yml with a description;
- a translation whose headings, code blocks, link targets or table rows differ from the page it translates;
- the two site configurations whose menus differ.

References to lines of files (`file:N`) are checked in part: on the guide, lesson and data pages a word of the cited line must match, on the diagram pages the line only has to exist, and on the other pages they are not checked. The workflow `handbook` ([`handbook.yml`](../../../.github/workflows/handbook.yml)) runs the same command on every pull request and every push to `main`; after a push to `main` its job `deploy` publishes the site to GitHub Pages: <https://nikolaygu.github.io/marketplace-lakehouse/>. How to change a page: [Change the handbook](../guides/change-handbook.md).

## When to revisit

- Several teams, or sources outside this repository, need one place to find data.
- Lineage from runs is needed, not only from SQL.
- The owners of the data are not developers and edit descriptions without a commit.

The production table already lists a catalog: [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap), row Data governance (OpenLineage into DataHub or OpenMetadata). This page does not contradict it: the stand does not take a catalog, a production platform does.

## Sources

Documentation, read on 2026-12-11:

- [OpenMetadata, local Docker deployment](https://docs.open-metadata.org/latest/quick-start/local-docker-deployment)
- [DataHub, quickstart](https://docs.datahub.com/docs/quickstart)

Repository:

- [DECISIONS, ADR-031](../../../DECISIONS.md#adr-031-handbook-docs-as-code-not-a-data-catalog-service)
- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [`handbook/build.sh`](../../../handbook/build.sh)
