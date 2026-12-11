# Выполнение { #runtime }

Глава 6 arc42: как одно изменение проходит от PostgreSQL до silver во времени, как работают `silver_upsert` и `dbt_build` и что происходит при сбое. Аудитория: инженеры данных.

## Последовательность CDC (D10) { #cdc-sequence-d10 }

[![D10, одно изменение заказа от Postgres до silver](../diagrams/d10-cdc-sequence/sketch.svg)](../diagrams/d10-cdc-sequence/sketch.svg)

[Факты за схемой](../diagrams/d10-cdc-sequence/facts.md).

Как читать D10: заметки на схеме отмечают, где возникает повтор события и где он гасится. Повтор допустим в bronze и гасится в silver ключом и защитой по LSN. Факты за каждым элементом схемы лежат в его `facts.md` в папке схем. Список шагов того же пути это [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункты 1-4.

## Запуск silver во времени { #a-silver-run-in-time }

Три вещи определяют, что делает запуск `silver_upsert`, и ни одна из них не видна на диаграмме последовательности:

- **Ворота перед задачей Spark.** Первая задача DAG спрашивает у Trino последний снимок bronze и пропускает запуск, если нового нет, поэтому JVM Spark не стартует зря. Сама задача Spark читает всё, что bronze закоммитил после её собственного checkpoint; ворота лишь решают, запускать ли её ([interview notes, question 28](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state), [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)).
- **Один писатель за раз.** DAG разрешает один активный прогон, а у контейнера слияния фиксированное имя, поэтому второе слияние падает сразу, пока существует первое. Пулы выстраивают писателей silver и gold в очередь. Метка: **Implemented** (`airflow/dags/silver_upsert.py`, фиксированное имя контейнера и `max_active_runs`), а `make dags-check` в CI проверяет фиксированное имя ([OPERATIONS, CI](../../../OPERATIONS.md#ci)); падение второго слияния вживую не показано ([interview notes, question 28](../../../docs/interview-notes.md#system-design-oltp-to-lakehouse-with-correct-end-state), [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator)).
- **Слияние повторяемо.** Сбой посередине повторяет незавершённый пакет, и повтор не меняет того, что первая попытка уже слила ([OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)). Метка: **Verified**, тестом `tests/unit/test_silver_upsert.py::test_replaying_a_batch_changes_nothing` ([ADR-021, Consequences](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)). Изменения одного ключа упорядочены по LSN, это корректно при одном писателе; позиция коммита, которая осталась бы верной при нескольких писателях, уже хранится в bronze ([ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)).

## От silver к gold { #from-silver-to-gold }

[![D11, запуск silver_upsert и запуск dbt_build, который он стартует через Asset](../diagrams/d11-silver-dbt-run/enterprise.svg)](../diagrams/d11-silver-dbt-run/enterprise.svg)

[Факты за схемой](../diagrams/d11-silver-dbt-run/facts.md).

D11 это диаграмма активности одного запуска `silver_upsert` и запуска `dbt_build`, который стартует по его событию Asset, с ветками: нет нового снимка, упавшее слияние, `dbt_build` на паузе, упавшие тесты. Повтор показан в заголовке DAG, а не петлёй; ручной запуск `dbt_build` с переменными не нарисован; его таймауты это настроенные лимиты, а не измеренные длительности (см. [пробелы (Gaps) в фактах D11](../diagrams/d11-silver-dbt-run/facts.md#gaps)).

Успешное слияние публикует Asset `lake.silver`, который запускает `dbt_build`. dbt строит модели и запускает свои тесты в том же прогоне ([ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункт 6; [ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)). Метка: **Implemented** (`airflow/dags/dbt_build.py:15`); цепочку показывают датированные ручные прогоны, а не CI ([evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)), живые прогоны 2026-10-29 ([evidence, Status](../../../docs/evidence.md#status)).

Одно поведение легко упустить. Поставленный на паузу `dbt_build` пропускает событие Asset слияния и не догоняет после снятия с паузы, поэтому gold остаётся позади silver, пока DAG не запустят вручную; причина и обнаружение описаны в [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow), пункт 6. Алерт `GoldStaleAtRest` **Verified** только через promtool, вживую его срабатывание не показано ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)).

Задержка от записи в Postgres до строки в gold, сквозная: **Not proven**, в [evidence, Performance](../../../docs/evidence.md#performance-on-the-laptop) она числится неизмеренной. Длительности двух пакетных шагов **Measured**, 2026-11-21, в том же разделе.

## Сбой и восстановление { #failure-and-recovery }

[![D14, четыре сценария сбоя и как восстанавливается каждый](../diagrams/d14-failures/enterprise.svg)](../diagrams/d14-failures/enterprise.svg)

[Факты за схемой](../diagrams/d14-failures/facts.md).

D14 рисует четыре из одиннадцати описанных сценариев, по одной колонке на каждый, от симптома до измеренного результата: [1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch), [6](../../../docs/failure-scenarios.md#6-connector-stopped-for-30-minutes-wal-growth), [7](../../../docs/failure-scenarios.md#7-corrupted-event-in-topic) и [10b](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables). На схеме те же номера. Времена на ней взяты из единичных живых прогонов, это не средние, а у сценария 7 нет ни алерта, ни runbook.

Десять chaos-скриптов покрывают одиннадцать описанных сценариев (2a и 2b это один скрипт, `connect-restart.sh` с `MODE=restart` или `kill`; у сценария 10, нехватки памяти Trino, скрипта нет). Каждый скрипт ломает одну вещь и заканчивается проверкой своего инварианта. Таблица дат и измеренных результатов это [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), а описания лежат в [failure scenarios](../../../docs/failure-scenarios.md). Форму восстановления показывают два пути:

- **Spark bronze убит посреди пакета.** Spark повторяет пакет от checkpoint; ни дубля, ни пропущенного offset. Метка: **Measured**, 2026-10-07, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [описание сценария 1](../../../docs/failure-scenarios.md#1-spark-bronze-killed-mid-batch). Пропуск уже закоммиченной эпохи **Verified** юнит-тестом (`tests/unit/test_iceberg_sink.py`), а не живым прогоном ([ARCHITECTURE, Delivery guarantees](../../../ARCHITECTURE.md#delivery-guarantees-effectively-once)).
- **Слияние silver убито между двумя таблицами.** Сразу после kill silver слит частично, а после повтора Airflow снова ровный. Метка: **Measured**, 2026-11-06, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [описание сценария 10b](../../../docs/failure-scenarios.md#10b-silver-merge-killed-between-two-tables).

Поздние события: старое изменение, присланное повторно после более нового, не перезаписывает его, потому что защита его отбрасывает. Метка: **Measured**, 2026-10-07, [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios), [описание сценария 4](../../../docs/failure-scenarios.md#4-late-events).

Что не запускалось вживую (сценарий 10, потеря checkpoint silver, 24-часовой прогон без присмотра), описано в главе [Риски и ограничения](risks.md).

## Источники { #sources }

- [ARCHITECTURE, Data flow](../../../ARCHITECTURE.md#data-flow)
- [DECISIONS, ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge)
- [DECISIONS, ADR-021](../../../DECISIONS.md#adr-021-silver-upsert-one-availablenow-job-idempotent-merge-per-table)
- [DECISIONS, ADR-022](../../../DECISIONS.md#adr-022-bronze-keeps-the-commit-position-sourcesequence)
- [failure scenarios](../../../docs/failure-scenarios.md)
- [evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios)
- [evidence, Performance on the laptop](../../../docs/evidence.md#performance-on-the-laptop)
- [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert)
- [DECISIONS, ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator)
- [DECISIONS, ADR-030](../../../DECISIONS.md#adr-030-gold-dbt-on-trino-tables-per-run-one-incremental-mart)
