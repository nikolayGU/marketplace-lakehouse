# Маршрут: бизнес- и системный аналитик

Для того, кто выясняет назначение системы, её границы, процесс заказа и правила метрик.

1. [Start Here](../start/index.md): зачем нужна платформа.
2. [Context and scope](../architecture/context.md): участники и граница системы, процесс заказа в BPMN.
3. [Состояния заказа](../architecture/context.md#order-states-d13): восемь статусов и что их меняет.
4. [Business metrics](../data/metrics.md): правила метрик.
5. [Определения метрик в dbt](../../../dbt/models/docs.md): исходные формулировки правил.
6. [README, Business layer](../../../README.md#business-layer): какие вопросы бизнеса закрывают витрины.
7. [Дашборд Marketplace](../data/dashboard.md): какие графики и метрики уже есть и от какой даты считаются периоды.
8. [Оговорки данных](../data/caveats.md): почему число не сходится и чего в gold нет.
9. [Нужна новая метрика или колонка](../data/metrics.md#need-a-new-metric-or-column): что указать в заявке.
10. [Порядок изменений, кто согласует](../guides/change-process.md#what-writes-data-and-who-approves): владелец данных согласует смысл метрик, владелец платформы данных согласует записи в стенд.
11. [DECISIONS, ADR-001](../../../DECISIONS.md#adr-001-real-data-via-olist-replay): откуда данные и как они проигрываются.
12. [Glossary](../start/glossary.md): термины платформы.
13. [Каталог схем](../diagrams/index.md): все диаграммы.

Что роль меняет по [руководствам](../guides/index.md): ничего; формулирует правило метрики, которое аналитик вносит по руководству [модель dbt, метрика или колонка gold](../guides/add-dbt-model.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
