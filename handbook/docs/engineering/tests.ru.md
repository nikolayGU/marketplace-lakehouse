# Тесты и проверки { #tests-and-checks }

Справочная таблица проверок проекта: команда, где запускается, пишет ли данные и состояние подтверждения. Читатель: инженеры, которые выбирают, какую проверку запустить.

Что ловит каждый слой и зачем их несколько, описано в главе [Качество](../architecture/quality.md) (глава 10); эта страница этого не повторяет. Все команды перечислены в [Команды make](make-commands.md).

## Проверки одним взглядом { #checks-at-a-glance }

«Пишет данные?» показывает, меняет ли проверка что-нибудь в стенде (Postgres, Kafka, таблицы Iceberg, состояние Airflow). Локальные файлы-отметки не считаются.

| Проверка | Состояние | Команда | Что проверяет | Где запускается | Пишет данные? |
|---|---|---|---|---|---|
| Lint | Verified | `make lint` | `ruff`, `mypy`, `yamllint`, `sqlfluff`, `bash -n`, `shellcheck`, `docker compose config -q` ([`Makefile`](../../../Makefile)) | локально; задача CI `lint-and-test` | нет |
| Unit-тесты | Verified | `make test` | `pytest tests/unit` ([tests/README.md](../../../tests/README.md)) | локально; задача CI `lint-and-test` | нет |
| Make check | Verified | `make check` | `make lint` и `make test` на одном дереве; пишет локальную отметку ([`Makefile`](../../../Makefile)) | только локально | нет |
| Тесты Spark | Verified | `make test-spark` | unit-тесты Spark в образе Spark; пропуск роняет запуск ([tests/README.md](../../../tests/README.md#skips-on-a-host)) | локально (Docker); задача CI `spark-tests` | нет |
| SQL сверки на тестовой базе | Verified | `pytest tests/unit/test_reconcile_postgres.py` | SQL сверки на одноразовой базе Postgres | шаг CI в `lint-and-test` с `RECONCILE_TEST_DSN`; локально пропускается, если переменная не задана. Никогда не указывайте в этой переменной Postgres стенда: тест создаёт и принудительно удаляет собственную базу ([`ci.yml`](../../../.github/workflows/ci.yml), [tests/README.md](../../../tests/README.md#skips-on-a-host)) | только своя тестовая база |
| Проверка DAG | Verified | `make dags-check` | файлы DAG импортируются офлайн в образе Airflow; таймауты и повторы; принудительное удаление контейнера; каждая задача обслуживания, кроме `optimize`, ждёт переключатель ([`Makefile`](../../../Makefile)) | локально (Docker); задача CI `airflow-image` | нет |
| Правила алертов | Verified by promtool, 2026-11-06; срабатывание вживую 7 из 16 правил Measured, 2026-10-23 и 2026-10-29 ([evidence, Alerts](../../../docs/evidence.md#alerts-and-time-to-fire)) | `make alerts-test` | проверка и тест `promtool` для `observability/prometheus/alerts_test.yml` | локально (Docker); задача CI `alerts-test` | нет |
| Разбор dbt | Verified | `make dbt-parse` | проект dbt разбирается без хранилища (`--target ci`) | локально; задача CI `lint-and-test` | нет |
| Хуки pre-commit | Implemented | `make hooks` ставит их | гигиена файлов, `ruff`, `yamllint`, `gitleaks` при каждом коммите ([`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml)) | локально, при `git commit` | нет |
| Verify | Measured, 2026-10-29 19:16 UTC ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make verify` | bronze догнал Kafka, ни один offset не взят дважды, нет дыр между первым и последним взятым offset по партиции (начало партиции не проверяется), все семь таблиц в bronze, затем `reconcile` | локально, нужен стенд | да: запускает одно слияние silver |
| Verify, быстрый | Measured, 2026-10-30 16:37 UTC ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make verify-fast` | то же без слияния | локально, нужен стенд | нет |
| Reconcile | Measured, 2026-10-29 для строк, ключей и сумм, 2026-10-30 для значений колонок ([evidence](../../../docs/evidence.md#reconciliation-source-against-silver)) | `make reconcile` | Postgres против живого silver, 7 таблиц: по числу строк, ключам, суммам decimal и отпечатку строки ([`scripts/chaos/lib.sh`](../../../scripts/chaos/lib.sh), [`scripts/reconcile_sql.py`](../../../scripts/reconcile_sql.py)) | локально, нужен стенд; внутри `verify` и некоторых chaos-скриптов | нет |
| Тесты dbt | Measured, 2026-11-20 ([evidence, Status](../../../docs/evidence.md#status)) | `make dbt-build` | generic и singular тесты gold ([dbt/README.md](../../../dbt/README.md)); результаты в следующем разделе | локально, нужен Trino; DAG Airflow `dbt_build` | да: строит `lake.gold` |
| `dq_checks` | Measured, 2026-10-29 ([evidence, First live run](../../../docs/evidence.md#first-live-run-2026-10-29)) | DAG `dq_checks` | периодическое сравнение источника, silver и gold ([`airflow/dags/dq_checks.py`](../../../airflow/dags/dq_checks.py), [runbook](../../../docs/runbooks/dq-checks.md)) | Airflow, каждые 15 минут | читает озеро и Postgres, шлёт метрики, таблиц не пишет; хранит счётчики прогонов и позицию CDC как Variable Airflow в `postgres-meta` |
| Smoke с чистого клона | Measured, зелёный 2026-10-29, последний прогон 2026-12-21 (прежняя версия, один круг) ([evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)) | workflow `smoke.yml` | `make bootstrap`, два круга реплея и `make verify`, снова `make bootstrap` на закоммиченной выборке ([`smoke.yml`](../../../.github/workflows/smoke.yml)) | CI, вручную и раз в неделю | да, на одноразовом раннере |

Полные формулировки самых длинных ячеек колонки «Что проверяет»:

- Unit-тесты: `pytest tests/unit` ([tests/README.md](../../../tests/README.md)). На хосте без Java 17 тесты Spark пропускаются, а тесты Iceberg для слияния MERGE в silver идут только в `make test-spark` ([пропуски](../../../tests/README.md#skips-on-a-host))
- Verify: bronze догнал Kafka, ни один offset не взят дважды, нет дыр между первым и последним взятым offset по партиции (начало партиции не проверяется), все семь таблиц в bronze, затем `reconcile`; заканчивается `verify ok` ([`scripts/verify.sh`](../../../scripts/verify.sh))

## Результаты тестов dbt { #dbt-test-outcomes }

Не каждый singular-тест сначала даёт предупреждение ([`dbt/tests/_tests.yml`](../../../dbt/tests/_tests.yml)):

- Четыре теста аномалий источника дают предупреждение при числе строк больше 0 и падают выше порога, который задаёт переменная dbt: `assert_payments_match_order_value`, `assert_delivered_not_before_carrier`, `assert_products_have_category`, `assert_categories_have_translation`.
- `assert_mart_daily_sales_matches_full_recompute` и `assert_gold_has_no_deleted_entities` падают при любой строке.
- `assert_chaos_break_test` возвращает строки только при `--vars '{chaos_break_test: true}'`, переключателе chaos-сценария 9, а иначе пуст.

Датированный прогон 2026-11-20 дал 0 ошибок и 4 предупреждения ([evidence, Status](../../../docs/evidence.md#status)).

## Что запускает CI { #what-ci-runs }

В CI шесть задач: `lint-and-test`, `hadolint`, `alerts-test`, `spark-tests`, `airflow-image` и `minio-images` ([OPERATIONS, CI](../../../OPERATIONS.md#ci)). Workflow smoke останавливается на silver, поэтому gold, цепочка Asset, `dq_checks` и дашборды опираются на ручные прогоны с датой в [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke), а не на CI.

## Что не входит в make check, запускается отдельным workflow CI { #not-part-of-make-check-run-by-its-own-ci-workflow }

У справочника свои unit-тесты в `handbook/tests` и шаг `./build.sh --check` (расхождение схем, офлайн-ссылки, опечатки, unit-тесты). Ни то, ни другое не входит в `make check`. В CI их запускает отдельный workflow `handbook`: `./build.sh --check` на каждый pull request и push в `main` ([`handbook.yml`](../../../.github/workflows/handbook.yml), [`handbook/build.sh`](../../../handbook/build.sh)).

## Как читать результат { #reading-a-result }

- Silver effectively-once в том смысле, что его конечное состояние равно источнику по сравниваемым таблицам и колонкам. Эта страница не заявляет exactly-once от источника до приёмника.
- Зелёный `make check` ничего не говорит о живых данных; `verify ok` это Measured только для прогонов с датой в evidence.
- Метки: Implemented (код есть), Verified (названный тест или проверка в репозитории), Measured (числа живого прогона с датой), Not proven.

## Запуск одного теста { #run-one-test }

Весь набор это `make test`. Чтобы запустить меньше, используйте эти формы из корня репозитория.

| Что | Команда | Примечания |
|---|---|---|
| Один unit-тест | `uv run pytest tests/unit/test_dags.py::test_secrets_go_to_private_environment_only -q` | в стенд ничего не пишет; проверено 2026-12-08: `1 passed` |
| Один файл unit-тестов | `uv run pytest tests/unit/test_dags.py -q` | то же |
| Тесты Spark | `make test-spark SPARK_TESTS=test_silver_upsert.py` | `make test-spark` запускает их в образе `lakehouse/spark:dev`, для хоста без Java 17; `SPARK_TESTS` уходит в pytest как есть (`Makefile:171`), поэтому принимает имена файлов; форма `file::test`: Not proven, список по умолчанию в `Makefile:160`, команда в `Makefile:167`; пропуск роняет запуск |
| Одна модель dbt | `cd dbt && uv run dbt build --profiles-dir . --target dev --select <model>` | пишет в `lake.gold`; нужны стенд и согласование владельца платформы данных |
| dbt без хранилища | `make dbt-parse` | разбирает проект с `--target ci`, ничего не пишет (`Makefile:205`) |

Корни импорта заданы в `pyproject.toml:71`: `replayer` лежит в `oltp/`, `spark_jobs` в `streaming/`, `lakehouse` в `airflow/dags/`. Поэтому `pytest` находит их без установки, а образ Spark видит те же имена. Тесты Spark на хосте без Java 17 пропускаются, см. [Пропуски на хосте](../../../tests/README.md#skips-on-a-host).

## Источники { #sources }

- [README, Quality, tests and CI](../../../README.md#quality-tests-and-ci)
- [OPERATIONS, CI](../../../OPERATIONS.md#ci)
- [evidence, Reconciliation: source against silver](../../../docs/evidence.md#reconciliation-source-against-silver)
- [evidence, CI and smoke](../../../docs/evidence.md#ci-and-smoke)
- [tests/README.md](../../../tests/README.md)
- [dbt/README.md](../../../dbt/README.md)
- [dq-checks runbook](../../../docs/runbooks/dq-checks.md)
- [`Makefile`](../../../Makefile)
- [`scripts/verify.sh`](../../../scripts/verify.sh)
- [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)
