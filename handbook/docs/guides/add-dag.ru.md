# Добавить DAG или задачу { #add-a-dag-or-a-task }

## Когда применять { #when-to-use }

Вам нужен новый DAG Airflow или новая задача в DAG, который не относится к DAG обслуживания. Примеры: задание по расписанию, DAG, который просыпается, когда другой публикует Asset, задача Spark, которая пишет в silver. Новая проверка данных это частный случай, см. [Добавить проверку качества данных](add-quality-check.md). DAG обслуживания `iceberg_maintenance` и `iceberg_orphans` остаются как есть: их политика это [ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy), а `make dags-check` ищет `iceberg_maintenance` по имени (`Makefile:192` (`iceberg_maintenance`)). Изменение там начинается с записи решения, см. [Процесс изменений](change-process.md). Новый DAG обслуживания (optimize, `expire_snapshots`, rewrite, orphans) меняет ту же политику, поэтому тоже начинается с записи решения, см. [Процесс изменений](change-process.md), шаг 3, и затем идёт по шагам ниже. Чтобы сменить расписание существующего DAG, см. [Сменить расписание существующего DAG](add-dag.md#change-the-schedule-of-an-existing-dag).

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: средний. Вы пишете на Python и знаете, что такое DAG, задача и pool. Проверка «на копии» в этом руководстве означает копию стенда: см. [Процесс изменений, Где проверять](change-process.md#where-to-check-a-copy-of-the-stand).

Сначала прочитайте:

- [Engineering, DAGs](../engineering/dags.md): список DAG и что делает каждый.
- [Архитектура, Строительные блоки](../architecture/building-blocks.md): где Airflow стоит между bronze, silver и gold.
- [Инженерия, Тесты и проверки](../engineering/tests.md): что покрывают `make check` и `make dags-check`.
- [Процесс изменений](change-process.md): порядок проверок и когда нужна запись решения.

## Файлы в порядке правки { #files-in-edit-order }

1. `tests/unit/test_dags.py:792` (`test_the_gold_pool_has_one_slot_and_dbt_build_takes_it`): тест, который фиксирует новую связку, пишется первым. Проверки таймаутов и принудительного удаления для каждого файла нового теста не требуют, они подхватывают новый файл сами, см. шаг 3 в разделе [Шаги](add-dag.md#steps). Откройте [файл](../../../tests/unit/test_dags.py).
2. `airflow/dags/lakehouse/settings.py:26` (`GOLD_WRITERS_POOL`): общие имена (pools, имя Asset, имена Variable). Добавляйте константу, только если она нужна новому DAG, и сначала прочитайте шаг 2 в разделе [Шаги](add-dag.md#steps), потому что этот файл импортирует каждый DAG. Код в `airflow/dags/lakehouse/` не импортирует Airflow, поэтому unit-тесты запускают его на хосте, а `.airflowignore` не пускает его в разбор DAG (`airflow/dags/.airflowignore:1` (`lakehouse/`)). Откройте [файл](../../../airflow/dags/lakehouse/settings.py).
3. `airflow/dags/dbt_build.py:15` (`Asset`): файл DAG, один файл на DAG в `airflow/dags/<name>.py`. Этот файл самая маленькая модель DAG с расписанием по Asset. Откройте [файл](../../../airflow/dags/dbt_build.py).
4. `airflow/dags/lakehouse/spark_task.py:9` (`spark_job_kwargs`): аргументы задачи Spark, с принудительным удалением контейнера и pool первым аргументом. Используйте его, не правьте: его импортируют и `iceberg_maintenance`, и `iceberg_orphans`, см. шаг 2 в разделе [Шаги](add-dag.md#steps). Откройте [файл](../../../airflow/dags/lakehouse/spark_task.py).
5. `Makefile:127` (`airflow-init`): только для нового pool; цель задаёт pools стенда. Откройте [файл](../../../Makefile).
6. `airflow/README.md:6` (`Schedule`): таблица DAG с расписанием и без таймаутов. Откройте [файл](../../../airflow/README.md).
7. `OPERATIONS.md:566` (`Schedule`): та же таблица в документе по эксплуатации, где есть ещё и таймауты. Откройте [файл](../../../OPERATIONS.md).
8. Места, которые закрепляют число DAG, см. шаг 10 в разделе [Шаги](add-dag.md#steps).
9. Только для новой задачи Spark: `streaming/spark_jobs/<job>.py`, модуль, который образ Spark запускает как `run-job.sh <job> [args]` (`streaming/run-job.sh:2` (`job`)); DAG передаёт `command=[job, *args]` (`airflow/dags/lakehouse/spark_task.py:10` (`command`)). Файл его тестов добавьте в `SPARK_TESTS` (`Makefile:160` (`SPARK_TESTS`)); `make test-spark` запускает тесты в образе. После правки пересоберите образ, см. [Процесс изменений](change-process.md), шаг 6. Образец: `432190e` (`streaming/spark_jobs/maintenance.py`, `tests/unit/test_maintenance.py`). Откройте [Makefile](../../../Makefile).

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](add-dag.md#status) и в разделе [Разобранный пример](add-dag.md#worked-example).

Проверка «на копии» означает отдельный checkout со своим стеком, никогда не работающий стенд: у стенда фиксированные имена контейнеров и порты (`airflow/dags/silver_upsert.py:54` (`container_name`)), поэтому второй стек на том же хосте с ним сталкивается.

1. Прочитайте DAG, устроенный как тот, который вам нужен. Для расписания от Asset: `airflow/dags/dbt_build.py:15` (`Asset`). Для расписания cron и задачи Spark: `airflow/dags/silver_upsert.py:30` (`schedule`). Для DAG по cron, который только читает: `airflow/dags/dq_checks.py:71` (`schedule`). Для DAG обслуживания со Spark: `airflow/dags/iceberg_maintenance.py:35` (`dag`), образец коммита `432190e`. Откройте [файл](../../../airflow/dags/iceberg_maintenance.py).
2. Поймите, что затрагивает сохранённая правка. `airflow/dags` смонтирован в планировщик и в обработчик DAG (`docker/compose.yaml:571` (`airflow/dags`), `docker/compose.yaml:597` (`airflow/dags`)), а обработчик перечитывает файлы каждые 60 секунд (`docker/airflow/airflow.env:18` (`REFRESH_INTERVAL`)); новый файл DAG появляется в течение минуты ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). Новому файлу DAG пауза не нужна: новый DAG стартует на паузе (`docker/airflow/airflow.env:9` (`DAGS_ARE_PAUSED_AT_CREATION`), это закреплено в `tests/unit/test_dags.py:1073` (`test_airflow_env_pauses_new_dags`)). Правка существующего файла DAG меняет этот DAG: сначала поставьте его на паузу командой `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags pause <dag_id>` (форма из `OPERATIONS.md:554` (`exec airflow-scheduler`), глагол из `OPERATIONS.md:576` (`pause`)), затем дождитесь в интерфейсе Airflow конца его текущего запуска, потому что пауза не останавливает запуск, который уже идёт (сравните `OPERATIONS.md:576` (`wait until`)). Правка в `airflow/dags/lakehouse/` меняет каждый DAG, который импортирует файл: все пять импортируют `lakehouse.settings`, а три импортируют `lakehouse.spark_task` (`grep -n '^from lakehouse' airflow/dags/*.py`), среди них `iceberg_maintenance` и `iceberg_orphans`. Синтаксическая ошибка там останавливает разбор и запуски всех этих DAG. Поэтому общий код меняйте, только если новый DAG не может нести изменение в своём файле или в новом модуле. Если общий код менять нужно, его утверждает владелец платформы данных и называет DAG для паузы; DAG `iceberg_*` остаются так, как их задаёт ADR-025, и ставятся на паузу только с этим утверждением. Проверка: DAG в интерфейсе Airflow показан на паузе. Not proven: ни один коммит не записывает паузу. Проверьте на копии. Для этого шага нужно утверждение из раздела [Что пишет данные и кто согласует](add-dag.md#what-writes-data-and-who-approves).
3. Сначала напишите тест и увидите его отказ. Тест вашей связки следует за `tests/unit/test_dags.py:792` (`test_the_gold_pool_has_one_slot_and_dbt_build_takes_it`). Три проверки идут для каждого файла `airflow/dags/*.py` без единой вашей строки (`tests/unit/test_dags.py:1133` (`DAG_FILES`)): `tests/unit/test_dags.py:1154` (`test_every_dag_ends_a_run_that_hangs`), `tests/unit/test_dags.py:1163` (`test_every_task_has_an_execution_timeout_within_the_dagrun_timeout`) и `tests/unit/test_dags.py:1194` (`test_every_task_ends_all_its_attempts_before_the_dagrun_timeout`). Они читают файл, а не загруженный DAG, поэтому файл должен вызывать `@dag(...)` с `dagrun_timeout=timedelta(...)` и `default_args={"execution_timeout": timedelta(...)}`, записанными литералами (`tests/unit/test_dags.py:1136` (`duration`)). Проверка: `uv run pytest tests/unit/test_dags.py -q`, новый тест падает до шага 4.
4. Напишите DAG в `airflow/dags/<name>.py`, как в `airflow/dags/dbt_build.py:15` (`Asset`). Задайте DAG `dagrun_timeout`, а каждой задаче `execution_timeout`. Все попытки задачи должны уместиться в запуск: `(retries + 1) * execution_timeout + retries * retry_delay` остаётся меньше `dagrun_timeout` (`Makefile:189` (`all attempts do not fit`)). Код, которому Airflow не нужен, кладите в `airflow/dags/lakehouse/`, чтобы его тестировали на хосте. Новой задаче Spark нужны файлы из пункта 9 в разделе [Файлы в порядке правки](add-dag.md#files-in-edit-order). Проверка: `uv run pytest tests/unit/test_dags.py -q`, последняя строка `<n> passed in <t>s`.
5. Выберите pool по тому, что пишет задача. Задача, которая пишет в silver, берёт `LAKE_WRITERS_POOL` (`airflow/dags/lakehouse/settings.py:23` (`LAKE_WRITERS_POOL`)); задача, которая пишет в gold, берёт `GOLD_WRITERS_POOL` (`airflow/dags/lakehouse/settings.py:26` (`GOLD_WRITERS_POOL`)). В обоих pools один слот, поэтому две задачи Airflow одного pool никогда не идут одновременно (`Makefile:128` (`lake_writers`), `Makefile:130` (`gold_writers`)). Задача Spark получает свой pool первым аргументом `**spark_job_kwargs(LAKE_WRITERS_POOL)`, как в `airflow/dags/silver_upsert.py:57` (`spark_job_kwargs`). Задача обслуживания silver (optimize, expire, rewrite) коммитит в silver и берёт `LAKE_WRITERS_POOL`; задача обслуживания gold берёт `GOLD_WRITERS_POOL` ([ADR-025](../../../DECISIONS.md#adr-025-iceberg-maintenance-policy), `DECISIONS.md:443` (`Pools`)). Свой pool не упорядочит её со слиянием. Проверка: `uv run pytest tests/unit/test_dags.py -q`.
6. Для нового pool добавьте константу в `settings.py`, строку `pools set` в `airflow-init` (`Makefile:127` (`airflow-init`)) и тест вроде `tests/unit/test_dags.py:801` (`test_the_lake_writers_pool_has_one_slot`), который читает текст Makefile. Проверка: unit-тест проходит. Образец это второй pool, `gold_writers`: `0134d57` добавил константу, `780795e` строку в `airflow-init`, `432190e` тест и `pool=GOLD_WRITERS_POOL` в `dbt_build.py`. Запуск `make airflow-init` затем создаёт pool в работающем Airflow, то есть пишет в стенд; см. [Что пишет данные и кто согласует](add-dag.md#what-writes-data-and-who-approves). Not proven: ни один коммит не записывает этот запуск. Проверка на копии: выполните его и прочитайте `airflow pools list` (`OPERATIONS.md:554` (`pools list`)).
7. Для DAG, который просыпается по данным, издатель перечисляет Asset в `outlets` (`airflow/dags/silver_upsert.py:56` (`outlets`)), а потребитель в `schedule` (`airflow/dags/dbt_build.py:15` (`Asset`)). Имя берётся из одной константы (`airflow/dags/lakehouse/settings.py:8` (`SILVER_ASSET_NAME`)). Потребитель на паузе пропускает событие и не получает его обратно, поэтому после снятия паузы запустите его один раз руками, с утверждением из раздела [Что пишет данные и кто согласует](add-dag.md#what-writes-data-and-who-approves) ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)). Проверка: `uv run pytest tests/unit/test_dags.py -q`. Not proven для нового имени Asset: существует только `lake.silver`. Проверка на копии: добавьте издателя и потребителя под лабораторным именем и прочитайте два значения `schedule` в интерфейсе Airflow.
8. Задача, которая запускает контейнер Docker, должна удалять его принудительно: это делают аргументы из `spark_job_kwargs` (`airflow/dags/lakehouse/spark_task.py:24` (`auto_remove`)), а простой `DockerOperator(...)` должен задать `auto_remove="force"`. Без этого задание Spark, у которого вышел таймаут, продолжает писать. Unit-тест это `tests/unit/test_dags.py:1284` (`test_every_docker_operator_removes_its_container_with_force`). Проверка: `uv run pytest tests/unit/test_dags.py -q`.
9. Запустите проверку DAG: `make dags-check`. Она импортирует каждый файл DAG в образе Airflow, офлайн (`Makefile:182` (`import_errors`)), и повторяет правила таймаутов, повторов и принудительного удаления на загруженных DAG. Проверка: код выхода 0, последняя строка начинается с числа DAG и `dags import, timeouts, retry budget, force removal and the maintenance switch checked:` (`Makefile:197` (`dags import`)). Not proven: правила появились после обоих образцов, см. [Разобранный пример](add-dag.md#worked-example), а вывод запуска не записан ни в одном публичном документе. Проверка на копии: добавьте DAG без `dagrun_timeout` и прочитайте строку `<dag>: no dagrun_timeout` (`Makefile:186` (`no dagrun_timeout`)).
10. Добавьте строку про DAG в две таблицы: `airflow/README.md:6` (`Schedule`) с расписанием и `OPERATIONS.md:566` (`Schedule`) с расписанием и таймаутами. Новый DAG меняет и числа, которые закрепляют другие файлы: `handbook/tests/test_gen_reference.py:311` (`count_dags`) роняет `./build.sh --check`, а список или число DAG стоят в `docs/evidence.md:25` (`iceberg_orphans`), `handbook/docs/diagrams/d02-containers/facts.md:92` (`All five DAGs`) и `handbook/docs/diagrams/d02-containers/model.d2:55` (`iceberg_orphans`). Остальные найдите командой `git grep -nE 'five DAGs|iceberg_orphans' -- ':!docs/planning'`. Проверка: прочитайте таблицы; ни один тест не сравнивает их с кодом. Образец: `84772f8` добавил строки `silver_upsert` и `dbt_build` в `OPERATIONS.md`, `617a8b0` строки `dq_checks` и `iceberg_maintenance` в `OPERATIONS.md` и `airflow/README.md`. Not proven: закреплённые числа сайта, ни один коммит не добавляет DAG после того, как они появились. Проверка на копии: добавьте файл DAG и запустите `./build.sh --check` в `handbook/`.
11. Линтер и все unit-тесты: `make check`. Проверка: [Проверки](add-dag.md#checks).
12. Прочитайте ошибки импорта, затем снимите DAG с паузы последним. Сначала `docker compose --env-file .env -f docker/compose.yaml exec airflow-scheduler airflow dags list-import-errors` не печатает ошибок (`OPERATIONS.md:555` (`list-import-errors`)). Затем `... airflow dags unpause <dag_id>` в той же форме (`OPERATIONS.md:560` (`unpause`)). Если это `dbt_build`, запустите его один раз руками, потому что Airflow не ставит в очередь событие Asset для DAG на паузе; снятие паузы и запуск требуют утверждения из раздела [Что пишет данные и кто согласует](add-dag.md#what-writes-data-and-who-approves). Проверка: первый запуск в интерфейсе Airflow заканчивается зелёным. Not proven: ни один коммит не записывает снятие паузы или первый запуск. Проверка на копии.

### Сменить расписание существующего DAG { #change-the-schedule-of-an-existing-dag }

Пример: `silver_upsert` с каждых 5 минут на каждые 10. Это смена решения, а не одной строки кода.

- Расписание это один литерал: `airflow/dags/silver_upsert.py:30` (`schedule`). Теста на него сейчас нет (`grep -n schedule tests/unit/test_dags.py` показывает только другие DAG). Сначала напишите тест и убедитесь, что он падает, по образцу `tests/unit/test_dags.py:963-967` (`test_orphans_dag_is_a_weekly_dry_run_by_default`): он проверяет `schedule` у `iceberg_orphans` через `dag_keywords`.
- Поставьте DAG на паузу перед правкой и дождитесь конца идущего прогона, как в шаге 2. Снимите с паузы последним, как в шаге 12.
- Расписание задают два решения: [ADR-007](../../../DECISIONS.md#adr-007-bronze-streaming-append-silver-batch-merge), `DECISIONS.md:118` (`every 5 minutes`), и [ADR-011](../../../DECISIONS.md#adr-011-airflow-3-localexecutor-dbt-through-bashoperator-spark-through-dockeroperator), `DECISIONS.md:190` (`every 5 minutes`). Новый интервал требует записи или примечания «As built» в ADR, с согласия владельца платформы данных.
- Алерт `FreshnessAbove15m` срабатывает при отставании silver больше 900 секунд (`observability/prometheus/alerts.yml:91` (`> 900`)). Это вывод по коду, не замер: при 10 минутах отставание может дойти до интервала плюс время прогона, поэтому запас до алерта меньше. Решите, двигать ли порог в том же изменении.
- Chaos-скрипт `scripts/chaos/silver-kill.sh` ждёт ближайшей границы `*/5` (`scripts/chaos/silver-kill.sh:6` (`*/5`)), лимит 360 секунд (`scripts/chaos/silver-kill.sh:116` (`SILVER_KILL_START_WAIT`)). Комментарий связывает ожидание с пятиминутной границей, так что при 10 минутах лимит, вероятно, мал: проверьте до следующего chaos-прогона.
- Найдите документы со старым интервалом: `git grep -nE '(\*/5|every 5 min|5 minutes|5-minute|5 min\b)' -- ':!docs/planning' ':!*.svg' ':!handbook/docs/guides/add-dag*' | grep -iE 'silver|merge|upsert'`. 11.12.2026 команда дала 60 строк в 36 файлах. Правьте их в том же изменении.
- Владелец платформы данных согласует изменение, паузу и снятие с паузы (см. [Что пишет данные и кто согласует](add-dag.md#what-writes-data-and-who-approves)).

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `uv run pytest tests/unit/test_dags.py -q` | `<n> passed in <t>s` | таймауты, бюджет повторов, принудительное удаление, pools и связка Asset, прочитанные из файлов DAG; стек и Docker не нужны |
| `make dags-check` | код выхода 0; последняя строка `<n> dags import, timeouts, retry budget, force removal and the maintenance switch checked: [<dag ids>]`; `Not proven`: записанного вывода нет | каждый файл DAG импортируется в образе Airflow, офлайн, с `docker/airflow/airflow.env`; те же правила таймаутов, повторов и удаления на загруженных DAG; каждая задача `iceberg_maintenance`, кроме `optimize`, ждёт выключателя: параметр запуска `expire_and_compact` и задача с `@task.short_circuit` (`airflow/dags/iceberg_maintenance.py:46` (`short_circuit`)); правило знает только этот DAG (`Makefile:192` (`iceberg_maintenance`)). Цель: `Makefile:175` (`dags-check`) |
| `make lint` | код выхода 0 | ruff, mypy, yamllint, sqlfluff и проверки shell. Цель: `Makefile:138` (`lint`) |
| `make check` | код выхода 0 | `lint` и unit-тесты, среди них `tests/unit/test_dags.py`. Цель: `Makefile:157` (`check`) |

`make dags-check` нужен образ `lakehouse/airflow:dev` (`Makefile:173` (`AIRFLOW_IMAGE`)), который `make up PROFILE=orchestrate` собирает при первом запуске (`OPERATIONS.md:545` (`builds lakehouse/airflow:dev`)); он работает с `--network none` и читает `airflow/dags` только на чтение; стека он не касается. CI запускает его как задачу `airflow-image` (`.github/workflows/ci.yml:155` (`dags-check`)). Проверки, которые читают загруженные DAG, это те, что unit-тесты сделать не могут: файлы DAG на хосте разбираются как текст, потому что Airflow там не установлен.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Шаги с 3 по 5 и с 7 по 11 меняют файлы и запускают тесты. В стек они ничего не пишут. Шаг 6 запускает `make airflow-init`, который пишет, см. ниже.
- `airflow/dags` смонтирован в работающий Airflow. Сохранённую правку Airflow читает в течение минуты, поэтому DAG без паузы может запуститься наполовину отредактированным, а правка общего кода в `airflow/dags/lakehouse/` затрагивает каждый DAG, который его импортирует (шаг 2). Ставьте DAG на паузу до правки, дождитесь конца его текущего запуска и снимайте паузу последним. Владелец платформы данных утверждает паузу и снятие паузы DAG на стенде и любую правку общего кода; пауза `iceberg_maintenance` или `iceberg_orphans` требует этого утверждения по имени.
- Добавленная вами задача пишет данные, когда DAG работает, а не когда вы сохраняете файл: задача silver фиксирует данные в silver через merge или `optimize`, задача gold через dbt. Pools упорядочивают задачи Airflow одного pool; задача, которая пишет слой без своего pool, нарушает эту гарантию. Владелец платформы данных утверждает новую задачу, которая пишет в silver или gold.
- `make airflow-init` пишет pools в базу Airflow работающего стека. Его безопасно повторять (`Makefile:127` (`airflow-init`)), а для нового pool его утверждает владелец платформы данных.
- Ручной запуск `silver_upsert` или `dbt_build` начинает запись в silver или gold. Делайте это только с утверждением владельца платформы данных. Пока `silver_upsert` не на паузе, `make silver` и `make verify` запускать нельзя, потому что два процесса делили бы один checkpoint ([OPERATIONS, Airflow](../../../OPERATIONS.md#airflow)).

## Откат { #rollback }

1. Поставьте DAG на паузу (`airflow dags pause <dag_id>`).
2. Сделайте `git revert` коммита. Монтирование показывает откатанный файл Airflow в течение минуты.
3. Если изменение добавило pool, он остаётся в базе Airflow и после отката: `make airflow-init` только задаёт pools, а не удаляет их. Not proven: удаление pool нигде не записано. Проверка на копии: выполните `airflow pools delete <name>` и прочитайте `airflow pools list`.
4. DAG, который сохранил Variable, оставляет её в базе Airflow, как `silver_upsert` оставляет `silver_upsert_last_bronze_snapshot` (`airflow/dags/lakehouse/settings.py:11` (`LAST_BRONZE_SNAPSHOT`)). Not proven: откат DAG нигде не записан. Проверка на копии: откатите DAG и прочитайте `airflow variables list`.
5. Снимите с паузы DAG, которые вы поставили на паузу, с утверждением выше. Для `dbt_build` запустите его один раз.

## Разобранный пример { #worked-example }

Два коммита построили первые четыре DAG, и ещё четыре коммита служат образцами для отдельных шагов. Ни один не проходит по шагам руководства подряд, они показывают, какие файлы затрагивает новый DAG.

`84772f8` добавил `silver_upsert` и `dbt_build`. `git show --stat 84772f8`:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `airflow/dags/dbt_build.py` | новый, 31 строка, `schedule=[Asset(SILVER_ASSET_NAME)]` | 4, 7 |
| `airflow/dags/silver_upsert.py` | новый, 70 строк, расписание cron, pool `lake_writers`, `outlets=[Asset(...)]` | 4, 5, 7 |
| `airflow/dags/lakehouse/settings.py` | новый, 78 строк, имена pool и Asset | 5, 7 |
| `airflow/dags/lakehouse/checks.py`, `clients.py`, `sql.py` | новые, общий код | 4 |
| `airflow/dags/.airflowignore` | новый, `lakehouse/` | 4 |
| `tests/unit/test_dags.py` | 81 новая строка | 3 |
| `OPERATIONS.md`, `ARCHITECTURE.md`, `DECISIONS.md` | таблица DAG и решение | 10 |

`617a8b0` добавил `dq_checks` и `iceberg_maintenance`. `git show --stat 617a8b0`: два файла DAG (85 и 34 строки), 28, 22 и 53 новые строки в `checks.py`, `clients.py` и `sql.py`, изменение 51 строки в `tests/unit/test_dags.py` и изменение 17 строк в `airflow/README.md`. Он доказывает шаги 3, 4 и 5 для DAG по cron, который читает, и pool на простой задаче. Он же изменил две таблицы DAG из шага 10, но ни один тест не сравнивает их с кодом.

`2afb936` добавил первый pool, `lake_writers`, в `airflow-init` и задал `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION`. Он доказывает форму шага 6 для одного pool и правило шага 2, что новые DAG стартуют на паузе. Второй pool это `0134d57`, `780795e` и `432190e`, см. шаг 6.

`e2ae619` пришёл позже (2026-10-30) и добавил в `Makefile`, `tests/unit/test_dags.py` и `tests/unit/test_makefile.py` правила таймаутов, бюджета повторов, принудительного удаления и фиксированных имён. Он источник шагов 3 и 8 и этих правил в шаге 9. Сама цель `dags-check` появилась в `37638ef` (2026-10-24), а проверка выключателя обслуживания в `22a8748` (2026-11-10). Два образца выше старше всех трёх, поэтому то, что `make dags-check` проверяет сегодня, это `Not proven` для `84772f8` и `617a8b0`. Большую часть покрывают unit-тесты, см. [Статус](add-dag.md#status).

`649cb68` образец для задачи, добавленной в существующий DAG: он добавил задачу `cdc_progress` в `dq_checks` (`airflow/dags/dq_checks.py`, 55 строк) вместе с 343 строками в `tests/unit/test_dags.py`, а `0134d57` добавил в него `reconcile_values` так же. Они доказывают шаги 3 и 4 для изменения в одну задачу.

Они не доказывают:

- паузу отредактированного DAG (шаг 2) и снятие паузы с запуском (шаг 12): ни один коммит их не записывает. `Not proven`.
- новое имя Asset (шаг 7), запуск `make airflow-init` для нового pool (шаг 6), закреплённые числа сайта (шаг 10) и вывод `make dags-check` (шаг 9). `Not proven`.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код существует |
| Шаги 3, 4, 5, 8, 11 | Verified: `tests/unit/test_dags.py` покрывает таймауты, бюджет повторов, принудительное удаление и связку pools; образцы `84772f8`, `617a8b0`, `e2ae619`, `649cb68` |
| Шаг 6, только файлы | Verified: unit-тесты читают текст Makefile; образцы `0134d57`, `780795e`, `432190e` |
| Шаг 10, две таблицы | Implemented: образцы `84772f8` и `617a8b0`, таблицы не охраняет ни один тест |
| Шаг 9, `make dags-check` | Implemented: цель и её правила существуют, CI её запускает; Not proven для этого руководства: запуск не записан, правила новее первых двух образцов |
| Шаги 2, 7, 12, запуск `make airflow-init`, закреплённые числа шага 10 и откат | Not proven: образца нет, проверка дана в шаге |

Руководство Implemented и Verified для нового файла DAG, который следует существующему образцу, и Not proven для паузы и живого снятия паузы, живого запуска `airflow-init` и нового Asset. Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
