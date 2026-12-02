# Маршрут: platform и DevOps

Для того, кто поднимает стенд, следит за ним и чинит. Почти всё уже описано в эксплуатационных документах; справочник даёт навигацию.

1. [Deployment](../architecture/deployment.md): профили compose и лимиты памяти.
2. [OPERATIONS](../../../OPERATIONS.md): основной документ эксплуатации.
3. [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together): что работает вместе.
4. [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts): какие алерты есть и что делать, когда горит.
5. [Runbooks](../../../OPERATIONS.md#runbooks): пошаговые действия по каждому типу сбоя.
6. [Ports and profiles](../engineering/ports-profiles.md): порты и профили в одной таблице.
7. [Make commands](../engineering/make-commands.md): команды управления стендом.
8. [Risks and limits](../architecture/risks.md): что не доказано и где граница учебного проекта.
9. [Failure scenarios](../../../docs/failure-scenarios.md): проверенные отказы.

Что роль меняет по [руководствам](../guides/index.md): [DAG или задача](../guides/add-dag.md), [алерт с runbook](../guides/add-alert.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
