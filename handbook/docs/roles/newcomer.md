# Маршрут: новичок

Для того, кто видит проект впервые и хочет пройти путь от безопасного первого запуска до полного цикла.

## Первый час

Первые два шага можно пройти без стенда. С третьего нужен работающий стенд: если его нет, сначала поднимите его по разделу [Если стенда ещё нет](../start/first-run.md#если-стенда-ещё-нет), это отдельное время.

1. 5 минут: [что это за платформа](../start/what-is-this.md).
2. 10 минут: [архитектура за 5 минут](../start/architecture-in-5-minutes.md), схему и путь данных по слоям.
3. 15 минут: [безопасный первый запуск](../start/first-run.md), до раздела «Порядок первой сессии» включительно; запускайте только команды уровня 1 (`make status`, `make verify-fast`).
4. 15 минут: прочитать gold через `lake_ro`, как в [запросе к gold](../guides/query-gold.md).
5. 10 минут: по три строки на слой. Команды из корня репозитория, нужны поднятый профиль `query` и файл `.env`; каталог `lake_ro` только читает:

    ```
    q() { docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --output-format ALIGNED --execute "$1"; }
    q "select source_table, count(*) as events from bronze.cdc_events group by 1 order by 1"
    q "select _is_deleted, count(*) as orders from silver.orders group by 1"
    q "select purchase_date, sum(gmv) as gmv from gold.mart_daily_sales group by 1 order by 1 desc limit 3"
    ```

    Прогон 11.12.2026: в bronze семь строк (по таблице источника), в silver 96358 заказов с `_is_deleted = false`, удалённых нет, в gold три последних дня, самый свежий `2026-07-18`. Пока реплей не идёт, данные стоят. Больше примеров по слоям: [урок 7, команды на чтение](../learn/07-silver.md#команды-на-чтение).

6. 5 минут: [дашборд Marketplace](../data/dashboard.md) в Superset, если профиль `bi` поднят.

В конце вы знаете: из каких частей состоит платформа и куда идут данные, какие команды безопасны, как прочитать bronze, silver и gold без права записи и где смотреть бизнес-цифры.

## Полный маршрут

[OPERATIONS](../../../OPERATIONS.md) и [Глоссарий](../start/glossary.md) это справочники, не читать подряд: открывайте по мере надобности.

1. [Что это за платформа и для кого](../start/what-is-this.md): назначение за пару минут.
2. [Архитектура за 5 минут](../start/architecture-in-5-minutes.md): основные части.
3. [Безопасный первый запуск](../start/first-run.md): что можно и чего нельзя.
4. [README, Quick start](../../../README.md#quick-start): сами команды запуска.
5. [Глоссарий](../start/glossary.md): слова, которые нужно знать (справочник, не читать подряд).
6. [Дашборд Marketplace](../data/dashboard.md): Superset показывает витрины и бизнес-цифры.
7. [OPERATIONS, Dashboards](../../../OPERATIONS.md#dashboards): Grafana показывает здоровье конвейера и тот же GMV из `mart_daily_sales`.
8. [Учебный маршрут](../learn/index.md): для начала [урок 1](../learn/01-platform.md) (платформа и результат), [урок 2](../learn/02-source.md) (источник) и [урок 3](../learn/03-cdc.md) (CDC).
9. [OPERATIONS](../../../OPERATIONS.md): справка по ежедневной работе (справочник, не читать подряд).

Что роль меняет по [руководствам](../guides/index.md): ничего; чтобы посмотреть данные, [запрос к gold](../guides/query-gold.md). Любая роль читает [порядок изменений](../guides/change-process.md) и меняет справочник по руководству [страница или схема справочника](../guides/change-handbook.md).
