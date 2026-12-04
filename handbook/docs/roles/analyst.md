# Маршрут: аналитик данных и BI

Для того, кто ищет витрину, хочет понять метрику и написать запрос. Начинать с метрик, потом проверять происхождение колонки.

1. [Start Here](../start/index.md): общее представление о платформе.
2. [Business metrics](../data/metrics.md): где GMV, AOV и on-time rate и как они считаются.
3. [Определения метрик в dbt](../../../dbt/models/docs.md): исходные формулировки, включая фильтры отмен и дат покупки.
4. [README dbt](../../../dbt/README.md): какие витрины есть и как их собирают.
5. [Lineage](../data/lineage.md): от какого поля источника получается GMV.
6. [ERD](../data/erd.md): таблицы и ключи, из которых берутся данные.
7. [Column dictionary](../reference/columns.md): описание каждой колонки.
8. [Gold catalog](../reference/gold-catalog.md): по разделу на каждую витрину gold: описание, откуда берётся, как часто обновляется, кто читает.
9. [Glossary](../start/glossary.md): слои, мягкие удаления, время бизнеса и время обработки.
10. [README, Business layer](../../../README.md#business-layer): что считается и для кого.

Что роль меняет по [руководствам](../guides/index.md): [запрос к gold](../guides/query-gold.md); [модель dbt, метрика или колонка gold](../guides/add-dbt-model.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
