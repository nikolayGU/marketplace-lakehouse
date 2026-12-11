# Добавить алерт с runbook { #add-an-alert-with-a-runbook }

## Когда применять { #when-to-use }

Вы хотите, чтобы Prometheus сообщал о состоянии, которого сегодня никто не видит: метрика пересекла порог, ряд исчез, сервис ушёл в цикл перезапусков. Каждому правилу нужен runbook, потому что тесты не пропускают правило без него. Как работают алерты и что значит каждый, описано в [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts) и в [справочнике алертов](../reference/alerts.md). Инцидент, на котором сработал существующий алерт, это другая задача: откройте runbook этого алерта.

Alertmanager нет ([ADR-023](../../../DECISIONS.md#adr-023-observability-metric-sources)): сработавший алерт читают в интерфейсе Prometheus, в `/api/v1/alerts` и на панели «Firing alerts», и никуда ничего не отправляется ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)).

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: средний. Вы читаете PromQL и YAML. Проверка «на копии» в этом руководстве означает копию стенда: см. [Процесс изменений, Где проверять](change-process.md#where-to-check-a-copy-of-the-stand).

Сначала прочитайте:

- [Alert reference](../reference/alerts.md): какие правила уже есть, чтобы не добавить второе на тот же симптом.
- [Архитектура, Качество](../architecture/quality.md): где на пути данных стоят проверки и алерты.
- [Эксплуатация](../operations/index.md): как работает стенд.
- [Инженерия, Тесты и проверки](../engineering/tests.md): что покрывает `make alerts-test`.
- [Процесс изменений](change-process.md): порядок проверок и когда нужна запись решения.

## Файлы в порядке правки { #files-in-edit-order }

1. `tests/unit/test_alerts.py:53` (`test_sixteen_rules`): число правил. Новое правило его меняет, поэтому это место для правки, а не проверка, которую надо ослабить. Сначала запишите новое число и увидите отказ теста, и переименуйте тест под новое число, как и имена с числом в других руководствах это места для правки. Откройте [файл](../../../tests/unit/test_alerts.py).
2. `observability/prometheus/alerts_test.yml:69` (`SlotWalHeldIdle`): тест promtool для правила, сначала случаи отказа (что не должно срабатывать), затем случай, который срабатывает. Откройте [файл](../../../observability/prometheus/alerts_test.yml).
3. `observability/prometheus/alerts.yml:37` (`SlotWalHeldIdle`): само правило, с `expr`, `labels` и двумя аннотациями. Откройте [файл](../../../observability/prometheus/alerts.yml).
4. `docs/runbooks/slot-wal-growth.md:1` (`SlotWalHeldIdle`): runbook. Один runbook может обслуживать несколько алертов, как этот. Откройте [файл](../../../docs/runbooks/slot-wal-growth.md).
5. `OPERATIONS.md:704` (`Expression`): строка таблицы алертов и число в предложении над ней, `OPERATIONS.md:683` (`13 alerts`). Откройте [файл](../../../OPERATIONS.md).
6. `OPERATIONS.md:907` (`Runbook`): строка, которая перечисляет runbook с полным путём. Эту таблицу читает тест. Откройте [файл](../../../OPERATIONS.md).
7. Места, которые приводят число правил, см. шаг 8 в разделе [Шаги](add-alert.md#steps).

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](add-alert.md#status) и в разделе [Разобранный пример](add-alert.md#worked-example).

1. Убедитесь, что ни одно существующее правило не покрывает симптом: прочитайте [справочник алертов](../reference/alerts.md) и `OPERATIONS.md:704` (`Expression`). Решите, какой runbook использует алерт. Если runbook для того же симптома есть, расширьте его новым алертом, как это сделал `610694d`. Проверка: таблица runbook в `OPERATIONS.md:907` (`Runbook`) перечисляет файл.
2. Поменяйте число в `tests/unit/test_alerts.py:53` (`test_sixteen_rules`) на новое, переименуйте тест вместе с ним и увидите отказ теста. Проверка: `uv run pytest tests/unit/test_alerts.py -q` падает на этом одном тесте. Not proven: этот тест появился после обоих образцов (`78b3754`, 2026-11-21), поэтому ни один коммит не показывает рост числа вместе с правилом. Проверка на копии: добавьте правило с runbook, запустите тест, прочитайте отказ, затем поменяйте число.
3. Сначала напишите тест promtool в `observability/prometheus/alerts_test.yml`. Случаи, которые не должны срабатывать, ставьте перед случаем, который срабатывает; файл говорит это в первой строке (`observability/prometheus/alerts_test.yml:1` (`failure cases`)). Случай, который срабатывает, перечисляет `exp_labels` и `exp_annotations` ровно так, как они будут у правила, как в `observability/prometheus/alerts_test.yml:77` (`exp_labels`). Проверка: `make alerts-test` падает, потому что правила ещё нет.
4. Добавьте правило в `observability/prometheus/alerts.yml` после правила, с которым оно связано, и напишите комментарий, почему порог такой. Форма правила это `observability/prometheus/alerts.yml:37` (`SlotWalHeldIdle`). Тесты проверяют четыре вещи:
    - Аннотации это ровно `summary` и `runbook_url`, обе непустые (`tests/unit/test_alerts.py:58` (`test_annotations_have_summary_and_runbook_only`)).
    - Шаблон может содержать только `{{ $labels.<name> }}`, никогда `$value` (`tests/unit/test_alerts.py:65` (`test_templates_are_label_references_only`)).
    - `runbook_url` это путь от корня репозитория, который начинается с `docs/runbooks/`, и файл существует. Файл должен называть алерт, а путь должен стоять в таблице Runbooks в OPERATIONS (`tests/unit/test_alerts.py:73` (`test_runbook_exists_names_the_alert_and_is_listed`)).
    - Выражение не содержит имя проекта compose `lakehouse-` (`tests/unit/test_alerts.py:83` (`test_rule_expr_has_no_project_name`)); сопоставляйте по сервису, а не по имени контейнера с префиксом.

    Метка `severity` у существующих правил это `page` или `warn` (`observability/prometheus/alerts.yml:44` (`severity`)); второе выражение того же алерта несёт метку `cause` (`observability/prometheus/alerts.yml:56` (`cause`)). Правила выбора между ними нет ни в `OPERATIONS.md`, ни в `observability/README.md`: 5 из 16 правил несут `page` (`observability/prometheus/alerts.yml:14` (`page`)), 11 несут `warn`. Выбор согласуйте с владельцем платформы данных. Проверка: `make alerts-test`, который печатает `SUCCESS: <n> rules found` для файла правил ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)), а затем `SUCCESS` для случаев (Not proven: ни в одной публичной записи нет этой последней строки), и `uv run pytest tests/unit/test_alerts.py -q`, последняя строка `<n> passed in <t>s`.

5. Напишите runbook или добавьте алерт в существующий. Runbook это процедура для оператора: симптом, как его подтвердить, что делать, чего не делать, см. `docs/runbooks/slot-wal-growth.md:1` (`SlotWalHeldIdle`). Не копируйте в него правило или OPERATIONS. Его первая строка называет алерты, которые он обслуживает, а текст должен содержать имя алерта. Проверка: `uv run pytest tests/unit/test_alerts.py -q`. Новый файл это случай `78b3754`, который добавил `docs/runbooks/airflow-dag-failed.md`, `containers.md` и `dq-checks.md` вместе с тестом и строками Runbooks (раньше: `72bb8d2`, `freshness.md` и `slot-wal-growth.md`; `e66531b`, `disk-full.md`). Not proven: новое правило и новый файл runbook в одном изменении. Проверка на копии: создайте `docs/runbooks/<name>.md`, который называет алерт, направьте `runbook_url` на него, запустите тест и прочитайте отказ про таблицу Runbooks, пока шаг 6 не сделан.
6. Добавьте алерт в таблицу OPERATIONS (`OPERATIONS.md:704` (`Expression`)) с выражением, `for` и причиной порога, а runbook в таблицу Runbooks (`OPERATIONS.md:907` (`Runbook`)) с полным путём `docs/runbooks/<name>.md`. Если алерт присоединяется к существующему runbook, добавьте его имя в колонку `Alert` этой строки: тест проверяет только путь, поэтому таблица устаревает молча. Обновите число в `OPERATIONS.md:683` (`13 alerts`): правило с новым именем увеличивает оба числа (13 алертов в 16 правилах), второе выражение существующего алерта увеличивает только правила, а список имён с двумя выражениями в том же предложении меняется (`OPERATIONS.md:684` (`have two each`)). Проверка: `uv run pytest tests/unit/test_alerts.py -q`.
7. Сначала проверьте, не считает ли `dq_checks` величину уже. Задача `report` печатает строки `dq <name>=<value>` (`airflow/dags/dq_checks.py:436` (`quarantined_last_hour`)), но в Prometheus уходят не все (`OPERATIONS.md:570` (`except`)). Ряд, который документ оставляет неотправленным как решение владельца (`OPERATIONS.md:655` (`decision`)), начинают отправлять только с его согласия. Величину за окно считает SQL задачи, как `lakehouse_dq_lsn_repeats_last_hour` (`observability/README.md:35` (`lakehouse_dq_lsn_repeats_last_hour`)), а правило сравнивает последнее значение gauge с порогом. Ряды `dq_checks` приходят раз в 15 минут и исчезают через 45 минут (`OPERATIONS.md:652` (`TTL`)). Если алерт читает новую метрику, проверьте, что Prometheus её собирает: цели и ряды описаны в [OPERATIONS, Observability](../../../OPERATIONS.md#observability). Образец нового ряда из `dq_checks` это `c2d711c`: он добавил gauge `lakehouse_dq_gold_not_compared_runs` в `airflow/dags/dq_checks.py`, а сопоставление StatsD уже превращает каждое имя `lakehouse.dq.*` в ряд `lakehouse_dq_*` (`observability/statsd/mapping.yml:26` (`lakehouse.dq.*`)). Not proven: ряд от новой цели сбора. Проверка на копии: запросите метрику в интерфейсе Prometheus до того, как правило заработает.
8. Обновите места, которые приводят число правил. Найдите их командой `git grep -nE '16 (alert )?rules|13 (named )?alerts|16 правил|13 алертов|13 имён' -- README.md ARCHITECTURE.md OPERATIONS.md observability docs ':!docs/planning' handbook ':!*.svg'`, поставив в шаблон старое число; `docs/planning` хранит историю и в поиск не входит. Сегодня это `README.md:25` (`16 rules`), `ARCHITECTURE.md:54` (`EX`), `ARCHITECTURE.md:115` (`16 alert rules`), `observability/README.md:10` (`16 rules`), `observability/README.md:11` (`16 rules`), `docs/evidence.md:31` (`16 rules`), `docs/evidence.md:297` (`16 rules`), `docs/interview-notes.md:433` (`16 rules`), а на сайте `handbook/docs/diagrams/d01-context/model.d2:65` (`16 alert rules`), `handbook/docs/diagrams/d02-containers/model.d2:111` (`16 alert rules`), их файлы `facts.md` и `handbook/docs/architecture/quality.md:41` (`13 alerts`), `handbook/docs/operations/on-call.md:62` (`16 rules`) и `handbook/docs/operations/index.md:5` (`13 alerts`). Ещё два места шаблон не находит: `docs/img/architecture.svg` рисуется из `ARCHITECTURE.md` и пересобирается командой, названной в `ARCHITECTURE.md:65` (`architecture.svg`), а `handbook/tests/test_gen_reference.py:309` (`count_alert_rules`) проверяет число, поэтому новое правило роняет `./build.sh --check`, пока число там не изменено. Список это то, что поиск находит сегодня, полноту его ничто не гарантирует. Числа в `docs/evidence.md` несут дату и запуск: меняйте их только после того, как `make alerts-test` напечатал новое число, и оставляйте старое число в предложении, как это делает `docs/evidence.md:298` (`it was 15 rules`). Образец: `c2d711c` изменил `README.md`, `ARCHITECTURE.md` (две строки), `docs/evidence.md` и `OPERATIONS.md`. Тот же поиск находит и `handbook/docs/engineering/tests.md:19` (`16 rules`), файлы `facts.md` в `handbook/docs/diagrams/`, которые тоже приводят число. Проверка: после правок тот же `git grep` со старым числом находит только предложения с датой (`docs/evidence.md:298` (`16 rules found`), `docs/interview-notes.md:433` (`16 rules found`)) и строки этого руководства, а `./build.sh --check` в `handbook/` проходит. Not proven: часть сайта, ни один коммит не меняет число после появления сайта.
9. Запустите проверки: `make alerts-test`, `make check`. См. [Проверки](add-alert.md#checks).
10. Примените правила к работающему Prometheus. Каталог смонтирован в контейнер только на чтение, а правила перечитываются по сигналу, а не по изменению файла: `docker exec lakehouse-prometheus-1 kill -HUP 1`, никогда не `docker kill -s HUP` ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts), `docker/compose.yaml:616` (`SIGHUP`)). Это меняет работающий стенд; см. [Что пишет данные и кто согласует](add-alert.md#what-writes-data-and-who-approves). Проверка: правило загружено и здорово: `curl -s '127.0.0.1:9090/api/v1/rules?type=alert'` перечисляет имя алерта с `health` `ok`, а страница `/alerts` интерфейса Prometheus показывает его, и когда он не срабатывает. Конечная точка `/api/v1/alerts` перечисляет только активные алерты, поэтому загруженное правило, которое не срабатывает, в ней отсутствует. Not proven: ни один коммит не записывает перезагрузку нового правила. Проверка на копии: перезагрузите и прочитайте оба.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `make alerts-test` | `SUCCESS` от `promtool test rules`, после `SUCCESS: <n> rules found` от `promtool check rules` ([evidence](../../../docs/evidence.md#alerts-and-time-to-fire)). Цель: `Makefile:150` (`alerts-test`) | файл правил корректен, а случаи promtool в `alerts_test.yml` проходят; нужен Docker для закреплённого образа Prometheus, стек не нужен |
| `uv run pytest tests/unit/test_alerts.py -q` | `<n> passed in <t>s` | число, аннотации, шаблоны, runbook (существует, называет алерт, указан в таблице) и выражение каждого правила |
| `make check` | код выхода 0 | `make lint` и все unit-тесты. Цель: `Makefile:157` (`check`) |

`make alerts-test` это отдельная задача CI (`.github/workflows/ci.yml:103` (`alerts-test`)): ни `make check`, ни другая задача не запускает promtool, поэтому запускайте его сами перед коммитом. Тесты `tests/unit/test_alerts.py` читают файлы; правила они не выполняют.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Шаги с 1 по 9 меняют файлы, с одной оговоркой: каталог правил смонтирован в живой Prometheus (`docker/compose.yaml:618` (`observability/prometheus`)), поэтому перезапуск стенда до шага 10, после сна хоста или перезапуска Docker ([заметки по observability](../../../observability/README.md#notes)), загружает отредактированный файл, в том числе наполовину написанное правило. Правьте в ветке, которую не оставляете недоделанной. `make alerts-test` запускает `promtool` в контейнере с каталогом правил, смонтированным только на чтение (`Makefile:151` (`promtool`)); он ничего не пишет.
- Шаг 10 меняет работающий стенд: контейнер Prometheus начинает вычислять правило, которого у него не было. Данные он не пишет, но меняет то, о чём стенд сообщает, а неверное выражение может срабатывать при каждом вычислении или скрыть сбой. Перезагрузку утверждает владелец платформы данных.
- Перезагрузка это `kill -HUP 1` внутри контейнера, никогда не `docker kill -s HUP` (причина в заметках по observability, ссылка выше).
- Владелец платформы данных также утверждает порог или выражение, которое меняет момент, когда срабатывает page. Runbook, который велит оператору выполнить команду, пишущую в хранилище, удалить слот или перезапустить сервис, утверждает тот же владелец; это руководство таких шагов не добавляет.

## Откат { #rollback }

1. Сделайте `git revert` коммита, который менял `alerts.yml`, `alerts_test.yml`, runbook, две таблицы OPERATIONS, число в `tests/unit/test_alerts.py` и места из шага 8.
2. Снова перезагрузите Prometheus командой `docker exec lakehouse-prometheus-1 kill -HUP 1`, с утверждением выше.
3. При перезагрузке алерт пропадает из `/alerts`. Not proven: откат алерта нигде не записан. Проверка на копии.

## Разобранный пример { #worked-example }

`610694d` добавил два алерта, `SlotWalHeldIdle` и `SparkRestartLoop`, в правила и runbook, которые уже были. `git show --stat 610694d`:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `observability/prometheus/alerts.yml` | 23 строки: два правила с комментариями | 4 |
| `observability/prometheus/alerts_test.yml` | 157 новых строк: случаи для обоих правил | 3 |
| `docs/runbooks/slot-wal-growth.md` | 10 строк: симптом и первые шаги для нового алерта | 5 |
| `docs/runbooks/spark-stalled.md` | 9 строк | 5 |
| `OPERATIONS.md` | 32 строки: предложение с числом, две строки таблицы алертов и ограничения; таблица Runbooks не тронута | 6 |

`c2d711c` добавил `SilverGoldNotCompared`. `git show --stat c2d711c`: 21 строка в `alerts.yml`, 102 в `alerts_test.yml`, 13 в `OPERATIONS.md`, а также число в `README.md` (2 строки) и `docs/evidence.md` (6 строк), что доказывает шаг 8: число выросло с 14 до 15 правил с датой запуска. Коммит изменил и `airflow/dags/dq_checks.py` с `tests/unit/test_dags.py`, потому что алерт читает новый gauge, `lakehouse_dq_gold_not_compared_runs`, который DAG отправляет впервые (`git grep gold_not_compared c2d711c^` ничего не находит). Эта часть доказывает шаг 7 для ряда `dq_checks`, а сторона DAG относится к руководству [Добавить DAG или задачу](add-dag.md). `c2d711c` также изменил `ARCHITECTURE.md` (две строки), что доказывает это место шага 8.

Вместе они доказывают шаги 3, 4, 5, таблицу алертов и число из шага 6 и шаг 8 для правила, которое использует существующий runbook. Они не доказывают:

- `tests/unit/test_alerts.py` (шаг 2 и четыре проверки шага 4): файл добавлен позже, в `78b3754`. Оба образца появились раньше, поэтому правила про аннотации, шаблоны и таблицу runbook при их создании не соблюдались принудительно. Теперь их покрывает тест. Verified тестом, а не образцами.
- новый файл runbook (шаг 5) и новая строка таблицы Runbooks (шаг 6): эти два коммита правят существующий runbook и таблицу не трогают. `78b3754` (три новых файла runbook, строки Runbooks и `tests/unit/test_alerts.py`), `72bb8d2` и `e66531b` образцы для нового файла. Новое правило вместе с новым файлом runbook в одном изменении это `Not proven`.
- перезагрузку Prometheus (шаг 10) и откат: `Not proven`.
- места сайта из шага 8: ни один коммит не меняет число после появления сайта. `Not proven`.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код существует |
| Шаги 3, 4, 5 и четыре проверки `tests/unit/test_alerts.py` | Verified: их держат promtool и unit-тесты; образцы `610694d`, `c2d711c` и, для нового файла runbook, `78b3754` |
| Шаг 6 (таблица алертов, предложение с числом, путь Runbooks) и шаг 8 | Implemented: образцы `610694d` и `c2d711c`; тест держит только путь runbook (`tests/unit/test_alerts.py:73` (`test_runbook_exists_names_the_alert_and_is_listed`)), таблицу и числа в документах не держит |
| `make alerts-test` | Measured: `SUCCESS: 16 rules found`, 2026-11-06 ([evidence](../../../docs/evidence.md#alerts-and-time-to-fire)); для этого руководства не запускался |
| Шаг 2 (поток числа), новое правило с новым файлом runbook в одном изменении, места сайта из шага 8, новая цель сбора, шаг 10 и откат | Not proven: образца нет, проверка дана в шаге |

Руководство Implemented и Verified для нового правила, которое использует существующий runbook, и Not proven для перезагрузки живого Prometheus. Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
