# Добавить проверку качества данных { #add-a-data-quality-check }

## Когда применять { #when-to-use }

Вы нашли способ, которым данные могут оказаться неверными, а проверки на него нет: правило для таблицы gold, ключ, который должен быть уникальным в silver, число, которое должно совпадать с источником. Это руководство помещает новую проверку в одно из трёх подходящих мест и перечисляет файлы, тесты и согласования. Оно не объясняет, что сравнивает каждая существующая проверка: это в главе [Качество](../architecture/quality.md) и в [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow).

Правило проекта: проверку никогда не ослабляют под результат. Если новая проверка красная, вы выясняете, почему данные неверны. Вы не смягчаете проверку, не поднимаете порог и не убираете из неё колонку, чтобы она позеленела. Порог для известной аномалии источника задаётся один раз, рядом записывается новый факт об источнике (число плохих строк и имя переменной порога, как в `dbt/tests/_tests.yml:6` (`assert_payments_match_order_value`)), и с согласия владельца данных. Красный результат дня такой причиной не бывает. `dbt/tests/_tests.yml:23` (`assert_gold_has_no_deleted_entities`) это строгий вид: падает любая строка.

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: средний. Вы читаете SQL и Python и знаете, что такое задача Airflow. «На копии» в этом руководстве означает копию стенда, как она определена в [Процесс изменений, Где проверять](change-process.md#where-to-check-a-copy-of-the-stand).

Сначала прочитайте:

- [Качество](../architecture/quality.md): какие слои проверяются и почему проверки трёх видов.
- [Справочник данных](../data/index.md) и [Lineage](../data/lineage.md): таблица, которую вы хотите проверить.
- [Добавить модель dbt, метрику или колонку gold](add-dbt-model.md), если проверке сначала нужна новая колонка, и [Добавить DAG или задачу](add-dag.md) про правила папки с DAG.
- [Процесс изменений](change-process.md): порядок проверок и когда нужна запись решения.

## Файлы в порядке правки { #files-in-edit-order }

Сначала выберите вид.

| Вид | Когда применять | Где запускается |
|---|---|---|
| A. тест dbt на gold | правило для одной таблицы gold или пары моделей, на SQL, по данным, которые построил dbt | в `make dbt-build` и в DAG `dbt_build` |
| B. проверка в DAG `dq_checks` | silver против самого себя или слой против Postgres, вердикт «в покое» | каждые 15 минут |
| C. reconcile источника и silver | новая таблица silver или новая колонка должна совпадать с Postgres | `make reconcile`, `make verify` и `dq_checks` |

### Вид A, тест dbt { #kind-a-a-dbt-test }

1. `dbt/tests/assert_gold_has_no_deleted_entities.sql:1` (`Soft`): сингулярный тест это один `select`, который возвращает плохие строки; нет строк значит зелёный. Скопируйте его форму в `dbt/tests/assert_<what>.sql`. Откройте [файл](../../../dbt/tests/assert_gold_has_no_deleted_entities.sql).
2. `dbt/tests/_tests.yml:23` (`assert_gold_has_no_deleted_entities`): описание теста с уровнем строгости и, для известной аномалии источника, числом плохих строк и именем переменной порога. Откройте [файл](../../../dbt/tests/_tests.yml).
3. Уровень строгости только для известной аномалии источника: `dbt/tests/assert_payments_match_order_value.sql:7` (`warn_if`) предупреждает выше 0 и падает выше порога из переменной dbt, `dbt/tests/assert_payments_match_order_value.sql:8` (`error_if`). У нового правила, которое должно выполняться всегда, `config` нет: оно падает на любой строке. Откройте [файл](../../../dbt/tests/assert_payments_match_order_value.sql).
4. Правило для многих колонок это обобщённый тест: `dbt/tests/generic/value_in_range.sql:1` (`value_in_range`), применяется в `dbt/models/staging/_staging.yml:78` (`value_in_range`). Откройте [файл](../../../dbt/tests/generic/value_in_range.sql).
5. Модульный тест, который фиксирует правило без стенда, если правило читается из SQL: `tests/unit/test_dbt_soft_delete.py:95` (`test_the_scan_reads_every_model_that_has_to_filter`). Откройте [файл](../../../tests/unit/test_dbt_soft_delete.py).

### Вид B, проверка в `dq_checks` { #kind-b-a-check-in-dq_checks }

1. `airflow/dags/lakehouse/sql.py:25` (`duplicate_keys`): SQL проверки, собранный из таблицы и ключа. Откройте [файл](../../../airflow/dags/lakehouse/sql.py).
2. `airflow/dags/lakehouse/checks.py:113` (`count_differences`): решение как простая функция от чисел, без Airflow и Trino, чтобы её мог вызвать модульный тест. Откройте [файл](../../../airflow/dags/lakehouse/checks.py). Сравнение по значениям живёт в `airflow/dags/lakehouse/reconcile.py:207` (`gold_stale`). Откройте [файл](../../../airflow/dags/lakehouse/reconcile.py).
3. `airflow/dags/dq_checks.py:81` (`silver_keys_unique`): задача, которая запускает запрос, печатает строку `dq <name>=<value>`, отправляет gauge и роняет запуск при плохом значении. Откройте [файл](../../../airflow/dags/dq_checks.py).
4. `airflow/dags/dq_checks.py:478` (`silver_keys_unique`): список в конце DAG, куда добавляется новая задача. Запуск ограничен 14 минутами, каждая задача 10 (`airflow/dags/dq_checks.py:75` (`dagrun_timeout`)).
5. `airflow/dags/lakehouse/settings.py:20` (`GOLD_STALE_RUNS`): имя переменной Airflow, если проверка считает запуски подряд. Откройте [файл](../../../airflow/dags/lakehouse/settings.py).
6. `observability/prometheus/alerts.yml:173` (`gold_stale_runs`): алерт на gauge, если кого-то нужно оповестить. Gauge `lakehouse.dq.*` уже попадают в Prometheus через одно сопоставление, поэтому новому имени новое сопоставление не нужно. См. [Добавить алерт с runbook](add-alert.md). Откройте [файл](../../../observability/prometheus/alerts.yml).
7. `tests/unit/test_dags.py:1470` (`test_gold_older_than_silver_at_rest_counts_a_stale_run`): тест задачи с заглушкой Airflow. `tests/unit/test_reconcile.py:293` (`test_gold_is_stale_only_when_silver_changed_after_the_last_rebuild`): тест чистой функции. Откройте [test_dags.py](../../../tests/unit/test_dags.py) и [test_reconcile.py](../../../tests/unit/test_reconcile.py).
8. `docs/runbooks/dq-checks.md:72` (`red`): что значит красная новая задача и что делать. Строки `dq_checks` в `OPERATIONS.md:570` (`dq_checks`) и `airflow/README.md:10` (`dq_checks`) перечисляют задачи DAG. Откройте [runbook](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task).
9. Порог. Правило, которое должно выполняться всегда, порога не имеет и роняет запуск на любой плохой строке, как `airflow/dags/dq_checks.py:81` (`silver_keys_unique`). Настраиваемого порога у задач `dq_checks` сегодня нет: `QUIET` это константа модуля (`airflow/dags/lakehouse/checks.py:9` (`QUIET`)), `Settings` (`airflow/dags/lakehouse/settings.py:66` (`Settings`)) читает окружение контейнеров, `docker/airflow/airflow.env`, а переменные Airflow в проекте хранят только состояние между запусками (`airflow/dags/lakehouse/settings.py:20` (`GOLD_STALE_RUNS`)). Порог для известной аномалии источника это решение, см. [Процесс изменений](change-process.md), шаг 3, с согласия владельца данных. Not proven: ни один коммит не добавляет порог в `dq_checks`.

### Вид C, reconcile источника и silver { #kind-c-the-reconcile-of-source-and-silver }

1. `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): колонки каждой таблицы, которые покрывает отпечаток. Таблица или колонка, которой здесь нет, по значениям не сравнивается.
2. `scripts/reconcile_sql.py:41` (`value_queries`): строит те же запросы отпечатка для shell. Громко падает для таблицы, которой `reconcile.py` не знает. Откройте [файл](../../../scripts/reconcile_sql.py).
3. `scripts/chaos/lib.sh:264` (`reconcile`): цикл, который печатает по строке на таблицу и задаёт код выхода. Откройте [файл](../../../scripts/chaos/lib.sh).
4. `scripts/verify.sh:69` (`reconcile`): здесь `make verify` останавливается, когда silver отличается от Postgres. Откройте [файл](../../../scripts/verify.sh).
5. `tests/unit/test_reconcile_sql.py:113` (`test_cli_value_queries_are_the_ones_the_dag_builds`) и `tests/unit/test_reconcile_shell.py:83` (`test_changed_value_under_equal_counts_and_keys_is_a_difference`). Откройте [test_reconcile_sql.py](../../../tests/unit/test_reconcile_sql.py) и [test_reconcile_shell.py](../../../tests/unit/test_reconcile_shell.py).

Вид C также один из шагов новой таблицы silver: запись в `TABLES` это шаг 10 руководства [Шаги](add-source-table.md#steps).

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](add-quality-check.md#status) и в [разобранном примере](add-quality-check.md#worked-example).

1. Запишите одним предложением, что должно выполняться и как выглядела бы плохая строка. Выберите вид по таблице выше. Проверка: вы можете назвать запрос, который возвращает плохие строки. Not proven: ни один коммит не фиксирует этот шаг. Проверьте, написав запрос и выполнив его через `select` в каталоге только для чтения, см. [Подключиться и читать gold](query-gold.md).
2. Поставьте DAG на паузу. Виды B и C: `dq_checks`. Вид A: `dbt_build`, потому что `dbt/` смонтирован в планировщик и сохранённый тест запустится в следующей сборке; пауза, запуск после снятия паузы и причина описаны в разделе [Шаги](add-dbt-model.md#steps), шаги 1, 8 и 10, образец `scripts/chaos/silver-kill.sh:78` (`pause`). `airflow/dags` смонтирован в планировщик только для чтения, он и запускает задачи (`docker/compose.yaml:571` (`airflow`)), поэтому сохранённая правка читается сразу. Сначала пауза: `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags pause dq_checks`, форма паузы из [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow). Пауза дольше 30 минут запускает `DqChecksStale` (`OPERATIONS.md:713` (`DqChecksStale`)). Проверка: в интерфейсе Airflow DAG показан на паузе. Not proven: ни один коммит не фиксирует паузу `dq_checks`. Проверьте на копии стенда.
3. Сначала напишите тест и увидьте, как он падает. Для видов B и C это модульный тест чистой функции и задачи; для вида A это модульный тест из шага 5 вида A или запуск нового теста на копии gold. Проверка по виду: вид A `uv run pytest tests/unit/test_dbt_soft_delete.py -q` или новый файл теста; виды B и C `uv run pytest tests/unit/test_reconcile.py tests/unit/test_dags.py -q`. Каждый красный до шага 4 и зелёный после него. Точная последняя строка не записана, `Not proven`.
4. Напишите проверку: SQL, функцию решения и задачу, либо тест dbt и его запись в YAML. Не копируйте порог из результата, который видите сейчас. Проверка: `make lint`, код выхода 0.
5. Запустите модульные тесты и проверки без стенда: `make check`, для вида B ещё `make dags-check`, для вида A `make dbt-parse`. Проверка: [Проверки](add-quality-check.md#checks).
6. Если проверке нужен алерт, добавьте его вместе с runbook, см. [Добавить алерт с runbook](add-alert.md). Проверка: `make alerts-test`. Образец: `85f84bb` добавил алерт `GoldStaleAtRest` и 35 строк случаев promtool. Записи runbook в этом коммите нет (правило получило `runbook_url` позже, `observability/prometheus/alerts.yml:178` (`runbook_url`)): здесь Not proven, см. руководство по алертам.
7. Один раз запустите новую проверку на живом стенде. Вид A: `make dbt-build`, пока `dbt_build` на паузе, см. [Что пишет данные и кто согласует](add-quality-check.md#what-writes-data-and-who-approves). Вид B: снимите DAG с паузы и посмотрите первый запуск или запустите его руками: `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags trigger dq_checks` (глагол из `OPERATIONS.md:601` (`trigger`)), с согласия владельца платформы данных. Вид C: `make reconcile`. Проверка: запуск зелёный или красный по причине, которую вы можете назвать. Not proven: ни один коммит не фиксирует первый запуск новой проверки. Проверьте на копии.
8. Если новая проверка красная, остановитесь. Выясните, неверны данные или неверна проверка. Обычная причина в данных: [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow) и runbook `docs/runbooks/dq-checks.md:72` (`red`) описывают, что значит упавшая задача `dq_checks`. Устраните причину. Никогда не смягчайте проверку, чтобы она прошла. Откройте [runbook](../../../docs/runbooks/dq-checks.md#a-red-dq_checks-task).
9. Снимите DAG с паузы в последнюю очередь: `airflow dags unpause dq_checks` в контейнере планировщика. Для вида A снимите с паузы `dbt_build` и один раз запустите его, см. шаг 2. Проверка: DAG идёт по расписанию в пределах 15 минут (`airflow/dags/dq_checks.py:71` (`schedule`)). Not proven: ни один коммит это не фиксирует.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `make lint` | код выхода 0; включает `sqlfluff lint models macros tests` в `dbt/`. Цель: `Makefile:138` (`lint`) | стиль SQL и Python |
| `make check` | код выхода 0, итог pytest `<n> passed`; точная строка не записана, `Not proven`. Цель: `Makefile:157` (`check`) | `lint` и все модульные тесты, среди них тесты образцовых коммитов |
| `make dags-check` | код выхода 0; последняя строка `<n> dags import, timeouts, retry budget, force removal and the maintenance switch checked: [...]` (`Makefile:197` (`checked`)). Цель: `Makefile:175` (`dags-check`) | каждый файл DAG импортируется без стенда, у каждой задачи таймаут, который укладывается в её повторы |
| `make dbt-parse` | код выхода 0, нет строки `ERROR`, точная строка `Not proven`. Цель: `Makefile:205` (`dbt-parse`) | проект dbt, новый тест и его YAML разбираются |
| `make dbt-build` | `Done. PASS=<n> WARN=<n> ERROR=0 ...`; в запуске 2026-11-20 было 0 ошибок и 4 предупреждения ([evidence](../../../docs/evidence.md)). Цель: `Makefile:208` (`dbt-build`) | новый тест проходит на живых данных; нужен `make start` |
| `make reconcile` | по строке на таблицу, `rows ok keys ok ... values ok`, как в [evidence](../../../docs/evidence.md) от 2026-10-30; код выхода 0. Цель: `Makefile:68` (`reconcile`) | Postgres и silver совпадают по строкам, ключам, суммам и отпечатку каждой колонки |

`make lint`, `make check`, `make dags-check` и `make dbt-parse` работают без стенда. `make dbt-build` и `make reconcile` его требуют.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Правка файлов ничего не пишет, но папки `dbt/` и `airflow/dags` смонтированы в живой Airflow: см. паузу в шаге 2.
- Тест dbt только читает. `make dbt-build` пишет в `lake.gold`: каждая табличная модель пересобирается целиком, см. [Что пишет данные и кто согласует](add-dbt-model.md#what-writes-data-and-who-approves). Один новый тест таблицу не меняет, а сборка меняет.
- `dq_checks` читает Postgres и Trino и отправляет gauge и переменные Airflow (счётчики запусков). Таблиц он не пишет. Новая задача, которая писала бы таблицу, была бы темой другого руководства.
- `make reconcile` только читает (`docs/evidence.md`: «It only reads»). `make verify` не входит в это руководство: он запускает merge silver, если это не `make verify-fast`.
- Папка DAG и `dbt/` смонтированы в живой Airflow. Пока `dq_checks` не на паузе, сохранённая правка запустится по следующему расписанию с недописанной проверкой; пока `dbt_build` не на паузе, сохранённый тест dbt запустится в следующей сборке после merge silver, а красный тест пропускает модели после него (сценарий 9 в [failure scenarios](../../../docs/failure-scenarios.md)). Пауза перед правкой, снятие паузы в последнюю очередь ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).
- Согласование: владелец платформы данных согласует паузу DAG, его запуск и сборку в `lake.gold`. Владелец данных согласует смысл нового правила и любой порог для известной аномалии источника. Более слабую проверку не согласует никто: это запрещено.

## Откат { #rollback }

1. Поставьте на паузу `dq_checks` (виды B и C) или `dbt_build` (вид A).
2. Сделайте `git revert` коммита, который добавил проверку, её тесты и её алерт.
3. Для вида A снова пройдите гейт (`make check`), снимите `dbt_build` с паузы и один раз запустите его; теста больше нет, gold не тронут. Для вида B снимите DAG с паузы и дайте пройти одному запуску.
4. Переменные Airflow удалённой проверки остаются в базе метаданных. Переменная, которую никто не читает, вреда не приносит; удалить её можно только руками, это шаг владельца платформы данных.
5. Если проверка была красной из-за настоящего дефекта данных, откат прячет дефект, а не чинит его. Не используйте откат для этого.

Not proven: ни один откат проверки качества не записан. Проверьте на копии.

## Разобранный пример { #worked-example }

### Вид A: `f648243` и `f723d5e` { #kind-a-f648243-and-f723d5e }

`git show --stat f648243` (10 файлов; те, что относятся к руководству):

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `dbt/tests/assert_gold_has_no_deleted_entities.sql` | новый файл, 55 строк | Вид A 1 |
| `dbt/tests/_tests.yml` | 8 строк | Вид A 2 |
| `dbt/tests/generic/value_in_range.sql` | новый файл, 13 строк | Вид A 4 |
| `dbt/models/staging/_staging.yml` | 92 строки: применение обобщённых тестов | Вид A 4 |
| `tests/unit/test_dbt_soft_delete.py` | новый файл, 151 строка | Вид A 5 |

`git show --stat f723d5e` (11 файлов) добавил четыре теста известных аномалий источника, среди них `dbt/tests/assert_payments_match_order_value.sql` (21 строка), с их записями в `dbt/tests/_tests.yml` (17 строк): образец уровня строгости для шага 3 вида A.

Два коммита доказывают файлы и модульные тесты вида A. Они не показывают паузу `dbt_build`, сборку с новым тестом и откат, и ни один коммит не добавляет тест так, как это руководство описывает с первого шага: эти части `Not proven`.

Ещё два коммита представляют виды B и C.

### `85f84bb`, новая проверка в `dq_checks` { #85f84bb-a-new-check-in-dq_checks }

Он добавил счётчик запусков «в покое», в которых gold старше silver, и алерт `GoldStaleAtRest`. `git show --stat 85f84bb` перечисляет 9 файлов:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `airflow/dags/lakehouse/reconcile.py` | 41 строка: запрос по снимкам и `gold_stale` | Вид B 2 |
| `airflow/dags/dq_checks.py` | 53 строки: подсчёт в задаче `reconcile_values` | Вид B 3 |
| `airflow/dags/lakehouse/settings.py` | 3 строки: имя переменной | Вид B 5 |
| `observability/prometheus/alerts.yml` | 11 строк: алерт | Вид B 6 |
| `observability/prometheus/alerts_test.yml` | 35 строк: случаи promtool | шаг 6 |
| `tests/unit/test_dags.py` | 163 строки: тесты задачи | шаг 3, вид B 7 |
| `tests/unit/test_reconcile.py` | 61 строка: тесты чистой функции и списка таблиц | шаг 3, вид B 7 |
| `scripts/chaos/silver-kill.sh`, `tests/unit/test_chaos_silver_kill.py` | скрипт хаоса и его тест | не относится к этому руководству |

Коммит доказывает код и тесты проверки в DAG, а также алерт с его тестами. Он не показывает паузу DAG, первый живой запуск и откат.

### `8164afe`, образец для `reconcile_sql.py` и `lib.sh` { #8164afe-a-sample-for-reconcile_sqlpy-and-libsh }

Он сделал так, что `make reconcile` и `make verify` сравнивают отпечаток каждой колонки, тот же, что использует `dq_checks`. `git show --stat 8164afe` перечисляет 13 файлов; относящиеся к руководству:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `scripts/reconcile_sql.py` | 46 строк | Вид C 2 |
| `scripts/chaos/lib.sh` | 27 строк | Вид C 3 |
| `scripts/verify.sh` | 4 строки, только комментарии; вызов `scripts/verify.sh:69` (`reconcile`) был до коммита | Вид C 4 |
| `tests/unit/test_reconcile_shell.py` | новый файл, 128 строк | Вид C 5 |
| `tests/unit/test_reconcile_sql.py` | 46 строк | Вид C 5 |

Остальные файлы коммита (журнал решений, `OPERATIONS.md`, `README.md`, `docs/`, файл правил репозитория) это документы того дня и не образец проверки. Коммит доказывает вид C для стороны shell; для `verify.sh` он ничего не доказывает, вызов там уже был. Он не доказывает новую таблицу в `airflow/dags/lakehouse/reconcile.py:52` (`TABLES`): это [Добавить таблицу источника до silver](add-source-table.md).

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код есть |
| Вид A: файлы и модульные тесты | Verified: `tests/unit/test_dbt_soft_delete.py` покрывает тест мягкого удаления; образцы `f648243` и `f723d5e` |
| Виды B и C: код, тесты и алерт образцов | Verified: их покрывают модульные тесты и случаи promtool, образцы `85f84bb` и `8164afe` |
| `dq_checks` и reconcile на живых данных | Measured: `dq_checks` от 2026-10-29 16:45, каждый `reconcile_*_differing` равен 0; `make verify-fast` от 2026-10-30 16:37 UTC, 7 таблиц `values ok` ([evidence](../../../docs/evidence.md)); для этого руководства не запускалось |
| `make dbt-build` | Measured: 2026-11-20, 0 ошибок, 4 предупреждения ([evidence](../../../docs/evidence.md)); для этого руководства не запускалось |
| Вид A, сборка с новым тестом при `dbt_build` на паузе | Not proven: ни один коммит не фиксирует паузу или сборку; проверьте на копии стенда |
| Шаги 1, 2, 7, 9, запись runbook из шага 6 и откат | Not proven: ни один коммит их не фиксирует, проверка дана в шаге |

Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
