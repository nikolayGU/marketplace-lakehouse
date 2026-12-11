# Обновить версию компонента { #upgrade-a-component-version }

## Когда применять { #when-to-use }

Вы поднимаете версию одной закреплённой части: образа реестра в compose, базового образа Dockerfile, jar Spark, пакета pip или GitHub Action. Переход на другой инструмент это другая задача: это решение, оно записывается как ADR в [DECISIONS](../../../DECISIONS.md), а не как обновление.

В репозитории есть механика закрепления, тесты, которые её охраняют, и проверки по слоям, но единой процедуры обновления нет ([OPERATIONS, Pinned images and actions](../../../OPERATIONS.md#pinned-images-and-actions), [supply chain](../../../docs/supply-chain.md)). Это руководство собирает её из этих частей. Ни один коммит не поднимал версию образа реестра и не запускал её на стенде, поэтому каждый шаг без образца помечен `Not proven` и содержит проверку для копии стенда.

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: продвинутый. Вы читаете compose, Dockerfile и вывод `docker image inspect`. Проверка «на копии» ниже означает копию стенда, см. [Процесс изменений, Где проверять: копия стенда](change-process.md#where-to-check-a-copy-of-the-stand).

Сначала прочитайте:

- [Процесс изменений](change-process.md): порядок проверок и когда нужна запись решения.
- [Supply chain](../../../docs/supply-chain.md): что отвергают тесты закрепления и как прочитать digest.
- [Развёртывание](../architecture/deployment.md): профили, потому что контейнер для пересоздания зависит от профиля.
- [Make commands](../engineering/make-commands.md): `make start` и `make up`.

## Файлы в порядке правки { #files-in-edit-order }

1. `tests/unit/test_pinning.py:77` (`test_every_compose_image_is_pinned_by_digest`): тест, который краснеет на теге без digest. Соседние покрывают строки `FROM` (`tests/unit/test_pinning.py:128` (`test_every_dockerfile_base_is_pinned_by_digest`)), пакеты pip (`tests/unit/test_pinning.py:161` (`test_every_pip_package_in_a_dockerfile_is_pinned_by_version`)) и actions (`tests/unit/test_pinning.py:194` (`test_every_action_is_pinned_to_a_commit_with_its_version_in_a_comment`)). Запустите его первым. Откройте [файл](../../../tests/unit/test_pinning.py).
2. `docker/compose.yaml:460` (`trinodb/trino`): образ реестра в виде `name:tag@sha256:<digest>`. Остальные образы реестра: `docker/compose.yaml:87` (`apache/kafka`), `docker/compose.yaml:612` (`prom/prometheus`), `docker/compose.yaml:634` (`grafana/grafana`), `docker/compose.yaml:869` (`kafbat/kafka-ui`) и экспортёры `docker/compose.yaml:666` (`kafka-exporter`), `docker/compose.yaml:688` (`postgres-exporter`), `docker/compose.yaml:713` (`statsd-exporter`). Образ Prometheus закреплён второй раз в `Makefile:149` (`PROMETHEUS_IMAGE`), а Postgres в `.github/workflows/ci.yml:27` (`postgres:17`). Откройте [файл](../../../docker/compose.yaml).
3. `streaming/Dockerfile:1` (`apache/spark`): база образа, который собирает compose. Тот же шаблон в `airflow/Dockerfile:3` (`apache/airflow`), `docker/connect/Dockerfile:1` (`debezium/connect`), `docker/superset/Dockerfile:7` (`apache/superset`), `oltp/Dockerfile:1` (`python`) и `observability/container-exporter/Dockerfile:1` (`python`).
4. `streaming/Dockerfile:15` (`iceberg-spark-runtime-3`): jar Spark. В именах стоят Spark `3.5`, Scala `_2.12` и снова версия Spark в `streaming/Dockerfile:16` (`spark-sql-kafka-0-10_2`). Проверка каждого jar по Maven Central это `streaming/Dockerfile:25` (`sha1sum`). Пакеты pip стоят в `streaming/Dockerfile:28` (`pip`).
5. `airflow/Dockerfile:7` (`--constraint`): `apache-airflow==` и три пакета, которые фиксирует файл constraints базового образа. Venv dbt стоит в `airflow/Dockerfile:15` (`dbt-trino`). Версия Airflow записана ещё в `docker/airflow/airflow.env:1` (`3.3.2`).
6. `docker/superset/Dockerfile:12` (`fastmcp`) и `docker/superset/constraints.txt:1` (`Versions`): pip поверх базы Superset, рядом файл constraints.
7. `pyproject.toml:17` (`dbt-trino`) и `uv.lock`: часть dbt на хосте. Тот же пакет закреплён второй раз в `airflow/Dockerfile:15` (`dbt-trino`). Откройте [pyproject.toml](../../../pyproject.toml).
8. `.github/workflows/smoke.yml:22` (`checkout`): action в виде `owner/repo@<commit> # vX.Y.Z`. Один action это один коммит во всех workflow (`tests/unit/test_pinning.py:205` (`test_one_action_has_one_commit_in_every_workflow`)). Откройте [workflow](../../../.github/workflows/smoke.yml).
9. Документы, которые повторяют версию: `README.md:61` (`3.5.9`), `README.md:62` (`1.11.0`), `README.md:60` (`4.3.1`), `ARCHITECTURE.md:178` (`0.13.6`), `OPERATIONS.md:353` (`v0.13.6`), `OPERATIONS.md:303` (`483`), `streaming/README.md:5` (`3.5.9`). Список это то, что поиск находит сегодня, полноту его ничто не гарантирует: ищите старую версию через `git grep`.

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](upgrade-component.md#status) и в разделе [Разобранный пример](upgrade-component.md#worked-example).

1. Решите, что меняется, и прочитайте, что связывает это с другими компонентами (шаг 5). Проверка: старая версия находится командой `git grep -n '<old version>' -- ':!docs/planning'`, и вы знаете каждое совпадение. Implemented: файлы в списке выше.
2. Запустите тест закрепления до правки: `uv run pytest tests/unit/test_pinning.py -q`. Он должен пройти. Затем поменяйте только тег, без digest, и запустите снова: он должен упасть на этой строке (`tests/unit/test_pinning.py:77` (`test_every_compose_image_is_pinned_by_digest`)). Это тест руководства, а не место для правки. Verified: в файле 14 тестовых функций, и он отвергает тег без digest ([supply chain](../../../docs/supply-chain.md#pinned-images-and-actions)). Not proven: красный запуск на поднятом теге, ни один коммит его не показывает. Проверка на копии: поменяйте один тег, запустите тест, прочитайте отказ.
3. Получите digest нового образа. Для уже скачанного образа: `docker image inspect --format '{{json .RepoDigests}}' <image>:<tag>`; иначе строка `Digest:` в начале вывода `docker buildx imagetools inspect <image>:<tag>` (`docs/supply-chain.md:19` (`Changing`)). Для action: `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`, а при аннотированном теге ещё `git/tags/<sha>`; комментарий после SHA называет тег. Not proven: команды для этого руководства не запускались. Проверка на копии: выполните их для образа, который обновляете, и сравните digest со страницей реестра.
4. Правьте тег и digest вместе, в одном месте и одним коммитом (`docs/supply-chain.md:19` (`Changing`)). Не оставляйте тег новым, а digest старым: запускается digest, тег нужен читателю. Проверка: digest в файле совпадает со строкой `Digest:` из `docker buildx imagetools inspect <image>:<new tag>`, и `uv run pytest tests/unit/test_pinning.py -q` проходит. Тест проверяет только форму: новый тег со старым digest он пропустит (`tests/unit/test_pinning.py:15` (`DIGEST`)). Образец для action: `a21020a` (см. разобранный пример). Not proven для образа реестра: ни один коммит не поднимает только тег.
5. Поменяйте то, что связано с версией, в том же коммите:
    - Spark, Scala и runtime Iceberg: база `streaming/Dockerfile:1` (`apache/spark`), а имена jar несут `3.5`, `_2.12` и `3.5.9`; хост закрепляет `pyspark==3.5.9` в `pyproject.toml:18` (`pyspark`); новая минорная версия Spark или Scala меняет каждое имя (`DECISIONS.md:104` (`ADR-006`)). `kafka-clients` это 3.4.1, потому что jar Kafka и pool следуют pom `spark-sql-kafka` 3.5.9 (`streaming/Dockerfile:6` (`pom`)).
    - Kafka: образ брокера `docker/compose.yaml:87` (`apache/kafka`). С его версией связаны три вещи: клиентский jar `kafka-clients` 3.4.1 в образе Spark (`streaming/Dockerfile:18` (`kafka-clients`)), Kafka 4.2.0 внутри образа Debezium Connect (`docker/connect/Dockerfile:1` (`debezium/connect`); число это ответ REST, показанный в `handbook/docs/learn/04-kafka.md:153` (`4.2.0`)) и флаг `--kafka.version` у `kafka-exporter` (`docker/compose.yaml:669` (`--kafka.version`)).
        - Патч внутри той же минорной версии: только тег и digest, назад через `git revert`.
        - Новая минорная версия: проверьте, что клиенты и флаг экспортёра подходят брокеру. У Apache Kafka тогда есть ещё шаг, `kafka-features.sh upgrade --release-version <x.y>` (форма для стенда в разделе [Что пишет данные и кто согласует](upgrade-component.md#what-writes-data-and-who-approves)), его запускают, когда брокеры работают на новой версии и вы проверили их поведение. Страница обновления Apache Kafka говорит, что откат метаданных кластера не поддерживается, если у версий между ними есть изменения метаданных ([Apache Kafka, upgrade](https://kafka.apache.org/documentation/#upgrade)). Считайте эту команду точкой невозврата и запускайте последней.
        - Чего ждать, пока брокер остановлен: [сценарий отказа 8](../../../docs/failure-scenarios.md#8-kafka-down-for-6-minutes): Connect повторяет попытки, `spark-bronze` перезапускается примерно каждые 20 секунд (15 перезапусков за 6 минут остановки), срабатывают `ContainerRestarting` и `ConnectorNotRunning` (`docs/failure-scenarios.md:397` (`ContainerRestarting`)). Этот сценарий остановка брокера, а не пересоздание. Делайте обновление без идущего реплея (`docs/failure-scenarios.md:386` (`chaos-kafka-down`)).
        - Not proven: ни один коммит не поднимает тег Kafka. Проверка на копии.
    - Lakekeeper: два сервиса берут один образ, `docker/compose.yaml:227` (`catalog`) для `lakekeeper-migrate` и `docker/compose.yaml:249` (`catalog`) для `lakekeeper`. На обеих строках должен стоять один digest.
    - dbt-trino: закреплён в `pyproject.toml:17` (`dbt-trino`) и в `airflow/Dockerfile:15` (`dbt-trino`). Совместимость с Trino 483 в репозитории не записана.
    - Airflow: тег базы, `apache-airflow==` в `airflow/Dockerfile:7` (`--constraint`) и версия в `docker/airflow/airflow.env:1` (`3.3.2`). Пакеты, которые несёт файл constraints, меняются вместе с базой ([supply chain](../../../docs/supply-chain.md#pinned-images-and-actions): «pip stops the build if they disagree»).
    - Superset: pip с `docker/superset/constraints.txt:1` (`Versions`) на новой базе.
    - Prometheus: в compose и в `Makefile:149` (`PROMETHEUS_IMAGE`) один digest, иначе падает `tests/unit/test_pinning.py:216` (`test_promtool_runs_from_the_prometheus_image_compose_runs`).
    - Документы: список из шага 9 в [Файлах в порядке правки](upgrade-component.md#files-in-edit-order).

    Проверка: `git grep` по старой версии находит только датированную историю. Not proven: совместная смена двух связанных компонентов, ни один коммит её не показывает.

6. Запустите проверки слоя, который изменили, см. [Проверки](upgrade-component.md#checks). Начните с `make check`. `make test-spark` и `make dags-check` ничего не собирают: они запускают уже существующий образ (`Makefile:163` (`SPARK_IMAGE`), `Makefile:173` (`AIRFLOW_IMAGE`)), поэтому без сборки проверяют старую версию. Соберите новый образ под своим тегом, как делает CI (`.github/workflows/ci.yml:127` (`lakehouse/spark:ci`), `.github/workflows/ci.yml:144` (`lakehouse/airflow:ci`)), на копии стенда или в CI: `docker buildx build --build-context contracts=contracts -t lakehouse/spark:upgrade --load streaming`, затем `make test-spark SPARK_IMAGE=lakehouse/spark:upgrade`; для Airflow `docker build -t lakehouse/airflow:upgrade airflow`, затем `make dags-check AIRFLOW_IMAGE=lakehouse/airflow:upgrade`. Эти команды это сборка CI, записанная руками; для руководства они не запускались. Не собирайте `lakehouse/spark:dev` на хосте стенда до шага 8: он заменяет образ, который возьмёт следующий merge `silver_upsert` (`docs/supply-chain.md:39` (`silver_upsert`)). Это меняет работающий стенд: поставьте DAG на паузу и согласуйте с владельцем платформы данных. Проверка: каждая команда завершается без отказа.
7. Дайте отработать CI: он проверяет compose (`.github/workflows/ci.yml:72` (`compose config`)), проверяет все Dockerfile линтером hadolint (`.github/workflows/ci.yml:84` (`dockerfile`)), собирает четыре образа, Spark, Airflow, MinIO и mc (`.github/workflows/ci.yml:127` (`lakehouse/spark:ci`)), запускает тесты Spark (`.github/workflows/ci.yml:131` (`test-spark`)) и проверку импорта DAG (`.github/workflows/ci.yml:155` (`dags-check`)). Smoke собирает с нуля, запускает `make bootstrap`, реплей на 60 секунд и `make verify` (`.github/workflows/smoke.yml:48` (`bootstrap`)), вручную или по cron (`.github/workflows/smoke.yml:10` (`cron`)). Образы Superset, Connect, replayer и container-exporter `ci.yml` не собирает: Connect собирает smoke, а Superset не собирает ни один workflow, поэтому соберите его сами на копии (`docker compose --env-file .env -f docker/compose.yaml --profile bi build superset`, для руководства не запускалось). Запустите smoke для ветки до того, как тронете стенд. Not proven: ни один запуск smoke для обновления не записан.
8. Пересоздайте контейнер на стенде. `make start` собирает и запускает `spark-bronze`, `kafka-connect` и `trino` с `--build` (`Makefile:37` (`spark-bronze`)); `kafka` в этом списке нет, но от него зависят `kafka-connect` и `spark-bronze` (`docker/compose.yaml:130` (`kafka`), `docker/compose.yaml:313` (`kafka`)), поэтому изменившийся образ Kafka пересоздаётся как их зависимость (поведение Docker Compose, на стенде не запускалось; проверка на копии); профили кроме core поднимает `make up PROFILE=<profile>` (`Makefile:39` (`up`)). Команда, которая создаёт контейнеры, читает compose-файл рабочего дерева и пересоздаёт контейнер с изменившимся образом ([supply chain](../../../docs/supply-chain.md#minio-and-mc-images)). Это меняет работающий стенд: см. [Что пишет данные и кто согласует](upgrade-component.md#what-writes-data-and-who-approves). Not proven: ни один коммит не записывает пересоздание после смены тега. Проверка на копии: поднимите тег на копии стенда, выполните команду, прочитайте `docker image ls --tree` и `docker inspect -f '{{json .ImageManifestDescriptor}}'` ([OPERATIONS, Pinned images and actions](../../../OPERATIONS.md#pinned-images-and-actions)), потому что при хранилище образов containerd `.Image` контейнера ненадёжный свидетель (`OPERATIONS.md:881` (`containerd`)).
9. Проверьте данные после пересоздания: `make verify-fast` (только чтение, `Makefile:65` (`verify-fast`)) заканчивается `verify ok`. От него `make verify` отличается слиянием silver (`Makefile:65` (`merge`)), а это запись. Проверка: последняя строка `verify ok`. Not proven после обновления: ни один запуск после смены версии не записан.

### Особые случаи { #special-cases }

- Lakekeeper: образ нельзя откатить после того, как он мигрировал схему (`DECISIONS.md:85` (`rolled back`)). Проверьте новую версию на копии до стенда.
- MinIO и mc собираются из исходников, а не скачиваются: тег, коммит и константы теста меняются вместе ([ADR-026](../../../DECISIONS.md#adr-026-minio-and-mc-built-from-the-pinned-source), [supply chain](../../../docs/supply-chain.md#minio-and-mc-images)).
- `postgres:17`: реестр сегодня может отдавать под тем же тегом другой digest, поэтому закреплён тот, что запускался (`docs/supply-chain.md:22` (`postgres:17`)). Не «исправляйте» это, беря digest, который реестр показывает сейчас, без причины обновляться.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `uv run pytest tests/unit/test_pinning.py -q` | `<n> passed in <t>s` | каждый образ, `FROM`, пакет pip и action закреплены; promtool берётся из образа Prometheus compose |
| `make check` | код выхода 0 | `make lint` и все unit-тесты. Цель: `Makefile:157` (`check`) |
| `make test-spark` | код выхода 0, без пропусков | unit-тесты Spark внутри образа Spark; после смены Spark, jar или pip в `streaming/`, с `SPARK_IMAGE=<new image>` из шага 6. Цель: `Makefile:167` (`test-spark`) |
| `make dags-check` | код выхода 0 | каждый DAG импортируется в образе Airflow; после смены `airflow/Dockerfile`, с `AIRFLOW_IMAGE=<new image>` из шага 6. Цель: `Makefile:175` (`dags-check`) |
| `make dbt-parse` | код выхода 0 | dbt разбирается без хранилища; после смены dbt или dbt-trino. Цель: `Makefile:205` (`dbt-parse`) |
| `make alerts-test` | `SUCCESS` | правила алертов проходят promtool закреплённого образа Prometheus. Цель: `Makefile:150` (`alerts-test`) |
| `make verify-fast` | `verify ok` | после пересоздания: bronze, offsets и reconcile читаются чисто; нужен работающий стенд. Цель: `Makefile:65` (`verify-fast`) |

Ни одна из этих команд для руководства не запускалась. `make verify-fast` нужен стенд, и только он доказывает сторону данных.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Шаги с 1 по 7 меняют файлы и читают реестры, а CI собирает образы. На стенд они ничего не пишут.
- Шаг 8 меняет работающий стенд: контейнер пересоздаётся из нового образа. Пересоздание `kafka`, `spark-bronze`, `kafka-connect`, Lakekeeper или сервисов Postgres прерывает поток, а образ Lakekeeper, который мигрировал схему, не откатывается. Согласует владелец платформы данных.
- Шаг 9 с `make verify` запускает слияние silver, то есть запись в silver: нужно отдельное согласование владельца платформы данных. `make verify-fast` ничего не пишет.
- Команда `kafka-features.sh upgrade --release-version` из шага 5 пишет версию метаданных кластера Kafka и необратима. Запускайте её только после того, как брокеры работают на новой версии и вы их проверили, и только с согласованием владельца платформы данных. В форме стенда: `docker compose --env-file .env -f docker/compose.yaml exec kafka /opt/kafka/bin/kafka-features.sh --bootstrap-server localhost:9092 upgrade --release-version <x.y>` (путь и адрес как в `Makefile:90` (`kafka-topics`)); на стенде не запускалось.
- Смена образа Postgres, Kafka или Debezium касается хранилищ, на которых держится реплей источника. Согласуйте её с владельцем платформы данных до копии, а не после.

## Откат { #rollback }

1. Сделайте `git revert` коммита: тег, digest и всё, что с ним связано, возвращаются вместе.
2. Снова пересоздайте контейнер через `make start` или `make up PROFILE=<profile>`, с согласованием выше.
3. Где это не работает: образ Lakekeeper после миграции схемы (`DECISIONS.md:85` (`rolled back`)). Для MinIO откат это весь блок compose обоих сервисов из git (`DECISIONS.md:478` (`Rollback`)). Патч Kafka откатывается через `git revert`. После команды финализации новой минорной версии Kafka (шаг 5) метаданные кластера понизить нельзя: это точка невозврата, и `git revert` образа её не отменяет. Для изменения формата данных, записанных более новым Spark или Iceberg, записанного отката нет. Not proven: ни один откат обновления не записан. Проверка на копии.

## Разобранный пример { #worked-example }

Ни один коммит не поднимает только тег образа реестра: `git log -S"catalog:v0.13.6" --oneline -- docker/compose.yaml` возвращает `5cf0fec`, который эту строку ввёл. Ближайшие образцы доказывают каждый свою часть:

- `a21020a` (2026-11-18) поднял GitHub Actions до новых версий с новыми коммитами (`actions/checkout` с v4.4.0 до v5.1.0, `astral-sh/setup-uv` с v6.8.0 до v7.6.0, `gitleaks/gitleaks-action` с v2.3.9 до v3.0.0). `git show --stat a21020a`: 5 файлов, `.github/workflows/ci.yml` (46 строк), `.github/workflows/smoke.yml` (10), `OPERATIONS.md` (13), `tests/unit/test_makefile.py` (26) и `tests/unit/test_workflows.py` (115). Это доказывает часть про action в шагах 3 и 4 и проверку тестом.
- `8fafdbb` (2026-10-30) закрепил каждый образ реестра по digest, не меняя тег, и добавил `tests/unit/test_pinning.py` (228 строк). `git show --stat 8fafdbb`: 12 файлов. Это доказывает форму `tag@sha256` и тест шага 2.
- `6e114af` (2026-10-27) заменил источник образов MinIO и mc (ADR-026), 10 файлов. Это смена источника образа, а не подъём версии, и он доказывает особый случай MinIO.

Образцы не доказывают:

- подъём тега образа реестра с новым digest (шаги 3 и 4 для образа): `Not proven`.
- подъём jar или версии pip в Dockerfile: `Not proven`.
- смену двух связанных компонентов в одном коммите (шаг 5): `Not proven`.
- пересоздание контейнера после смены тега и проверку после него (шаги 8 и 9): `Not proven`.
- откат: `Not proven`.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код существует |
| Тест закрепления и его 14 тестовых функций (шаг 2, зелёный запуск) | Verified: их держит `tests/unit/test_pinning.py`; для руководства не запускался |
| Actions, тег и коммит вместе (шаги 3 и 4) | Implemented: образец `a21020a`, форму держит тест |
| Тег и digest образа реестра (шаги 3 и 4), связанные версии (шаг 5), CI и smoke после обновления (шаг 7) | Not proven: образца нет, проверка дана в шаге |
| Пересоздание на стенде, `make verify-fast` после него, откат (шаги 8, 9 и Откат) | Not proven: нет ни коммита, ни записи запуска, проверка дана в шаге |

Руководство Implemented для файлов и теста закрепления, Verified для формы закрепления и Not proven для каждого реального обновления образа. Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
