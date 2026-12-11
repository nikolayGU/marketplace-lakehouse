# Маршрут: платформа и DevOps { #маршрут-platform-и-devops }

Для того, кто поднимает стенд, следит за ним и чинит. Почти всё уже описано в эксплуатационных документах; справочник даёт навигацию.

1. [Развёртывание](../architecture/deployment.md): профили compose и лимиты памяти.
2. [OPERATIONS](../../../OPERATIONS.md): основной документ эксплуатации.
3. [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together): что работает вместе.
4. [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts): какие алерты есть и что делать, когда горит. Доставки алертов нет, их читают в интерфейсе Prometheus ([ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources)).
5. [Эксплуатация, runbook](../operations/index.md#runbooks): пошаговые действия по каждому типу сбоя.
6. [Alerts](../reference/alerts.md): каждое правило со ссылкой на свой runbook.
7. [Ports and profiles](../engineering/ports-profiles.md): порты и профили в одной таблице.
8. [Make commands](../engineering/make-commands.md): команды управления стендом.
9. [Риски и ограничения](../architecture/risks.md): что не доказано и где граница учебного проекта.
10. [OPERATIONS, Backup](../../../OPERATIONS.md#backup): регулярной копии нет, что теряет пересборка, почему копию `.env` хранят вне репозитория.
11. [Failure scenarios](../../../docs/failure-scenarios.md): проверенные отказы.
12. [Урок 10, отказ и восстановление](../learn/10-failure.md): что происходит при отказах и как стенд возвращается.
13. [Глоссарий](../start/glossary.md): WAL, слот репликации, checkpoint, retention.
14. [Дежурство: сработал алерт](../operations/on-call.md): страница дежурного.

Что роль меняет по [руководствам](../guides/index.md): [DAG или задача](../guides/add-dag.md), [алерт с runbook](../guides/add-alert.md), [обновление версии компонента](../guides/upgrade-component.md), [смена секрета](../guides/rotate-secret.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
