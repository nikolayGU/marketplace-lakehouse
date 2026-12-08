# Справочник данных { #data-reference }

Входная страница справочника данных: структура silver, колонки, бизнес-метрики, контракты и lineage. Аудитория: аналитики и инженеры данных.

- [ERD](erd.md): таблицы silver и gold, ключи и технические колонки; семь таблиц silver повторяют семь таблиц источника плюс технические колонки (см. `contracts/` и `oltp/migrations/001_schema.sql`)
- [Column dictionary](../reference/columns.md): генерируется из контрактов и файлов dbt
- [Gold catalog](../reference/gold-catalog.md): по разделу на каждую витрину gold (`fct_*`, `dim_*`, `mart_*`): описание, колонки и тесты, исходные модели, обновление, свежесть и объявленные потребители; генерируется при сборке
- [Business metrics](metrics.md): GMV, AOV и другие определения
- [Дашборд Marketplace](dashboard.md): графики, метрики и фильтры дашборда Superset, периоды от якорной даты
- [Оговорки данных](caveats.md): почему число не сходится и чего в gold нет
- [Data contracts](../reference/contracts.md): генерируется из `contracts/*.json`
- [Lineage](lineage.md): поток таблиц, пример колонки для GMV
- [dbt docs and column lineage](../reference/dbt-docs.md): полный граф dbt, собирается вручную командой `./build.sh dbt` против Trino

## Маршрут аналитика: от GMV до колонки источника за три клика { #route-for-an-analyst-gmv-to-a-source-column-in-three-clicks }

1. [Business metrics](metrics.md): найти GMV, его модель и колонку (`mart_daily_sales.gmv`) и определение.
2. [Lineage](lineage.md): пройти девять шагов GMV от витрины назад до `order_items.price` в Postgres.
3. [Column dictionary](../reference/columns.md): проверить каждую колонку на пути: смысл из описаний, а для колонок silver тип из контракта; типов gold в словаре нет, смотрите их через `describe`, как в [Lineage](lineage.md). Для полного графа dbt открыть [dbt docs](../reference/dbt-docs.md).

## Источники { #sources }

- [dbt/README.md](../../../dbt/README.md)
- [dbt/models/docs.md](../../../dbt/models/docs.md)
- [contracts/README.md](../../../contracts/README.md)
- [README, Data](../../../README.md#data)
