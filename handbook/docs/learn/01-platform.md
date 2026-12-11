# Урок 1. Платформа: запуск и результат, витрина GMV

Уровень: базовый

Вид: короткий

Нужно знать: только раздел [«С чего начать»](../start/index.md)

Цель: объяснить, что делает платформа, какие команды на стенде безопасны, и прочитать GMV по дням из витрины `mart_daily_sales`.

## Что происходит и почему так

Платформа ведёт одну строку заказа от таблицы в PostgreSQL до графика в Superset. Путь такой: источник, Debezium и Kafka, bronze (сырые события), silver (актуальное состояние таблиц), gold (витрины dbt), BI. Подробно слои описаны в [архитектуре за 5 минут](../start/architecture-in-5-minutes.md), каждый из них разбирается в следующих уроках.

Стенд это контейнеры с настоящим состоянием: данные Postgres, топики Kafka, файлы озера, контрольные точки Spark. Поэтому первая сессия идёт по правилу: сначала только чтение, запись осознанно, уничтожение только после того, как понятно, что пропадёт. Безопасны `make verify-fast`, `make reconcile`, `make status` и `select` в Trino. Реплей, `make verify` (перед проверкой сливает silver), `make silver` и `make dbt-build` пишут данные, `make nuke` и `make chaos-<имя>` ломают или удаляют. Полный список по уровням риска: [Безопасный первый запуск](../start/first-run.md). Если стенда нет, его поднимают по [README, Quick start](../../../README.md#quick-start).

Главный для этого урока результат платформы это витрина `mart_daily_sales` в gold: по одной строке на дату покупки и штат продавца. Главная метрика в ней GMV: сумма `price` по живым (не удалённым) позициям заказов, статус которых не `canceled` и не `unavailable`. Доставка (`freight_value`) отдельная метрика. Определение лежит в блоке `gmv` файла [`dbt/models/docs.md`](../../../dbt/models/docs.md); там же `canceled_gmv`. Почему витрина устроена как инкрементальная таблица с заменой целых дат: [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart).

## Схема

[![D02, контейнеры платформы](../diagrams/d02-containers/enterprise.svg)](../diagrams/d02-containers/enterprise.svg)

D02 показывает, какие контейнеры составляют платформу и к каким профилям они относятся: от этого зависит, что на стенде вообще запущено.

[![D05, поток данных](../diagrams/d05-data-flow/enterprise.svg)](../diagrams/d05-data-flow/enterprise.svg)

D05 показывает путь данных по слоям. Читайте её сверху вниз и найдите на ней место, где появляется `mart_daily_sales`: это последний шаг перед BI.

## Команды на чтение

Обе команды не пишут в Postgres, Kafka и озеро (`Makefile:65` (`writes`)). Вывод снят 04.12.2026, время UTC указано в первой строке каждого блока. Как читать gold и почему брать каталог `lake_ro`, а не `lake`: [Подключиться и читать gold](../guides/query-gold.md).

Проверка, что слои сходятся с источником (`make verify-fast`, последняя строка должна быть `verify ok`):

```
04.12.2026 17:03 UTC
$ make verify-fast | tail -12
customers    postgres    99441  silver    99441  rows ok   keys ok   sums -  values ok
...
orders       postgres    96358  silver    96358  rows ok   keys ok   sums -  values ok
...
verify ok
```

Продажи последней даты витрины, пять строк по штатам продавца (Trino, каталог `lake_ro`, пользователь `superset`, запрос из [руководства](../guides/query-gold.md)):

```
04.12.2026 17:23 UTC
$ docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --user superset --catalog lake_ro --schema gold --output-format ALIGNED --execute "select purchase_date, seller_state, orders_count, canceled_orders, gmv from mart_daily_sales order by purchase_date desc, gmv desc limit 5"
 purchase_date | seller_state | orders_count | canceled_orders |  gmv
---------------+--------------+--------------+-----------------+--------
 2026-07-18    | SP           |            9 |               0 | 738.54
 2026-07-18    | RJ           |            3 |               0 | 165.70
 2026-07-18    | MA           |            1 |               0 | 122.99
 2026-07-18    | SC           |            1 |               0 |  89.90
 2026-07-18    | MG           |            1 |               0 |  69.00
(5 rows)
```

## Самопроверка

- До запуска `make verify-fast` предскажите: совпадёт ли число строк `orders` в Postgres и в silver и какой будет последняя строка. Сверьте с выводом: числа должны совпасть, последняя строка `verify ok`.
- Предскажите, что в витрине идёт после последней даты в Postgres. Ответ: ничего, дата покупки не бывает позже последнего заказа источника. Сверьте `max(purchase_date)` с `max(order_purchase_timestamp)` из [урока 2](02-source.md).
- Почему GMV по дате не равен сумме `price` всех позиций за этот день? Сверьте с определением в `dbt/models/docs.md`: не входят позиции отменённых и недоступных заказов и удалённые позиции.

## Вопросы

1. Что делает платформа в одной фразе, и где в ней граница между «сырым» и «актуальным» состоянием?
2. Чем `make verify-fast` отличается от `make verify` и почему первая сессия начинается с первого?
3. Как считается GMV и чем он отличается от `canceled_gmv`?
4. Почему BI читает `lake_ro`, а не `lake`?
5. Как объяснить на собеседовании, что в проекте проверено, а что нет: [interview notes, System design](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state).

## Ссылки

- [С чего начать](../start/index.md), [Безопасный первый запуск](../start/first-run.md), [Глоссарий](../start/glossary.md)
- [Подключиться и читать gold](../guides/query-gold.md)
- [Бизнес-метрики](../data/metrics.md)
- [README](../../../README.md), [OPERATIONS](../../../OPERATIONS.md), [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)
