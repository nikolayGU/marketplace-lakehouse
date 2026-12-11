# R6, часть C: проверка фактов страниц дежурного и инженерного раздела

Ветка `study/handbook`, страницы из индекса git (не закоммичены). Только чтение: репозиторий и стенд
не менялись, `.env` не читался, `./build.sh`, `make check`, `dbt build`, `make test-spark` не
запускались.

**Рекомендация: принять с замечаниями.** До коммита исправить находки 1-7 (правки текста, en и ru);
8-17 можно тем же коммитом или следующим.

## Оценки (0-3)

| Что | Оценка | Почему |
|---|---|---|
| Раздел operations | 2 (было 1) | Есть настоящая страница дежурного: 13 алертов сверены с `alerts.yml` без расхождений по имени, серьёзности, порогу и `for`; логи, дозаливка, запреты. Минус: первый шаг двух алертов не работает как написан (находка 1), `make cdc-snapshot` описан без записи в источник (2) |
| Инженерный раздел | 2 | Карта репозитория, соглашения и «Run one test» есть и в основном верны; команды pytest проходят. Минус: несуществующая папка `scripts/iceberg` (6), выдуманный шаблон ADR (7) |
| В1 «горит `SlotWalRetainedHigh`: что первым, чего не делать» | 2; 2 перехода (главная, Operations, On-call) или 1 через боковое меню | Первый шаг `make connector-status` верен; «не удалять слот» есть внизу страницы. Колонка «What it means» неполна (5), причина запрета дана без потери событий (13) |
| В2 «где логи упавшей задачи Airflow» | 2; 2 перехода | Строка «Airflow task»: интерфейс на 8090 и условие `AIRFLOW_API_SECRET_KEY`. Нет, где в интерфейсе искать лог; строка `AirflowDagFailed` помогает |
| В3 «как дозалить одну таблицу в silver» | 2; 2 перехода (или 3 через глоссарий) | Команда `make cdc-snapshot TABLES="shop.orders"` верна. Неверно, что пишется (2), неточно, какие ключи не меняются (3) |
| В4 «где контракты и какой документ их описывает» | 3; 2 перехода (главная, Engineering Reference, Repository map) | `contracts` и `contracts/README.md`, файл существует |
| В5 «как запустить один Spark-тест» | 2; 2 перехода (главная, Engineering Reference, Tests and checks, раздел «Run one test») | Дана форма для файла, не для одного теста; противоречие про JVM хоста (15) |

Собранный сайт `handbook/.cache/stage/en` соответствует исходникам: `diff` страницы `on-call.md` со
stage отличается только переписанными ссылками `repo/` (проверено командой
`diff <(sed 's#repo/#../../../#g' handbook/.cache/stage/en/operations/on-call.md) handbook/docs/operations/on-call.md`).
На главной (`handbook/docs/index.en.md:33-34`) новые страницы не названы (находка 16), но доступны
из боковой навигации (`handbook/zensical.en.toml`, строки `operations/on-call.md`,
`engineering/repo-map.md`, `engineering/conventions.md` в diff).

## Находки

