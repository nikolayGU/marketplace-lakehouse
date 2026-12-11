# Карта репозитория { #repository-map }

Где что лежит в репозитории и какой файл описывает каждую папку. Читатель: инженер в первый день работы с репозиторием. Список имён верхнего уровня получен командой `git ls-files | cut -d/ -f1 | sort -u`.

Команды запускайте из корня репозитория. Пути в таблицах отсчитываются от него.

## Папки и файлы верхнего уровня { #top-level-folders-and-files }

| Путь | Что внутри | Где описано |
|---|---|---|
| `airflow` | файлы DAG, вспомогательный пакет `lakehouse` и образ Airflow | [airflow/README.md](../../../airflow/README.md) |
| `connect` | конфиг коннектора Debezium и скрипты, которые его регистрируют и запускают снимок | [connect/README.md](../../../connect/README.md) |
| `contracts` | схема конверта CDC и по одному контракту JSON Schema на таблицу silver | [contracts/README.md](../../../contracts/README.md) |
| `data` | полный набор данных (скачивается, не коммитится) и закоммиченная выборка из 2 000 заказов | [data/README.md](../../../data/README.md) |
| `dbt` | проект dbt: модели staging, intermediate и marts, seeds, макросы, тесты | [dbt/README.md](../../../dbt/README.md) |
| `docker` | `compose.yaml` и файлы сборки и настройки отдельных сервисов (Airflow, Connect, MinIO, Postgres, Superset, Trino) | [`docker/compose.yaml`](../../../docker/compose.yaml), [Порты и профили](ports-profiles.md) |
| `docs` | evidence, сценарии отказов, вопросы к собеседованию, закрепление версий, runbook и картинки | вторая таблица ниже |
| `handbook` | этот сайт: страницы, генераторы, скрипт сборки, тесты | [handbook/README.md](../../../handbook/README.md) |
| `observability` | правила и конфиг сбора Prometheus, Grafana, экспортёры | [observability/README.md](../../../observability/README.md) |
| `oltp` | система-источник: миграции Postgres и реплеер, который её наполняет | [oltp/README.md](../../../oltp/README.md) |
| `scripts` | bootstrap, verify, reconcile, chaos-сценарии, демо и вспомогательные скрипты | [scripts/README.md](../../../scripts/README.md) |
| `streaming` | образ Spark и задания Spark (bronze, silver, `orders_per_minute`, обслуживание) | [streaming/README.md](../../../streaming/README.md) |
| `tests` | unit-тесты и фикстуры | [tests/README.md](../../../tests/README.md) |
| `.github` | workflow CI `ci.yml`, `smoke.yml` и `handbook.yml` | [OPERATIONS, CI](../../../OPERATIONS.md#ci) |
| `README.md`, `ARCHITECTURE.md`, `OPERATIONS.md`, `DECISIONS.md` | обзор, устройство, runbook команд и записи решений | [README](../../../README.md) |
| `Makefile` | все команды, которые вы запускаете по имени | [Команды make](make-commands.md) |
| `pyproject.toml`, `uv.lock`, `.python-version` | версия Python, dev-зависимости, настройки ruff, mypy и pytest | [Соглашения](conventions.md) |
| `.pre-commit-config.yaml`, `.sqlfluff`, `.yamllint` | настройки хуков pre-commit и двух линтеров | [Соглашения](conventions.md) |
| `.env.example`, `.gitignore`, `LICENSE.md` | шаблон `.env` (`make secrets` создаёт из него `.env`), правила игнора, лицензия | [README, Quick start](../../../README.md#quick-start) |

Остальные файлы и папки верхнего уровня это внутренние рабочие заметки. Читать их не нужно.

## Внутри крупных папок { #inside-the-larger-folders }

| Путь | Что внутри | Где описано |
|---|---|---|
| `docker/airflow`, `docker/connect`, `docker/minio`, `docker/postgres-meta`, `docker/superset`, `docker/trino` | по папке на сервис со своим образом или настройками; дашборды Superset это YAML в `docker/superset/dashboards` | [Порты и профили](ports-profiles.md) |
| `scripts/chaos` | по скрипту на сценарий отказа, запуск `make chaos-<name>` | [Failure scenarios](../../../docs/failure-scenarios.md) |
| `scripts/lakekeeper`, `scripts/obs`, `scripts/demo` | настройка каталога и защита таблиц, проверка дашбордов, демо watermark | [scripts/README.md](../../../scripts/README.md) |
| `tests/unit`, `tests/fixtures` | файлы pytest; записи Debezium по образцу живых топиков | [tests/README.md](../../../tests/README.md), [Тесты и проверки](tests.md) |
| `docs/runbooks` | по странице на алерт или отказ: упавший DAG, коннектор, контейнеры, полный диск, `dq_checks`, свежесть, рост WAL слота, застрявший Spark | [OPERATIONS](../../../OPERATIONS.md) |
| `docs/evidence.md`, `docs/failure-scenarios.md`, `docs/interview-notes.md`, `docs/supply-chain.md` | замеры с датами, что доказал каждый chaos-скрипт, вопросы к собеседованию, как закреплены образы и actions | [Evidence](../../../docs/evidence.md), [Supply chain](../../../docs/supply-chain.md) |
| `handbook/docs`, `handbook/tools`, `handbook/tests` | страницы, генераторы и проверки, собственные тесты справочника | [handbook/README.md](../../../handbook/README.md), [Изменить справочник](../guides/change-handbook.md) |

## Хочу изменить X { #i-want-to-change-x }

| Хочу изменить | Начать с | Руководство |
|---|---|---|
| колонку, которая уже идёт в silver | миграция в `oltp/migrations`, затем `contracts/silver/<table>.json` | [Добавить или изменить колонку](../guides/add-column.md) |
| новую таблицу источника | миграция в `oltp/migrations` | [Добавить таблицу источника до silver](../guides/add-source-table.md) |
| колонку gold, метрику или модель dbt | `dbt/models/marts` и YAML рядом | [Добавить модель dbt, метрику или колонку gold](../guides/add-dbt-model.md) |
| DAG или задачу | `airflow/dags` | [Добавить DAG или задачу](../guides/add-dag.md) |
| алерт | `observability/prometheus/alerts.yml` и `observability/prometheus/alerts_test.yml` | [Добавить алерт с runbook](../guides/add-alert.md) |
| проверку качества данных | `dbt/tests/_tests.yml` для gold, `airflow/dags/dq_checks.py` для периодического сравнения | [Добавить проверку качества данных](../guides/add-quality-check.md) |
| график или датасет дашборда Superset | YAML в `docker/superset/dashboards` | [Добавить модель dbt, метрику или колонку gold](../guides/add-dbt-model.md) |
| страницу или схему этого справочника | `handbook/docs` | [Изменить справочник](../guides/change-handbook.md) |
| пока ничего, нужна только цифра из gold | каталог `lake_ro` | [Подключиться и читать gold](../guides/query-gold.md) |

Перед любым изменением прочитайте [порядок изменений](../guides/change-process.md): порядок правок, проверки и кто что согласует.

## Не доказано { #not-proven }

- Таблицы перечисляют папки и файлы так, как их показывает `git ls-files` на 2026-12-08. Новая папка попадёт сюда, только когда кто-то правит эту страницу.

## Источники { #sources }

- [README](../../../README.md)
- [airflow/README.md](../../../airflow/README.md)
- [scripts/README.md](../../../scripts/README.md)
- [tests/README.md](../../../tests/README.md)
- [`docker/compose.yaml`](../../../docker/compose.yaml)
