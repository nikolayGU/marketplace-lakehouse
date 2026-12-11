# Урок 8. Как проверяется правильность

Уровень: средний

Вид: короткий

Нужно знать: [урок 3](03-cdc.md), [урок 4](04-kafka.md), [урок 5](05-spark-bronze.md), [урок 6](06-iceberg.md), [урок 7](07-silver.md)

Цель: объяснить, чем доказывается, что silver равен источнику, чем `make verify` отличается от `make verify-fast` и что делает DAG `dq_checks`.

## Что происходит и почему так

Доставка в проекте at-least-once: событие может прийти дважды. Конечное состояние silver равно источнику за счёт идемпотентного слияния по LSN ([урок 7](07-silver.md)). Это свойство нужно не заявлять, а проверять. Проверок несколько, и каждая ловит свой вид поломки: [страница «Качество»](../architecture/quality.md) объясняет, зачем их слои.

- `make verify` (`scripts/verify.sh`): ждёт, пока bronze догонит конец топиков Kafka, один раз запускает слияние silver, проверяет, что в bronze нет повторного offset и нет дыры между наименьшим и наибольшим offset партиции, затем вызывает `reconcile` и убеждается, что в bronze есть события всех семи таблиц. Последняя строка `verify ok` или причина отказа.
- `make verify-fast` (метка **Implemented**, `scripts/verify.sh`; вывод запуска от 30.10.2026 с `verify ok` в конце: [evidence](../../../docs/evidence.md#reconciliation-source-against-silver)): то же без слияния, только чтение. Полный `verify` пишет в silver (ключ `--no-merge` в `scripts/verify.sh:31` (`no-merge`) отключает запись), поэтому запускать его можно только с согласия владельца стенда: у checkpoint silver один писатель. Полный `verify` к тому же откажется (код 2), пока работает `airflow-scheduler` (`scripts/verify.sh:47` (`scheduler`)): так он не даёт двум писателям встать на один checkpoint. Оба режима откажутся, пока на порту 8000 играет реплеер (`scripts/verify.sh:53` (`no_other_replayer`)): сверка движущегося источника ничего не доказывает (`OPERATIONS.md:102` (`refuses`)).
- `make reconcile` (функция `reconcile` в `scripts/chaos/lib.sh:264` (`reconcile`)): для каждой из семи таблиц сравнивает Postgres и живые строки silver. Четыре сравнения: число строк, md5 отсортированных первичных ключей, суммы decimal-колонок, отпечаток значений. Запросы строит `scripts/reconcile_sql.py`. Сам `make reconcile` не проверяет, что стенд в покое ([runbook dq-checks](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task)): `DIFF`, пока играет реплей или silver ещё не слил свежий bronze, может значить «в пути», а не ошибку. Разбор начинается с этого вопроса.
- Отпечаток (fingerprint) строки это md5 значений всех колонок в одном каноническом тексте, собранном одинаково в Postgres и в Trino. Отпечаток таблицы это число строк и md5 отсортированных пар `ключ=отпечаток` (`airflow/dags/lakehouse/reconcile.py`). Он нужен, потому что одних счётчиков мало: потерянную строку может компенсировать неудалённая, а изменённое значение при тех же ключах счётчики не заметят.
- DAG `dq_checks` (`airflow/dags/dq_checks.py:71` (`schedule`), каждые 15 минут) сравнивает источник и silver по числу строк и отпечатку значений, проверяет уникальность ключей в silver, сверяет silver с gold и день за днём GMV источника с `gold.mart_daily_sales`. Пока события в пути или CDC стоит, сравнения с источником и GMV вердикта не дают (`in flight, no verdict`): сравнение движущегося источника ничего не доказывает. Уникальность ключей проверяется всегда.
- Тесты и CI: [страница «Тесты и проверки»](../engineering/tests.md).

Расхождение источника и silver значит стоп и разбор причины, а не правку проверки.

## Схема

[![D18, слои проверок качества](../diagrams/d18-quality-flow/enterprise.svg)](../diagrams/d18-quality-flow/enterprise.svg)

Схема кликабельная на [странице «Качество»](../architecture/quality.md): там она вставлена так, что ссылки внутри работают. Читайте сверху вниз по пути данных: справа от шага его проверка (зелёная рамка), красная ветка ведёт к условию сбоя и алерту.

## Команды на чтение

Вывод снят 04.12.2026, время UTC стоит в каждом блоке. Обе команды только читают. `verify-fast` дополнительно пишет служебный файл `.verify-stamp` в корне репозитория (он в `.gitignore`), в таблицах ничего не меняет.

```
04.12.2026 17:03 UTC
$ make verify-fast | tail -12
customers    postgres    99441  silver    99441  rows ok   keys ok   sums -  values ok
order_items  postgres   109191  silver   109191  rows ok   keys ok   sums ok (13185717.93 2185367.16)  values ok
...
verify: wrote the fast stamp for tree b6542541bbf5bde92dcef97ec223f2a3ac7dc95b
verify ok
```

```
04.12.2026 17:04 UTC
$ make reconcile | tail -12
customers    postgres    99441  silver    99441  rows ok   keys ok   sums -  values ok
order_items  postgres   109191  silver   109191  rows ok   keys ok   sums ok (13185717.93 2185367.16)  values ok
...
sellers      postgres     3095  silver     3095  rows ok   keys ok   sums -  values ok
```

Строка таблицы читается так: имя, число строк в Postgres и в silver, затем четыре вердикта. `sums -` значит, что в таблице нет decimal-колонок для суммы.

## Самопроверка

До запуска `make reconcile` предскажите: сколько строк вывода он даст (по таблице на источник) и у каких таблиц в колонке `sums` будет число, а не `-`. Ответ ищите в [контрактах silver](../reference/contracts.md): суммы считаются по decimal-колонкам. Затем запустите и сверьте. Второе упражнение: объясните, почему `verify-fast` может вернуть `verify ok`, а полный `verify` на том же дереве потребует согласия владельца.

## Вопросы

1. Чем отпечаток строк надёжнее сравнения числа строк и сумм?
2. Почему `make verify` пишет в silver, а `make verify-fast` нет, и что из этого следует для запуска?
3. Почему `dq_checks` не выносит вердикт, пока CDC стоит или события в пути?
4. Расхождение источника и silver: что вы делаете и чего не делаете? Сверьтесь с [runbook dq-checks, A red dq_checks task](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task) и вопросом 20 в [interview notes](../../../docs/interview-notes.md#data-quality).

## Ссылки

- [Качество](../architecture/quality.md), [Тесты и проверки](../engineering/tests.md)
- Руководство: [добавить проверку качества](../guides/add-quality-check.md)
- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci), [OPERATIONS](../../../OPERATIONS.md), [ARCHITECTURE](../../../ARCHITECTURE.md)