| № | Серьёзность | Файл:строка | Что сказано | Что в коде | Правка en / ru |
|---|---|---|---|---|---|
| 1 | высокая | `handbook/docs/operations/on-call.md:22`, `:23`; `on-call.ru.md:22`, `:23` | Первый шаг `FreshnessAbove15m` и `DqChecksStale`: «Is `silver_upsert` unpaused and the scheduler up: `docker compose ps airflow-scheduler`» | Из корня репозитория команда падает: `docker compose config -q` в корне выводит `no configuration file provided: not found`; файл лежит в `docker/compose.yaml`, `Makefile:2` (`COMPOSE := docker compose --env-file .env -f docker/compose.yaml`). `ps` к тому же не показывает паузу DAG. Тот же дефект в источнике: `docs/runbooks/freshness.md:10`, `docs/runbooks/dq-checks.md:15` (вне справочника; правило «одна ошибка дважды»: чинить и там) | en: «Is `silver_upsert` unpaused (Airflow UI, `http://127.0.0.1:8090`) and the scheduler up: `make status`»; для `dq_checks` так же. ru: «Снят ли `silver_upsert` с паузы (интерфейс Airflow, `http://127.0.0.1:8090`) и работает ли планировщик: `make status`»; для `dq_checks` так же |
| 2 | средняя | `on-call.md:56` (колонка Writes), `on-call.ru.md:56`; `handbook/docs/start/glossary.en.md:94`, `glossary.md:94` | `make cdc-snapshot` пишет «Kafka topics, then bronze and silver» | `connect/snapshot.sh:28-30`: `insert into :table (id, type, data) values (...)` в `postgres-oltp`; `DECISIONS.md:270-271`: «every snapshot writes a pair of watermark rows per chunk there, which nothing cleans up yet»; `handbook/docs/guides/change-process.md:83` относит `make cdc-snapshot` к «Writes to the source» | en: «The source database (a signal row in `cdc.debezium_signal` and watermark rows per chunk, ADR-019), then the Kafka topics, bronze and, at the next `silver_upsert` run, silver». ru: «База-источник (строка сигнала в `cdc.debezium_signal` и строки watermark на каждый чанк, ADR-019), затем топики Kafka, bronze и, при следующем запуске `silver_upsert`, silver» |
| 3 | средняя | `on-call.md:56`, `on-call.ru.md:56`; `glossary.en.md:94`, `glossary.md:94` | «A key already in silver is not changed by a snapshot» / «не меняет ключ, уже лежащий в silver» | `DECISIONS.md:263-265`: «a target row with a null `_last_lsn` is replaced by any later event. The limit: once silver holds a streamed LSN for a key, no snapshot read can change that row again». Ключ из начального снимка (null LSN) снимок заменяет | en: «A key that silver already holds with a streamed LSN is not changed by a snapshot: it catches up with its next streamed change (`OPERATIONS.md:245-246`, ADR-019)». ru: «Ключ, который silver уже держит с потоковым LSN, снимок не меняет: он догоняется следующим потоковым изменением (`OPERATIONS.md:245-246`, ADR-019)». В глоссарии: «does not change a key silver holds with a streamed LSN» / «не меняет ключ, который silver держит с потоковым LSN» |
| 4 | средняя | `on-call.md:47`, `on-call.ru.md:47` | «Not proven: that every service uses it» (ротация `json-file`) | Доказуемо чтением: 27 сервисов, 22 через `<<: *common` (`docker/compose.yaml:18-20`, `logging: *logging`), 5 одноразовых напрямую `logging: *logging` (`docker/compose.yaml:219`, `:240`, `:295`, `:418`, `:817`); переопределений `logging:` нет (`grep -n 'logging:' docker/compose.yaml`: строки 20, 219, 240, 295, 418, 817). Правило записано в `docker/compose.yaml:1` («every service has profiles and log rotation»). Тест на это не найден (`grep -rln -iE "rotation\|'logging'" tests/unit/` пусто) | en: «`json-file`, 20 MB, 3 files (`docker/compose.yaml:12-16`), on every service: through `x-common` (`docker/compose.yaml:20`) or directly on the five one-shot jobs. No test checks it». ru: «`json-file`, 20 MB, 3 файла (`docker/compose.yaml:12-16`), у каждого сервиса: через `x-common` (`docker/compose.yaml:20`) или напрямую у пяти одноразовых задач. Тест этого не проверяет» |
| 5 | средняя | `on-call.md:18`, `on-call.ru.md:18` | `SlotWalRetainedHigh`: «The slot holds WAL that nobody reads, so the VM disk fills» | Две ветви: `observability/prometheus/alerts.yml:23-25`; `docs/runbooks/slot-wal-growth.md:12-13`: «above 64 MiB with `lakehouse_slot_active` 0 (nobody reads the slot), or above 512 MiB with the slot active (a reader that cannot keep up)». Дежурный при активном слоте ищет мёртвый коннектор | en: «Nobody reads the slot, or the reader cannot keep up; Postgres keeps the WAL and the VM disk fills». ru: «Слот никто не читает, или читатель не успевает; Postgres держит WAL, и диск VM заполняется» |
| 6 | средняя | `handbook/docs/engineering/repo-map.md:39`, `repo-map.ru.md:39` | `scripts/iceberg`, «Iceberg helpers» | Папки нет: `git ls-files scripts \| cut -d/ -f2 \| sort -u` даёт `chaos`, `demo`, `lakekeeper`, `obs` и файлы, `iceberg` нет. `scripts/README.md:29`: «`make iceberg-demo` is not a script here: it runs `streaming/spark_jobs/iceberg_demo.py`» | en: «`scripts/lakekeeper`, `scripts/obs`, `scripts/demo` \| catalog bootstrap and table protection, the dashboard check, the watermark demo». ru: «`scripts/lakekeeper`, `scripts/obs`, `scripts/demo` \| настройка каталога и защита таблиц, проверка дашбордов, демо watermark» |
| 7 | средняя | `handbook/docs/engineering/conventions.md:55`, `conventions.ru.md:55` | «A record has five parts: Status, Context, Decision, Alternatives, Consequences» | Так устроена только ADR-026 (`DECISIONS.md:447-468`). Подсчёт: `grep -c '^## ADR-' DECISIONS.md` = 25, `^Status` = 1, `^Context` = 22, `^Consequences` = 18, `^Alternatives` = 7. Статус остальных в таблице вверху (`DECISIONS.md:27`: «\| ADR-019 \| ... \| accepted \|»). Правило о пяти частях нигде не записано | en: «The newest record, ADR-026, has five parts: Status, Context, Decision, Alternatives, Consequences (lines as now). Older records are shorter: of 25, 22 have Context and 7 have Alternatives; the status is in the table at the top. No file states a required template: Not proven as a rule». ru: «Самая новая запись, ADR-026, состоит из пяти частей: Status, Context, Decision, Alternatives, Consequences (строки как сейчас). Старые короче: из 25 записей Context есть у 22, Alternatives у 7; статус стоит в таблице вверху. Обязательный шаблон нигде не записан: как правило Not proven» |
| 8 | низкая | `conventions.md:43`, `conventions.ru.md:43` | «no public file states it as a rule» | Формат записан в отслеживаемом `AGENTS.md:46`: «коммит `<область>: <что сделано>`» (`git ls-files` выводит `AGENTS.md`). Ссылаться на файл агента публичной странице нельзя (W6-D15), поэтому лучше убрать утверждение | en: «The format is observed in the history. No hook or test enforces it. Not proven as a rule». ru: «Формат взят из истории. Ни хук, ни тест его не проверяют. Как правило: Not proven» |
| 9 | низкая | `conventions.md:59`, `conventions.ru.md:59` | «Every image in compose and every `FROM` is `name:tag@sha256:<digest>`» | `docker/compose.yaml:7-10`: «every one taken from a registry is name:tag@sha256... The lakehouse/* images are built from this repo, carry no digest and have pull_policy: never» | en: «Every image compose takes from a registry and every base image in a `FROM` is `name:tag@sha256:<digest>`; the `lakehouse/*` images are built here and carry no digest (`docker/compose.yaml:9`)». ru: «Каждый образ, который compose берёт из реестра, и каждый базовый образ в `FROM` имеет вид `name:tag@sha256:<digest>`; образы `lakehouse/*` собираются здесь и без digest (`docker/compose.yaml:9`)». Не проверено: все ли `FROM` удовлетворяют, команда `grep -n '^FROM' $(git ls-files '*Dockerfile')` |
| 10 | низкая | `conventions.md:30`, `conventions.ru.md:30` | «There is no hook for the commit message, mypy, sqlfluff or tests. They run in `make check` and in CI» | Сообщение коммита не проверяют ни `make check` (`Makefile:157-158`), ни `ci.yml` | en: «There is no hook for mypy, sqlfluff or tests: they run in `make check` and in CI. Nothing checks the commit message». ru: «Хука на mypy, sqlfluff и тесты нет: они идут в `make check` и в CI. Сообщение коммита не проверяет ничто» |
| 11 | низкая | `conventions.md:47`, `conventions.ru.md:47` | «Code, comments, commit messages and the top-level documents are in English» без `file:line`, хотя страница обещает источник у каждого правила (`conventions.md:3`) | `AGENTS.md`, `CLAUDE.md` в корне написаны по-русски (`git ls-files` их выводит) | en: «Code, comments, commit messages and the public top-level documents (README, ARCHITECTURE, OPERATIONS, DECISIONS) are in English; observed, not stated in a public file». ru: «Код, комментарии, сообщения коммитов и публичные документы верхнего уровня (README, ARCHITECTURE, OPERATIONS, DECISIONS) написаны по-английски; это наблюдение, публичный файл такого правила не называет» |
| 12 | низкая | `on-call.md:58`; `on-call.ru.md:58` | en: «A quarantined delete needs a hand fix (`OPERATIONS.md:244`)»; ru: «Удаление из карантина правят руками» | Текст на `OPERATIONS.md:247`: «a quarantined delete needs a hand fix the owner approves». В ru смысл другой: «удаление из карантина» это вынуть событие из карантина | en: «A quarantined delete needs a hand fix that the owner of the data platform approves (`OPERATIONS.md:247`)». ru: «Событие удаления, попавшее в карантин, правят руками с согласия владельца платформы данных (`OPERATIONS.md:247`)» |
| 13 | низкая | `on-call.md:62-69`, `on-call.ru.md:62-69` | Ссылка на «OPERATIONS, Maintenance» для `make nuke`, томов, bucket; список запретов | Maintenance (`OPERATIONS.md:767-807`) называет только `expire_snapshots`, `remove_orphan_files` и разморозку DAG обслуживания; `make nuke` на `OPERATIONS.md:140`. Пропущено: смена retention Kafka (`docs/runbooks/disk-full.md:28`), пауза DAG (`change-process.md:82`: «pausing a DAG»), разморозка `iceberg_orphans` (`OPERATIONS.md:769-776`). У слота не сказано главное для В1: `docs/runbooks/slot-wal-growth.md:31-32` «A new slot starts from the current LSN and the events in between are gone» | en: в первом пункте заменить «[OPERATIONS, Maintenance]» на «`OPERATIONS.md:140` (`nuke`), [OPERATIONS, Maintenance]»; во второй пункт: «...forces a new initial snapshot, and the events in between are gone ([slot-wal-growth](...), step 5)»; добавить «- Changing Kafka retention ([disk-full](...), step 4).» и «- Pausing or unpausing a DAG, `iceberg_orphans` included ([change process](...))». ru: «`OPERATIONS.md:140` (`nuke`), [OPERATIONS, Maintenance]»; «...вынуждает новый начальный снимок, а события между ними пропадают ([slot-wal-growth](...), шаг 5)»; «- Смена retention Kafka ([disk-full](...), шаг 4).»; «- Пауза или снятие с паузы DAG, включая `iceberg_orphans` ([процесс изменения](...))». Гипотеза: пункт про паузу DAG спорит с runbook, где дежурный сам снимает паузу (`docs/runbooks/dq-checks.md:20`); решение за владельцем |
| 14 | низкая | `handbook/docs/start/first-run.en.md:11`, `first-run.md:11` | «by the Compose release notes it is 2.20, Not proven, and the Compose documentation does not state it» | Справочник Compose (`docs.docker.com/reference/compose-file/workload-spec/#depends_on`, получено WebFetch 2026-12-08): «`required`: When set to `false` Compose only warns you when the dependency service isn't started or available. If it's not defined the default value of `required` is `true`.» Версии там нет. Примечания к выпуску v2.20.0 в найденном фрагменте говорят о `docker compose wait`, не о `depends_on`; сторонний блог называет v2.20.2 (не проверено). Подтвердить 2.20 не удалось. Версия стенда верна: `docker compose version` выводит `Docker Compose version v5.5.1`; `docker/compose.yaml:359` это `required: false` | en: «The minimum version is not checked: the Compose reference describes `required` without a version (https://docs.docker.com/reference/compose-file/workload-spec/#depends_on). Not proven». ru: «Минимальная версия не проверена: справочник Compose описывает `required` без версии (https://docs.docker.com/reference/compose-file/workload-spec/#depends_on). Not proven» |
| 15 | низкая | `handbook/docs/engineering/tests.md:61`, `tests.ru.md:61` | «Spark runs only in the image `lakehouse/spark:dev`, because the host has no JVM; `SPARK_TESTS` takes file names» | `Makefile:154` «Spark ones skip on a host without Java 17» и сама страница (`tests.md:65`): с Java 17 они идут на хосте. `Makefile:171` передаёт `$(SPARK_TESTS)` в pytest как есть, из `tests/unit`. Гипотеза, не проверено: `make test-spark SPARK_TESTS=test_silver_upsert.py::test_replaying_a_batch_changes_nothing` запустит один тест | en: «`make test-spark` runs them in the image `lakehouse/spark:dev`, for a host without Java 17; `SPARK_TESTS` is passed to pytest as is (`Makefile:171`), so it takes file names; a `file::test` id is Not proven». ru: «`make test-spark` запускает их в образе `lakehouse/spark:dev`, для хоста без Java 17; `SPARK_TESTS` уходит в pytest как есть (`Makefile:171`), поэтому принимает имена файлов; форма `file::test`: Not proven» |
| 16 | низкая | `handbook/docs/index.en.md:33-34`, `index.md:33-34` | Operations: «profiles, ports, alerts, runbooks»; Engineering: «DAGs, make commands, ports, tests» | Новые страницы на главной не названы; дежурный с главной не видит слова on-call | en: «profiles, ports, alerts, runbooks, on-call page» и «repository map, conventions, DAGs, make commands, ports, tests». ru: «профили, порты, алерты, runbooks, страница дежурного» и «карта репозитория, соглашения, DAG, команды make, порты, тесты» |
| 17 | низкая | `conventions.ru.md:51`, `:55`, `:67`, `:81`; `repo-map.ru.md:59` | Руководство названо «Порядок изменений» | Заголовок `handbook/docs/guides/change-process.ru.md:1`: «Процесс изменения»; так же в `on-call.ru.md:52`, `:62` | ru: «Процесс изменения» во всех пяти местах. en без правки |
| 18 | низкая | `on-call.md:19`, `on-call.ru.md:19` | `SlotWalHeldIdle`: «slot active, over 64 MiB for a whole hour, at most 512 MiB» | Ещё условие: не меньше 200 отсчётов за час (`alerts.yml:40`) | en: «...at most 512 MiB, at least 200 samples in the hour, no `for`». ru: «...не больше 512 MiB, не меньше 200 отсчётов за час, без `for`» |

## Проверено и чисто

- Таблица 13 алертов (`on-call.md:17-29`) против `observability/prometheus/alerts.yml:10-223`: имена,
  серьёзность, пороги (64 и 512 MiB, 300 с, 2 запуска за 10 минут, 900 с, 1800 с, 20 минут и 70
  отсчётов, 24 и 2 запуска, `up == 0` кроме `spark-orders-per-minute`, 30 и 15 минут), `for`
  (1m, 5m, 1m/5m, нет/15m, нет/15m, 2m, остальные без `for`), оба правила у `SparkNoBatch5m`,
  `FreshnessAbove15m`, `DqChecksStale`. Расхождений, кроме находок 5 и 18, нет.
- Ссылки на runbook совпадают с `runbook_url` каждого правила (`alerts.yml:17`, `:31`, `:47`, `:59`,
  `:69`, `:84`, `:96`, `:108`, `:121`, `:130`, `:147`, `:164`, `:178`, `:189`, `:208`, `:223`).
- Первые шаги совпадают с runbook и только читают: `make connector-status` это ровно команда шага 1
  `connector-failed.md:7` (`Makefile:118-119`: `curl -s http://127.0.0.1:8083/connectors/shop-connector/status | python3 -m json.tool`);
  `slot-wal-growth.md:17`; шаг 3 через `make psql` с `select`; `spark-stalled.md:12`, `:15-17`;
  `connector-failed.md:33` (шаг 7); `dq-checks.md:32` и `make replay-status` только читает
  (`oltp/replayer/__main__.py:23`: «Read-only: never creates the replay schema»); `dq-checks.md:52`;
  `containers.md:39-40`, `:13`; `airflow-dag-failed.md:10-12`. Исключение: находка 1.
- Severity: 16 правил, 5 `page`, 11 `warn`, состав пяти `page` верен; `alerts.yml:14`, `:44` это
  строки `severity`. Отсутствие критерия деления подтверждено (`grep -n -iE 'severity' DECISIONS.md OPERATIONS.md` даёт только строку 687 таблицы; акт `docs/planning/23-handbook/acceptance-report.md:151-152`, Б-2).
- `OPERATIONS.md:659-662`: «13 alerts in 16 rules», «Firing alerts» panel; ADR-023 и «No Alertmanager» (`alerts.yml:2`).
- Логи: `Makefile:51-52` (`logs -f --tail=200`), `OPERATIONS.md:63`, `:67`, `:71`, `:73`, `:533`,
  `:836`; порты 4041 и 4042 есть в `OPERATIONS.md:68`, `:70`; `docker/compose.yaml:15-16`; `smoke-logs`
  и `--tail=200` в `.github/workflows/smoke.yml:69`, `:73`.
- `catchup=False` у всех пяти DAG: `airflow/dags/silver_upsert.py:32`, `dbt_build.py:17`,
  `dq_checks.py:73`, `iceberg_maintenance.py:38`, `iceberg_orphans.py:32`; других DAG нет.
- `connect/snapshot.sh:3-4` (аргументы, «slot and offsets stay put»), `OPERATIONS.md:204-206`,
  ADR-019; `make dbt-build` без `--full-refresh` (`Makefile:208-209`).
- Запреты: `make replay-reset` существует (`Makefile:31`), `OPERATIONS.md:409` про снятие защиты,
  `connector-failed.md:28-29`, `disk-full.md:25-30`, `change-process.md:82-85`.
- Карта репозитория: все 11 README существуют (проверено `test -f`); список верхнего уровня совпадает
  с `git ls-files | cut -d/ -f1 | sort -u`; `docker/*` папки, `scripts/chaos` (11 сценариев и
  `lib.sh`), `tests/unit`, `tests/fixtures`, восемь runbook, четыре файла `docs/*.md`,
  `handbook/docs|tools|tests`, `contracts/silver/<table>.json` (7 файлов), `dbt/tests/_tests.yml`,
  `docker/superset/dashboards`, `guides/query-gold.md`, `make-commands.md`, `ports-profiles.md`.
  `data/README.md:3-4`: полный набор в `raw/` (gitignored), выборка 2 000 заказов.
- Соглашения: `Makefile:16`, `:138-146`, `:154`, `:157`; `pyproject.toml:30`, `:48`, `:58-63`;
  `.yamllint:4`; `.sqlfluff:2`, `:4`; `.pre-commit-config.yaml:10-33` (лимит 1024 KB, `--fix`);
  `.github/workflows/ci.yml:74`; `README.md:78`; `contracts/README.md:3`; `tests/unit/test_pinning.py:194-202`
  (actions на commit SHA с версией в комментарии); тесты `handbook/tests/test_translations.py`,
  `test_public_rules.py` существуют. Частоты областей коммитов подтверждены: docs 86, infra 29,
  handbook 19, lake 17, orchestrate 11, obs 8, ci 7, stream 6 (и cdc 6); четыре примера есть в
  `git log --oneline -20`.
- «Run one test»: `uv run pytest tests/unit/test_dags.py::test_secrets_go_to_private_environment_only -q`
  выводит `1 passed in 0.24s`; `uv run pytest tests/unit/test_dags.py -q` выводит `186 passed in 0.62s`.
  `Makefile:160` (список `SPARK_TESTS`), `:167` (`test-spark`), `:205` (`dbt-parse`), `pyproject.toml:71`
  (`pythonpath`), якорь `tests/README.md#skips-on-a-host` (`## Skips on a host`, строка 28) верны.
- Глоссарий, маршруты, индексы: якорь `#reload-data-backfill` есть в обеих версиях `on-call`
  (`on-call.ru.md:50`); `#status-labels` есть (`handbook/docs/architecture/index.ru.md:18`);
  `../reference/alerts.md` существует; `guides/index.md:20-21` содержит G9 и G10; нумерация
  маршрутов 13-15 и 14 продолжает списки. Термин «backfill» в целом верен для платформы
  (нет дозаливки по датам, два пути, согласование), кроме находок 2 и 3.
- Русские версии: смысл совпадает с английским во всех разделах `on-call` (кроме находки 12),
  в `repo-map`, `conventions`, `tests`, индексах; термины по глоссарию («читатель» слота как в
  `glossary.md:16`, «снимок», «дозаливка»); канцелярита не нашёл. Мелкая калька в
  `conventions.ru.md:19` «записывает, что это дерево прошло их» (лучше «отмечает, что дерево их
  прошло»), не вынесена в находки.
- Инструкций, адресованных аудитору, в прочитанных файлах, выводе и вебе не встретилось.

## Не проверено

- Что форма `make test-spark SPARK_TESTS=test_silver_upsert.py::<test>` работает: запуск запрещён
  брифом; команда `make test-spark SPARK_TESTS=test_silver_upsert.py::test_replaying_a_batch_changes_nothing`.
- Минимальная версия Compose для `depends_on.required`: полный changelog не прочитан; команда
  `gh release view v2.20.0 -R docker/compose` и `gh release view v2.20.2 -R docker/compose`.
- Все ли `FROM` закреплены digest (находка 9): `grep -n '^FROM' $(git ls-files '*Dockerfile')`.
- Показывает ли `airflow dags list` паузу в этой версии Airflow (альтернатива интерфейсу в находке 1):
  `docker compose --env-file .env -f docker/compose.yaml exec -T airflow-scheduler airflow dags list`
  (читает, но стенд не трогался по брифу).
- Живая проверка первых шагов на стенде (GET и `select` бриф не требовал).

## Состояние дерева

Аудитор ничего не менял. Индекс как на старте: 48 файлов, `git diff --cached --stat` последняя
строка `48 files changed, 1166 insertions(+), 86 deletions(-)`; `git status --short` перечисляет
только файлы `handbook/` со статусами `A` и `M` (список в брифе), неотслеживаемых и
неиндексированных правок нет.
