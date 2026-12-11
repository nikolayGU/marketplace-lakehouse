# Урок 9. Дальше по потоку: dbt, Airflow, BI

Уровень: базовый

Вид: короткий

Нужно знать: [урок 7](07-silver.md)

Цель: объяснить, что запускается после слияния silver, где лежат витрины и кто их читает.

## Что происходит и почему так

После каждого слияния silver Airflow получает событие Asset `lake.silver` (`airflow/dags/dbt_build.py:15` (`Asset`), имя в `airflow/dags/lakehouse/settings.py:8` (`SILVER_ASSET_NAME`)). Оно запускает DAG `dbt_build`, у которого нет расписания по времени: его `schedule` это Asset. Так gold пересобирается после каждого слияния с новыми данными (ADR-011, [DECISIONS](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator)). Исключение: DAG на паузе событие теряет и после снятия паузы его не получает; тогда gold отстаёт от silver, пока `dbt_build` не запустят руками, а `dq_checks` поднимает алерт `GoldStaleAtRest` ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).

dbt на Trino строит три слоя в `lake.gold` ([dbt/README.md](../../../dbt/README.md)):

- `staging`: `stg_<таблица>`, представления над семью таблицами silver. Удалённые строки остаются с признаком, фильтрует потребитель.
- `intermediate`: `int_orders_enriched` и `int_daily_sales`.
- `marts`: `fct_*`, `dim_*` и `mart_*`.

Superset и Grafana только читают: у них права `select` на таблицы `fct_*`, `dim_*`, `mart_*` через каталог `lake_ro`, записи нет. Это защита от ошибки, а не от злоумышленника: в Trino нет аутентификации, имя пользователя только метка ([ADR-028](../../../DECISIONS.md#adr-028-read-only-bi-access-catalog-lake_ro-and-trino-file-based-access-control), [OPERATIONS, Access control](../../../OPERATIONS.md#access-control)). Потребители объявлены в dbt как exposures (`dbt/models/marts/_exposures.yml`). В файле у каждого exposure список моделей `depends_on`.

Действия над DAG (запуск, пауза, снятие паузы) меняют стенд. В уроке они только упомянуты: делаются с согласия владельца стенда.

## Схема

[![D11, запуск dbt после слияния silver](../diagrams/d11-silver-dbt-run/enterprise.svg)](../diagrams/d11-silver-dbt-run/enterprise.svg)

D11: цепочка от слияния silver до сборки gold. Вторая схема, D06, показывает происхождение GMV от колонок источника до витрины.

[![D06, происхождение GMV](../diagrams/d06-lineage-gmv/enterprise.svg)](../diagrams/d06-lineage-gmv/enterprise.svg)

## Команды на чтение

Вывод снят 04.12.2026, время UTC стоит в каждом блоке. Обе команды `airflow` только читают.

```
04.12.2026 17:05 UTC
$ docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags list
dag_id              | fileloc                                  | owners  | is_paused | ...
====================+==========================================+=========+===========+ ...
dbt_build           | /opt/airflow/dags/dbt_build.py           | airflow | False     | ...
dq_checks           | /opt/airflow/dags/dq_checks.py           | airflow | False     | ...
...
silver_upsert       | /opt/airflow/dags/silver_upsert.py       | airflow | False     | ...
```

```
04.12.2026 17:05 UTC
$ docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags list-runs dbt_build
dag_id    | run_id                                                     | state   | run_after                        | ...
==========+============================================================+=========+==================================+ ...
dbt_build | manual__2026-11-20T20:28:04.114146+00:00                   | success | 2026-11-20T20:28:04.114146+00:00 | ...
dbt_build | asset_triggered__2026-11-06T16:20:28.344517+00:00_mQtQ8tnr | success | 2026-11-06T16:20:28.344517+00:00 | ...
...
```

```
04.12.2026 17:23 UTC
$ docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --user trino --catalog lake_ro --output-format ALIGNED --execute "show tables from lake_ro.gold"
          Table
-------------------------
 category_translation
 dim_customers
 dim_products
 dim_sellers
 fct_order_items
 fct_orders
 int_daily_sales
 int_orders_enriched
 mart_daily_sales
 mart_delivery_sla
 mart_seller_performance
 stg_customers
 stg_order_items
 stg_orders
 stg_payments
 stg_products
 stg_reviews
 stg_sellers
(18 rows)
```

`run_id` с префиксом `asset_triggered__` это запуск по Asset, `manual__` это ручной. Это вывод под пользователем CLI `trino`: ему видны все таблицы gold, в том числе представления `stg_*`, `int_*` и seed `category_translation`. Пользователи Trino `superset` и `grafana` видят только `fct_*`, `dim_*` и `mart_*` ([Подключиться и читать gold](../guides/query-gold.md)).

## Самопроверка

До запуска `list-runs dbt_build` предскажите: какие префиксы `run_id` вы увидите и почему среди них нет запусков по расписанию. Сверьте с выводом и со строкой `schedule` в `airflow/dags/dbt_build.py`. Затем предскажите, сколько слоёв моделей в `show tables` и по какому префиксу имени их различить.

## Вопросы

1. Что запускает `dbt_build` и почему не расписание?
2. Что мешает Superset и Grafana испортить gold и от чего эта защита не спасает?
3. Где в gold живут удалённые строки и кто их фильтрует?
4. Как показать, откуда в витрине берётся GMV? Сверьте с разделом «Analytics and BI» в [interview notes](../../../docs/interview-notes.md#analytics-and-bi).

## Ссылки

- Справочник: [DAG](../engineering/dags.md), [lineage](../data/lineage.md), [метрики](../data/metrics.md), [колонки](../reference/columns.md)
- Руководства: [добавить модель dbt](../guides/add-dbt-model.md), [добавить DAG](../guides/add-dag.md), [запросы к gold](../guides/query-gold.md)
- [dbt/README.md](../../../dbt/README.md), [OPERATIONS](../../../OPERATIONS.md)
