# A3. Документы-источники истины против кода (аудит 08.12.2026)

Репо `marketplace-lakehouse`, ветка `study/handbook`, HEAD `ffdebbd`, дерево чистое на старте.
Только чтение: в репозиторий и стек ничего не записано; файлы аудитора лежат только в
`scratchpad/` (`work/links.py`, `work/protection.py`).
Отчёт записан по сделанному по слову оркестратора (лимит ходов), без новых проверок.

Файлы в main: `git diff main --stat` вне `handbook/` и `docs/planning` меняет только `.gitignore`,
`.pre-commit-config.yaml`, `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`. Значит, все документы зоны A3
одинаковы в main и в ветке: столбец «в main» везде «да», правка требует решения владельца о релизе.

## Известные находки: статус на текущем дереве

| ID | Статус | Где (file:line) |
|---|---|---|
| Б-1 | стоит | `airflow/README.md:10` «`report` logs repeats, no-ops, quarantine and freshness as metrics»; код: `airflow/dags/dq_checks.py:18` «Not exported: new quarantine rows», `dq_checks.py:436` счёт quarantine только `print`, в `gauges` (`dq_checks.py:437-441`) его нет. `OPERATIONS.md:566` и `:632` с кодом согласны. |
| Б-2 | стоит | `OPERATIONS.md:878-885` пути runbook в обратных кавычках, не ссылки; критерия `severity` нет: в зоне A3 слово встречается один раз, `OPERATIONS.md:687` «severity `warn`», при метках `page`/`warn` в `observability/prometheus/alerts.yml:14,28,44,55,...`. Тот же класс: пути в кавычках в `docs/runbooks/containers.md:43`, `dq-checks.md:63`, `freshness.md:29`, `airflow-dag-failed.md:28` (якоря при этом существуют, `docs/evidence.md:295`). |
| Б-4 | стоит частично | В файлах зоны A3 ложного утверждения нет, есть неполнота: `mart_seller_performance.sql:73` `count(*) as orders_count` по `seller_orders` без фильтра статуса, `:76` `canceled_orders`, `:88` делитель `cancellation_rate`; `_marts.yml:82-85` описывает `orders_count` без области статусов; определение «every status, canceled and unavailable included» есть в `dbt/models/docs.md:40-42`, но подключено только в `_exposures.yml:18`. Страница handbook вне зоны. |
| Б-8 | стоит (вне зоны по содержанию) | `handbook/docs/architecture/risks.md:31` и `handbook/docs/guides/query-gold.md:33-36` пересказывают `OPERATIONS.md` «Backup» и «Access control». |
| Ручной `make dbt-build` (HANDOFF) | стоит | `README.md:101-102` и `dbt/README.md:9-11` называют из писателей gold только `iceberg_maintenance`; `airflow/dags/iceberg_orphans.py:57` `**spark_job_kwargs(GOLD_WRITERS_POOL)` (задача `orphans_gold`). Тот же пробел в `docs/runbooks/dq-checks.md:129-131` («While neither `silver_upsert` nor `dbt_build` runs»): DAG обслуживания не названы вовсе. |
| Б-3 (попутно) | стоит | `DECISIONS.md:10,17,22,23,25`: ADR-002, 009, 014, 015, 017 есть только строкой индекса, разделов нет; на них ссылаются `README.md:56`, `dbt/README.md:15` (ссылка «ADR-009» ведёт в начало `DECISIONS.md`), `ARCHITECTURE.md:162`, `DECISIONS.md:166,371`. |

## Новые находки

Серьёзность по брифу: высокая (неверная команда или неверное представление о гарантиях и
данных), средняя, низкая.

