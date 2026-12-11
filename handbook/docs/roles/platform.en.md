# Route: platform and DevOps { #маршрут-platform-и-devops }

For someone who brings the stack up, watches it and fixes it. Almost everything is already described in the operations documents; the handbook provides navigation.

1. [Deployment](../architecture/deployment.md): compose profiles and memory limits.
2. [OPERATIONS](../../../OPERATIONS.md): the main operations document.
3. [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together): what runs together.
4. [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts): which alerts exist and what to do when one fires. Alerts are not delivered anywhere, they are read in the Prometheus UI ([ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources)).
5. [Runbooks](../operations/index.md#runbooks): step-by-step actions for each type of failure.
6. [Alerts](../reference/alerts.md): every rule with a link to its runbook.
7. [Ports and profiles](../engineering/ports-profiles.md): ports and profiles in one table.
8. [Make commands](../engineering/make-commands.md): commands to manage the stack.
9. [Risks and limits](../architecture/risks.md): what is not proven and where the boundary of a learning project lies.
10. [OPERATIONS, Backup](../../../OPERATIONS.md#backup): there is no regular backup, what a rebuild loses, why a copy of `.env` is kept outside the repository.
11. [Failure scenarios](../../../docs/failure-scenarios.md): the verified failures.
12. [Lesson 10, failure and recovery](../learn/10-failure.md): what happens on failures and how the stack comes back.
13. [Glossary](../start/glossary.md): WAL, replication slot, checkpoint, retention.
14. [On-call](../operations/on-call.md): the page of the person on duty.

What this role changes by the [guides](../guides/index.md): [a DAG or task](../guides/add-dag.md), [an alert with a runbook](../guides/add-alert.md), [a component version upgrade](../guides/upgrade-component.md), [a secret rotation](../guides/rotate-secret.md). Every role reads the [change process](../guides/change-process.md) and changes the handbook by the guide [a handbook page or diagram](../guides/change-handbook.md).
