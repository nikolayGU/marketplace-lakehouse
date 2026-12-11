# Качество { #quality }

Глава 10 arc42: как проверяется корректность (verify, reconcile, тесты dbt, dq_checks) и за какими индикаторами следят. Аудитория: инженеры и дежурные.

## Слои проверок { #layers-of-checks }

Каждая проверка ловит свой вид сбоев. Что покрывает каждая, сведено в [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci); здесь объяснено, зачем их несколько.

| Проверка | Что ловит | Когда запускается |
|---|---|---|
| Контракты и quarantine | события, которые нельзя привести к типам | внутри каждого слияния silver ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)) |
| `make verify` и `make verify-fast` | offset, взятый дважды, или разрыв между первым и последним offset, которые bronze взял по партиции; silver, отличающийся от Postgres | по требованию, заканчивается `verify ok` ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci), вывод в [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) |
| `reconcile` | потери и расхождения, которых не видит ни один слой по отдельности: число строк, набор первичных ключей, суммы decimal и отпечаток каждой колонки, 7 таблиц | часть verify и некоторых скриптов хаоса; каждый скрипт кончается проверкой своего инварианта, семь ещё проверяют offset bronze или reconcile ([README, What is proven](../../../README.md#what-is-proven), [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) |
| Тесты dbt | сломанные ключи, связи, диапазоны и правила мягкого удаления в витринах | при каждой сборке gold ([dbt/README.md](../../../dbt/README.md)) |
| `dq_checks` | дубликат ключа в silver, silver, отличающийся от Postgres в покое, отпечатки от источника к silver и от silver к gold | каждые 15 минут; пока CDC стоит, пишет `in flight` вместо ложного сбоя ([README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)) |
| `make check` и CI | код, линтер, юнит-тесты, тесты Spark, правила алертов | шесть задач CI ([OPERATIONS, CI](../../../OPERATIONS.md#ci)) |

Одного подсчёта мало: потерянную строку может компенсировать строка, которую следовало удалить, поэтому `reconcile` сравнивает ещё и ключи, суммы и значения ([interview notes, Data quality](../../../docs/interview-notes.md#data-quality)).

Состояние каждой проверки:

- `reconcile`: **Measured**, 2026-10-29 для строк, ключей и сумм и 2026-10-30 для значений каждой колонки ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)).
- `dbt build`: **Measured**, 2026-11-20 ([evidence, Status](../../../docs/evidence.md#status)).
- `dq_checks`: **Measured**, 2026-10-29 16:45, каждый `reconcile_*_differing` равен 0 ([evidence, First live run](../../../docs/evidence.md#first-live-run-2026-10-29)). Ответ `in flight` вместо ложного красного, пока CDC стоит: **Measured**, 2026-10-29, сценарий 6 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)).
- CI доказывает линтер, юнит-тесты, тесты Spark и `dbt parse`. Он не доказывает gold, цепочку Asset, `dq_checks` и дашборды: smoke на чистом клоне останавливается на silver, а эти части доказаны датированными ручными прогонами в [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke). Метка: **Verified** для частей CI; ручные прогоны **Measured**, начиная с 2026-10-29.

## Индикаторы { #indicators }

В эксплуатации смотрят на список SLI из [OPERATIONS, SLIs and thresholds](../../../OPERATIONS.md#slis-and-thresholds): свежесть bronze, silver и gold, состояние CDC и слот репликации. Это цели для ноутбука, а не SLO с бюджетом ошибок; страница сама это говорит, и справочник сохраняет её формулировку. SLO, бюджета ошибок и доставки алертов нет ([ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)).

Правила алертов проверяет promtool, а часть из них показана сработавшей вживую со временем срабатывания. Метка: **Verified** promtool (`make alerts-test`, 2026-11-06), **Measured** для живых срабатываний, 2026-10-23 и 2026-10-29 ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)). Остальные правила вживую срабатывающими не показаны.

Числа шагов пакетной обработки и объёмы таблиц в [evidence, Performance on the laptop](../../../docs/evidence.md#performance-on-the-laptop), **Measured** 2026-11-21. Сквозная задержка от записи в Postgres до gold **Not proven**: её не измеряли.

## Путь данных с проверками качества (D18) { #data-path-with-quality-gates-d18 }

Схема нарисована в натуральном размере, чтобы текст читался, и прокручивается по обеим осям внутри рамки ниже; рамка открывается на начале пути, в середине верхнего края. [Открыть в полном размере](../diagrams/d18-quality-flow/enterprise.svg).

<div class="diagram-scroll" style="overflow:auto; max-height:85vh"><object data="../diagrams/d18-quality-flow/enterprise.svg" type="image/svg+xml" style="width:2607px; height:5926px; max-width:none"><img src="../diagrams/d18-quality-flow/enterprise.svg" alt="D18, путь данных с проверками качества"></object></div>

D18 показывает путь данных от PostgreSQL до Superset и Grafana с шестью проверками и шестью из 13 алертов, каждый на своём шаге. Это выборка: не у каждого шага есть проверка, и не каждый сбой поднимает алерт (quarantine не поднимает). Нажмите на проверку или алерт, чтобы открыть его страницу, или на логотип, чтобы открыть сайт проекта.

[Факты за схемой](../diagrams/d18-quality-flow/facts.md).

Apache Kafka, Spark, Airflow, Superset и Iceberg это товарные знаки Apache Software Foundation, а Prometheus это товарный знак The Linux Foundation. Логотипы обозначают инструменты и не означают одобрения; см. [лицензии логотипов](../diagrams/_icons/LICENSES.md).

## Источники { #sources }

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, SLIs and thresholds](../../../OPERATIONS.md#slis-and-thresholds)
- [evidence](../../../docs/evidence.md)
- [evidence, Alerts and time to fire](../../../docs/evidence.md#alerts-and-time-to-fire)
- [OPERATIONS, CI](../../../OPERATIONS.md#ci)
- [dbt/README.md](../../../dbt/README.md)
- [interview notes, Data quality](../../../docs/interview-notes.md#data-quality)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [README, What is proven](../../../README.md#what-is-proven)
