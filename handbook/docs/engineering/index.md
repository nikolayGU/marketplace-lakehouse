# Engineering Reference

Entry page for the engineering reference: DAGs, make commands, ports and profiles, tests. Most pages are generated from repository files at build time. Audience: engineers working on or running the stack.

- [DAGs and jobs](dags.md): DAG files of `airflow/dags`, generated
- [Make commands](make-commands.md): targets of the Makefile, generated
- [Ports and profiles](ports-profiles.md): services of `docker/compose.yaml`, generated
- [Alerts](../reference/alerts.md): generated from the Prometheus rules
- [Tests and checks](tests.md): each check with its command, where it runs, whether it writes data, and the state of its evidence
- [Repository map](repo-map.md): what each folder holds and which guide to open for a change
- [Code and review conventions](conventions.md): linters, hooks, commit format, decision records, who approves

## Sources

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)