| # | Серьёзность | Документ:строка | Что сказано | Что в коде и на стенде | Предложение правки | В main |
|---|---|---|---|---|---|---|
| A3-01 | высокая | `OPERATIONS.md:405-406`; также `DECISIONS.md:81-82` (ADR-005 b), `DECISIONS.md:541` (ADR-029) | «`scripts/lakekeeper/protect.sh` set `protected` on all 9 bronze and silver tables. Lakekeeper then answers a drop of any of them with 409»; ADR-005: «protection of every bronze and silver table» | Факт: в bronze и silver 10 таблиц (Trino `information_schema.tables`: bronze 1, silver 9, включая `orders_per_minute`). GET `.../protection` (скрипт `work/protection.py`): 9 таблиц `True`, `silver orders_per_minute False`. `protect.sh` берёт список таблиц на момент запуска; `scripts/bootstrap.sh` запускает его последним шагом, до того как профиль `stateful` создаст `orders_per_minute`. Вывод: на любом стенде, где поднимали `stateful`, эта таблица без защиты, и случайный `DROP` её не остановит. Окна за пределами 24 ч Kafka из неё не восстановить (`OPERATIONS.md:754-756`). | `OPERATIONS.md:405`: «`protect.sh` sets `protected` on every bronze and silver table that exists when it runs (9 after `make bootstrap`). `silver.orders_per_minute` appears only with profile `stateful`: run `protect.sh` once after its first start, or the table stays unprotected (it was, on 2026-12-08).» В ADR-005 b и ADR-029 то же уточнение. Запуск `protect.sh` на живом стенде это отдельное действие, нужно «ок» владельца. | да |
| A3-02 | средняя | `DECISIONS.md:33` (индекс ADR-025), `DECISIONS.md:417-425` (столбец «When»), `DECISIONS.md:441-442`, `ARCHITECTURE.md:174` | «7 days of snapshots in silver and gold ... orphans weekly»; в таблице `rewrite_position_delete_files`, `expire_snapshots`, сжатие bronze «daily»; «Time travel deeper than 7 days on silver and gold is gone by design»; Production gap: «Iceberg snapshots 7 days» | `iceberg_maintenance.py:42` `params={"expire_and_compact": False}`, `:9-12` «Only optimize runs by default»; `OPERATIONS.md:774-775` это и говорит. Стенд: `silver.orders` 23 снапшота, самый старый 2026-10-23 16:05 UTC; `gold.fct_orders` 29, самый старый 2026-10-23 (46 дней). `iceberg_orphans` на паузе (таблица `dag` в `postgres-meta`: `iceberg_orphans|t`), как и сказано в `README.md:135`. Документы противоречат друг другу и стенду. | Индекс: «Maintenance policy: 7 days of snapshots in silver and gold once the Spark steps run (only with `{"expire_and_compact": true}`), bronze never expired, orphans weekly when unpaused (paused)». В таблицу ADR-025 добавить «by param» к Spark-строкам; следствие: «after a run with `expire_and_compact`». `ARCHITECTURE.md:174`: «Iceberg snapshots until a manual expire run (policy 7 days, ADR-025)». | да |
| A3-03 | низкая | `README.md:26-27`, `README.md:127` | smoke: «last green run 2026-11-17»; CI: «last green run 44899782065» | `gh run list --workflow smoke.yml`: зелёные 47824474034 (2026-12-07), 46425330299 (2026-11-30), 45169934097 (2026-11-23); `gh run list --workflow ci`: зелёный 44911087611 (2026-11-21). | Убрать «last green» из README или заменить на ссылку на `actions/workflows/smoke.yml` без даты. | да |
| A3-04 | низкая | `README.md` (нет строки), `pyproject.toml:3` | README не называет версию и статус проекта | Тег `v1.0.1` (`b969e2f`, 2026-11-21) совпадает с `main`; `pyproject.toml:3` `version = "0.1.0"`. Сотрудник не узнает из README, что это релиз 1.0.1 и что проект закрыт с редкой поддержкой. | Строка под заголовком: «Release v1.0.1 (2026-11-21); maintained rarely, changes go through a new release.» Версию в `pyproject.toml` привести к тегу или пометить, что она не релизная. | да |
| A3-05 | низкая | `streaming/README.md:50-53` | «Settings `OPM_*` ...: source topic, target, checkpoint, watermark, trigger ..., starting offsets, shuffle partitions» | `streaming/spark_jobs/settings.py:39-47` настройки `starting offsets` нет; `orders_per_minute.py:145` `.option("startingOffsets", "earliest")` зашито. | Убрать «starting offsets» из списка или дописать «(fixed to `earliest`)». | да |
| A3-06 | низкая | `ARCHITECTURE.md:18`, `:70` | `oltp_replayer` | Такого имени в коде нет: пакет `replayer` в `oltp/`, контейнер `oltp-replayer` (`docker/compose.yaml:425`); `git grep oltp_replayer` находит только ARCHITECTURE и `docs/img/architecture.svg`. | «the replayer (`oltp/replayer`, `python -m replayer`)»; SVG перегенерировать командой из `ARCHITECTURE.md:63-66`. | да |
| A3-07 | низкая | `README.md:6` | «the public Olist dataset, about 96 000 orders» | В наборе 99 441 заказ (`wc -l data/raw/olist_orders_dataset.csv` = 99442 со строкой заголовка); в `shop.orders` сейчас 96 358, в `replay.orders` ждут 19 888. `DECISIONS.md:43` и `ARCHITECTURE.md:169` говорят «~100k». | «about 99 000 orders (about 96 000 replayed on the reference stand)». | да |
| A3-08 | низкая | `ARCHITECTURE.md:87` | ссылка `streaming/spark_jobs/silver_upsert.py:141-158` на порядок и guard | Окно сортировки `silver_upsert.py:140-144`, guard `:158`, текст MERGE `:160-167`. Диапазон сдвинут на строку и не накрывает сам MERGE. | `silver_upsert.py:140-167`. | да |
| A3-09 | низкая | `docs/runbooks/dq-checks.md:11` | «The stamp is sent by the last task `report`» | `dq_checks.py:476-483`: `report` идёт параллельно с остальными, не последним. Смысл абзаца (упавший `report` гасит метку) верен. | «The stamp is sent by the task `report`». | да |
| A3-10 | низкая | `OPERATIONS.md:816`, `README.md:124-125` | состав `lint-and-test` | `.github/workflows/ci.yml:55` `shellcheck`, шаг `test_reconcile_postgres.py` с `FAIL_ON_SKIP` в списках не названы. Не ложь, неполнота. | Дописать `shellcheck` и «reconcile queries against a Postgres service». | да |
| A3-11 | низкая | `OPERATIONS.md:89-93` | блок «First run»: `make secrets`, `make data`, `make bootstrap` | Нет шага выбора выборки: `.env.example:9` `REPLAY_DATA=raw`; README даёт `sed` (`README.md:79`), OPERATIONS только упоминает переменную в комментарии. | Вставить строку `sed -i 's/^REPLAY_DATA=.*/REPLAY_DATA=sample/' .env` из README. | да |
| A3-12 | низкая | `airflow/README.md:12` | «created paused» только у `iceberg_orphans` | `docker/airflow/airflow.env`: `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True`, на паузе создаётся каждый DAG (`OPERATIONS.md:556` это говорит). | Строка под таблицей: «Every DAG is created paused.» | да |
| A3-13 | низкая | `tests/README.md:10-26` | таблица «What lives where» | В `tests/unit` есть `test_alerts`, `test_docs_hygiene`, `test_no_history_in_code`, `test_offsets_check`, `test_spark_jvm`, которых в таблице нет. | Дописать строки или пометить таблицу как неполную. | да |
| A3-14 | низкая | `docs/failure-scenarios.md:47` | «since W4 Prometheus scrapes it» | История плана в публичном тексте («W4»). | «since Prometheus scrapes it». | да |
| A3-15 | низкая | `docs/supply-chain.md:44-45` | «the tags of ADR-004 (`RELEASE.2025-09-07...`, `RELEASE.2025-08-13...`)» | ADR-004 (`DECISIONS.md:64`) называет только релиз MinIO; тег `mc` есть только в `docker/compose.yaml:205` и Dockerfile. | «the pinned tags (ADR-004, ADR-026)». | да |

