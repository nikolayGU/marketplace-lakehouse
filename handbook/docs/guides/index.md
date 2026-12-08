# Guides

How to change the platform and how to read its data. A guide answers "how do I do this"; how the system is built is in [Architecture](../architecture/index.md) and in the [Data Reference](../data/index.md), and a guide links there instead of repeating it.

The steps that change the platform were not run on the stand for this site; only the read-only queries of [Connect and query gold](query-gold.md) were, with their output and date. Each step is tied to a file and line, and to the commit that did the same kind of change, if there is one. A step with no such commit carries the label `Not proven` and a line saying how to check it. Labels are defined in [Status labels](../architecture/index.md#status-labels).

Every guide has the same sections: when to use, level and prerequisites, files in edit order, steps, checks, what writes data and who approves, rollback, worked example, status.

| Task | Role | Level | Guide |
|---|---|---|---|
| Change process: from an idea to an accepted change | any | basic | [G0 Change process](change-process.md) |
| Connect and query gold, read only | newcomer, analyst | basic | [G1 Connect and query gold](query-gold.md) |
| Add a source table up to silver | data engineer | advanced | [G2 Add a source table up to silver](add-source-table.md) |
| Add or change a column | data engineer | advanced | [G3 Add or change a column](add-column.md) |
| Add a dbt model, metric or gold column | analyst, data engineer | intermediate | [G4 Add a dbt model, metric or gold column](add-dbt-model.md) |
| Add a DAG or a task | data engineer, platform engineer | intermediate | [G5 Add a DAG or a task](add-dag.md) |
| Add an alert with a runbook | platform engineer | intermediate | [G6 Add an alert with a runbook](add-alert.md) |
| Add a data quality check | data engineer | intermediate | [G7 Add a data quality check](add-quality-check.md) |
| Change the handbook | any | basic | [G8 Change the handbook](change-handbook.md) |
| Upgrade the version of a component | platform engineer | advanced | [G9 Upgrade a component version](upgrade-component.md) |
| Rotate a secret | platform engineer | advanced | [G10 Rotate a secret](rotate-secret.md) |

Start with G0 if you have not changed this repository before. Which roles change what is on the page of each role in [Routes by role](../roles/index.md).