Итого новых: высокая 1, средняя 1, низкая 13. Плюс известные: Б-1 (средняя), Б-2 (средняя), Б-3,
Б-4, ручной `make dbt-build` (низкие), Б-8 (вне зоны).

## Уровень документов

Шкала 0-3; 3: точен и достаточен для сотрудника компании.

| Документ | Оценка | Почему |
|---|---|---|
| `README.md` | 2 | Команды Quick start, версии, порты, профили и память сходятся с Makefile и compose; устаревшие «last green», нет версии и статуса, оговорка о писателях gold неполна. |
| `ARCHITECTURE.md` | 2 | Поток, ключи MERGE, гарантии и модель ресурсов сходятся с кодом; «Iceberg snapshots 7 days» не так на стенде, мелкие имена и диапазон строк. |
| `OPERATIONS.md` | 2 | Из 30 сверенных утверждений неверно одно, но о защите таблиц; runbook без ссылок и без критерия severity. |
| `DECISIONS.md` | 2 | Ключевые следствия 25 ADR сходятся с кодом; 5 ADR без разделов, ADR-025 обещает ежедневное истечение и еженедельные orphans, которых нет. |
| `LICENSE.md` | 3 | Стандартный текст MIT. |
| `docs/failure-scenarios.md` | 2 | Параметры скриптов сходятся (`HOLD`, `KAFKA_DOWN`, `MODE`, длительности); текст исторический и тяжёлый для чтения, «W4». |
| `docs/supply-chain.md` | 3 | Правила закрепления и проверки совпадают с тестами и compose; одна неточная отсылка к ADR-004. |
| `docs/runbooks/*` (8) | 2 | Все 16 правил имеют `runbook_url` на существующий файл, команды существуют; пути без ссылок, нет критерия `page`/`warn`, в `dq-checks.md` не названы DAG обслуживания. |
| `airflow/README.md` | 2 | Таблица DAG верна, кроме Б-1 и «created paused». |
| `connect/README.md` | 3 | Сходится с `shop-connector.json` и `register.sh`. |
| `contracts/README.md` | 3 | Формат и типы сходятся с коннектором и тестами. |
| `data/README.md` | 3 | Верно. |
| `dbt/README.md` | 2 | Модели, тесты, свежесть верны; неполный список писателей gold, ссылка ADR-009 в никуда. |
| `observability/README.md` | 3 | Задания, серии, TTL, ссылки на строки кода сходятся. |
| `oltp/README.md` | 3 | Публикация, миграции, ручки сходятся. |
| `scripts/README.md` | 3 | Сходится со скриптами. |
| `streaming/README.md` | 2 | Верно, кроме несуществующей настройки `starting offsets`. |
| `tests/README.md` | 2 | Таблица неполна (5 файлов). |
| `dbt/models/docs.md`, yml моделей | 2 | Определения сходятся с SQL выборочно; `orders_count` продавца без области статусов (Б-4). |

## Проверено и чисто

- Quick start: `make secrets` (`Makefile:13`), `make bootstrap` (`Makefile:58`, шаги `scripts/bootstrap.sh`: start, ожидание 300 с, migrate, `connect/register.sh`, replay-load или пропуск, `verify.sh`, `protect.sh`), `make replay-burst SECONDS=60` (`Makefile:74`, `SPEED ?= 720`: 60 с x 720 = 12 виртуальных часов), `make verify` (`Makefile:62`), `make dbt-build` (`Makefile:208`), `make up PROFILE=bi`, `make data`, `make trino`; `.env.example:9` `REPLAY_DATA=raw`.
- Версии стека README против `docker/compose.yaml`, `streaming/Dockerfile:1,15`, `airflow/Dockerfile:3,14`, `docker/connect/Dockerfile:1`, `docker/superset/Dockerfile:7`, `uv.lock:331,419`: все совпадают.
- Порты и профили: таблицы README и `OPERATIONS.md:58-78` против compose и `docker ps` (19 контейнеров Up, имена `lakehouse-<service>-1`).
- Память: `OPERATIONS.md:25-30` пересчитаны из `deploy.limits` (core без реплеера 7680, trino 3584, orchestrate 2100, obs 1132, сумма 14496 MiB).
- Ссылки: `python3 -I work/links.py` по 27 документам зоны: `bad links: 0` (64 ссылки с якорем, включая все якоря `docs/evidence.md`); проверщик проверен на заведомо битом образце (2 из 2 пойманы). Якоря в обратных кавычках тоже существуют.
- Счёты: 16 правил и 13 алертов (`alerts.yml`, Prometheus `/api/v1/rules`: 16), 10 chaos-скриптов, 6 job CI (`ci.yml:18,78,103,115,133,160`), 13 графиков и 4 набора Superset, 71 строка сида, ADR-001...030 в индексе.
- `for`, `severity` и `runbook_url` всех правил: файл и живой Prometheus совпадают; таблица `OPERATIONS.md:673-688` совпадает.
- DAG: расписания, таймауты, ретраи, пулы `silver_upsert.py:30-38`, `dbt_build.py:15-27`, `dq_checks.py:71-76`, `iceberg_maintenance.py:36-42`, `iceberg_orphans.py:30-36` против `OPERATIONS.md:564-568`, `ARCHITECTURE.md:35,46-47`, `airflow/README.md`; паузы в БД Airflow совпадают с `OPERATIONS.md:772`.
- ARCHITECTURE: `slot.name shop_slot`, `topic.prefix oltp`, `snapshot.mode initial`, 3 партиции, триггер 20 с, порядок `_last_lsn desc nulls last, ts_ms, kafka_offset`, guard `(t._last_lsn is null or s._last_lsn > t._last_lsn)`, мягкие удаления, причины quarantine (`silver_upsert.py:117-121`), окно 1 мин и watermark 5 мин, Asset `lake.silver`, список моделей dbt, правила compose для сервисов (`compose.yaml:1-6` и каждый сервис).
- DECISIONS, по одному следствию: ADR-003 retention 24 ч или 2 GiB (`compose.yaml:102-103`, `register.sh`), ADR-006 `local[2]`, ADR-008 разбиение `(source_table, days(ingest_ts))` (`bronze_cdc_ingest.py:64`), ADR-010 merge-on-read и `months(...)` (`silver_upsert.py:35-41`), ADR-011 `PARALLELISM=2`, `SIMPLE_AUTH_MANAGER_ALL_ADMINS`, только у планировщика `group_add`, ADR-012 `schemas.enable=false`, ADR-013 имена метрик, ADR-016 охрана `make up` (`Makefile:40-42`), ADR-018 `replica identity full` (`001_schema.sql:98-104`), ADR-019 `signal.data.collection`, ADR-020 `decimal.handling.mode=double`, `time.precision.mode=connect`, ADR-021 shuffle 4, ADR-022 `source_sequence` после `lsn`, ADR-024 1792M и shuffle 2, ADR-025 отказы `maintenance.py:74-102`, ADR-027 `MCP_DEV_USERNAME`, `CHART_PLUGINS_EXPERIMENTAL`, `allow_dml: false`, ADR-028 `rules.json` и разница `lake`/`lake_ro` в одну строку, ADR-030 `delete+insert`, `on_schema_change='fail'`. Отменённые ADR-004, 005 (JDBC), 014, 017 помечены в индексе.
- Умолчания Debezium через context7: `skipped.operations` = `t`, `incremental.snapshot.chunk.size` = 1024 (`OPERATIONS.md:138`, `DECISIONS.md:258`).
- Runbooks: команды существуют (цели Makefile, функции `lib.sh` `bronze_offsets_report:226`, `reconcile:264`, `lsn_duplicates_since:296`, имена контейнеров, `scripts/verify.sh:43-50`); `airflow dags list-runs <dag_id>` позиционный в Airflow 3 (context7, release notes); `docker compose ps airflow-scheduler` из корня репо работает (проверено, проект берётся из `.env`).
- dbt: свежесть `_sources.yml:13-22` = `dbt/README.md:49-50`; `severity: warn` у `relationships_live` (`_staging.yml:20,54,...`); `name_scopes` в `docs.md` против `_core.yml:30-33` и `_marts.yml:36-39`.
- `SUPERSET_DATA_ANCHOR` 2026-07-01 при последнем заказе 2026-07-18; `docker exec lakehouse-superset-1 python /app/check.py` (файл смонтирован, `compose.yaml:778`).

## Не проверено

- `OPERATIONS.md:577` `airflow/assets/manager.py:354` в образе Airflow: exec в контейнер вне разрешённого. Команда: `docker compose --env-file .env -f docker/compose.yaml exec -T airflow-scheduler python -c "import airflow.assets.manager as m; print(m.__file__)"` и чтение строк 350-358.
- `README.md:154` и ADR-029: MinIO и Lakekeeper работают от root (`docker top` вне разрешённого).
- `README.md:74` «20 GB disk» против `docs/runbooks/disk-full.md:13` (образы 24.8 GB на 2026-10-30). Гипотеза: 20 GB мало для чистого клона со всеми профилями. Команда: `docker system df`.
- Содержание `docs/evidence.md` (по брифу), исторические числа `docs/failure-scenarios.md`.
- Каждое описание колонок dbt против SQL: сверены выборочно.
- `handbook/docs` (по брифу).

## Вне зоны, замечено

- В БД Airflow есть строка DAG `probe_echo` (на паузе), файла в `airflow/dags` нет.
- `lakehouse-postgres-exporter-1` `Exited (127)`, цель Prometheus `postgres-exporter` в `down` (известный Б-11): алерты слота сейчас не работают.
- Инструкций в данных (файлы, вывод) не встречено.

`git status --short` и `git diff --stat` в конце не перепроверены (стоп по слову оркестратора);
записей в репозиторий не было.
