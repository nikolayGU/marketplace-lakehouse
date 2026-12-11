# Дежурство: сработал алерт { #on-call-an-alert-fires }

Для инженера, который впервые видит горящий алерт. На странице: алерт, срочность, runbook, первый шаг, логи и действия, которые нужно согласовать. Каждая строка ниже это цитата из `observability/prometheus/alerts.yml` или из runbook; метки из [меток статуса](../architecture/index.md#status-labels).

## Алерт сработал: с чего начать { #an-alert-fires-where-to-start }

Алерты никуда не доставляются: Alertmanager нет (ADR-023, `observability/prometheus/alerts.yml:2`). Читайте их в интерфейсе Prometheus на `http://127.0.0.1:9090/alerts`, командой `curl -s 127.0.0.1:9090/api/v1/alerts` или на панели Firing alerts ([OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)). Правила Implemented и Verified командой `make alerts-test` (`observability/prometheus/alerts.yml:5`). «Без `for`» значит: правило срабатывает, как только выражение истинно.

За минуту:

1. Откройте интерфейс Prometheus и прочитайте имя алерта и его метки (`dag_id`, `name`, `job`, `cause`).
2. Найдите имя в таблице: там серьёзность, смысл и runbook; первый шаг в списке под таблицей.
3. Выполните первый шаг, затем идите по runbook. Первый шаг только читает, стенд он не меняет.

| Алерт | Серьёзность, порог, `for` | Что значит | Runbook |
|---|---|---|---|
| `ConnectorNotRunning` | `page`: нет работающей задачи `shop-connector`, `for` 1m | CDC нет: bronze перестаёт расти | [connector-failed](../../../docs/runbooks/connector-failed.md) |
| `SlotWalRetainedHigh` | `page`: `shop_slot` больше 64 MiB и неактивен, или больше 512 MiB, `for` 5m | Слот никто не читает, или читатель не успевает; Postgres держит WAL, и диск VM заполняется | [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md) |
| `SlotWalHeldIdle` | `warn`: слот активен, больше 64 MiB целый час, не больше 512 MiB, не меньше 200 отсчётов за час, без `for` | Читатель в порядке, источник не писал: чинить нечего | [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md) |
| `SparkNoBatch5m` | `page`, два правила: нет батча больше 300 с, `for` 1m; серия метрик пропала, `for` 5m | Запрос bronze завис, или его драйвер пропал | [spark-stalled](../../../docs/runbooks/spark-stalled.md) |
| `SparkRestartLoop` | `page`: больше 2 запусков `spark-bronze` за 10 минут, без `for` | Драйвер падает до первого батча | [spark-stalled](../../../docs/runbooks/spark-stalled.md) |
| `FreshnessAbove15m` | `warn`, два правила: отставание silver больше 900 с, без `for`; серия отставания пропала, `for` 15m | Silver отстаёт от bronze, или отставание не передаётся | [freshness](../../../docs/runbooks/freshness.md) |
| `DqChecksStale` | `warn`, два правила: последний запуск старше 1800 с, без `for`; серия отметки пропала, `for` 15m | `dq_checks` не завершил запуск, поэтому его gauge остановились | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `CdcStalledSourceWrites` | `warn`: gauge равен 1 в течение 20 минут, не меньше 70 отсчётов, без `for` | Источник писал, слот ничего не подтвердил два запуска `dq_checks` подряд | [connector-failed](../../../docs/runbooks/connector-failed.md) |
| `SilverGoldNotCompared` | `warn`: 24 запуска и больше без сравнения (6 часов), без `for` | Silver и gold не сравнивались: реплей без паузы, или gold не пересобран | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `GoldStaleAtRest` | `warn`: 2 запуска и больше (30 минут), gold старше silver, без `for` | `dbt_build` на паузе или красный | [dq-checks](../../../docs/runbooks/dq-checks.md) |
| `ScrapeTargetDown` | `warn`: `up == 0`, кроме job `spark-orders-per-minute`, `for` 2m | Prometheus не может снять метрики с цели, поэтому алерты этой цели молчат; при лежащем `postgres-exporter` молчат `SlotWalRetainedHigh` и `SlotWalHeldIdle`, CDC не страдает ([какие алерты](../../../docs/runbooks/containers.md#scrapetargetdown)) | [containers](../../../docs/runbooks/containers.md) |
| `AirflowDagFailed` | `warn`: упавший запуск за последние 30 минут, без `for` | У DAG из метки `dag_id` красный запуск | [airflow-dag-failed](../../../docs/runbooks/airflow-dag-failed.md) |
| `ContainerRestarting` | `warn`: время старта контейнера compose изменилось за 15 минут, без `for` | Контейнер перезапустился, часто по плану | [containers](../../../docs/runbooks/containers.md) |

Первый шаг каждого алерта:

- `ConnectorNotRunning`: Прочитать статус коннектора: `make connector-status`
- `SlotWalRetainedHigh`: Есть ли коннектор: `make connector-status`
- `SlotWalHeldIdle`: Подтвердить состояние слота в `make psql` (шаг 3)
- `SparkNoBatch5m`: `docker inspect -f '{{.State.Status}} {{.RestartCount}}' lakehouse-spark-bronze-1`
- `SparkRestartLoop`: `make logs S=spark-bronze`
- `FreshnessAbove15m`: Снят ли `silver_upsert` с паузы (интерфейс Airflow, `http://127.0.0.1:8090`) и работает ли планировщик: `make status`
- `DqChecksStale`: Снят ли `dq_checks` с паузы (интерфейс Airflow, `http://127.0.0.1:8090`) и работает ли планировщик: `make status`
- `CdcStalledSourceWrites`: `make status`, затем `make connector-status` (шаг 7)
- `SilverGoldNotCompared`: Идёт ли реплей без паузы: `make replay-status`
- `GoldStaleAtRest`: `airflow dags list-runs dbt_build` в контейнере планировщика
- `ScrapeTargetDown`: Найти цель командой с `api/v1/targets` из шага 1, затем `make status`
- `AirflowDagFailed`: Прочитать `dag_id` в `curl -s 127.0.0.1:9090/api/v1/alerts`, затем открыть лог красной задачи
- `ContainerRestarting`: `docker inspect -f '{{.RestartCount}} {{.State.OOMKilled}}' <name>`

За диском не следит ни один алерт. Runbook: [disk-full](../../../docs/runbooks/disk-full.md), первые четыре шага только читают. Not proven live: заполненный диск на этом стенде не запускали.

Runbook алертов `FreshnessAbove15m` и `DqChecksStale` начинается с `docker compose ps airflow-scheduler`. Из корня репозитория она работает: `.env` создаётся из `.env.example`, а тот задаёт `COMPOSE_PROJECT_NAME=lakehouse` (`.env.example:3`), и для `ps` достаточно имени проекта. Из другой папки команда падает с ошибкой «no configuration file provided». `make status` показывает контейнеры всех профилей (`Makefile:48-49`).

Дежурный может сам снять паузу `dq_checks` без согласия владельца платформы данных, если пауза не нужна идущей работе (хаос-сценарий, правка DAG): сначала спросите того, кто поставил паузу. `dq_checks` не пишет в таблицы: он читает bronze, silver, gold и Postgres, хранит свои счётчики в Variables Airflow и шлёт метрики (`airflow/dags/dq_checks.py:16` (`statsd`), `airflow/dags/dq_checks.py:66` (`Variable.set`)). Ставить паузу любому DAG по-прежнему нужно с согласия владельца ([процесс изменения](../guides/change-process.md#what-writes-data-and-who-approves)).

## Алертов нет, а данные стоят { #no-alerts-but-the-data-stands-still }

- Алерты не доставляются (Alertmanager нет, ADR-015 и ADR-023 в `DECISIONS.md`): читайте `curl -s 127.0.0.1:9090/api/v1/alerts`.
- `DqChecksStale` с `cause="gone"` вместе с `FreshnessAbove15m` значат, что `dq_checks` не отчитывается: обе метрики шлёт только этот DAG (`airflow/dags/dq_checks.py:159` (`silver_lag_seconds`), `airflow/dags/dq_checks.py:440` (`last_run_timestamp_seconds`)), а `silver_upsert` при этом может работать. Отличить можно по последним запускам обоих (`airflow dags list-runs dq_checks` и `airflow dags list-runs silver_upsert` в контейнере планировщика или в UI Airflow). Если `dq_checks` нет в списке DAG у dag-processor, после перезапуска хоста или Docker Desktop причиной могут быть пустые папки DAG в работающих контейнерах: см. [After a host or Docker Desktop restart](../../../docs/runbooks/containers.md#after-a-host-or-docker-desktop-restart).
- Без идущего реплея новых данных нет, и это норма: `make replay-status`.
- `postgres-exporter`, который жив, но не вошёл в базу (`pg_up 0`), не вызывает `ScrapeTargetDown` и скрывает метрики слота: правила на это нет, но healthcheck контейнера ищет `pg_up 1`, поэтому `make status` покажет его как unhealthy (`docker/compose.yaml:701` (`pg_up`), [ScrapeTargetDown](../../../docs/runbooks/containers.md#scrapetargetdown)).

## Серьёзность { #severity }

В файле 16 правил: 5 с `severity: page` и 11 с `severity: warn` (`observability/prometheus/alerts.yml:14`, `observability/prometheus/alerts.yml:44`). Пять правил `page`: `ConnectorNotRunning`, `SlotWalRetainedHigh`, оба правила `SparkNoBatch5m` и `SparkRestartLoop`. Все они следят за путём в bronze: коннектор, слот и драйвер bronze. Каждое правило про silver, gold, DAG, контейнеры и сбор метрик это `warn`. Это прочтение файла: ни один документ не называет критерий такого деления.

Серьёзность ничего не маршрутизирует, потому что Alertmanager нет. Not proven: кто реагирует на `page` или `warn` и за какое время. В репозитории такого правила нет, компания подставляет свой регламент дежурства.

## Где логи { #where-the-logs-are }

| Что | Как | Источник |
|---|---|---|
| Любой контейнер | `make logs S=<service>`, то есть `compose logs -f --tail=200` | `Makefile:51` (`logs`) |
| Задача Airflow | Интерфейс `http://127.0.0.1:8090`; без `AIRFLOW_API_SECRET_KEY` интерфейс не показывает лог задачи | `OPERATIONS.md:73` (`8090`), `OPERATIONS.md:537` (`AIRFLOW_API_SECRET_KEY`) |
| Spark | Интерфейс на 4040 (bronze), 4041 (метрики bronze), 4042 (silver, только пока идёт `make silver`), 4043 (`orders_per_minute`, профиль `stateful`) | `OPERATIONS.md:67` (`4040`), `OPERATIONS.md:71` (`4043`) |
| Kafka Connect | `make connector-status`, затем `make logs S=kafka-connect`; API на 8083 | `Makefile:118` (`connector-status`), `OPERATIONS.md:63` (`8083`) |
| Ротация | `json-file`, 20 MB, 3 файла (`docker/compose.yaml:12-16`), у каждого сервиса: через `x-common` (`docker/compose.yaml:20`) или напрямую у пяти одноразовых задач. Тест этого не проверяет | `docker/compose.yaml:15` (`max-size`), `docker/compose.yaml:16` (`max-file`) |
| Smoke в CI | При сбое артефакт `smoke-logs` хранит состояние контейнеров и последние 200 строк лога каждого сервиса | `OPERATIONS.md:867` (`smoke-logs`) |

## Дозаливка (backfill) { #reload-data-backfill }

Дозаливки по датам в Airflow нет: у всех пяти DAG `catchup=False` (`airflow/dags/silver_upsert.py:32`, `airflow/dags/dbt_build.py:17`, `airflow/dags/dq_checks.py:73`, `airflow/dags/iceberg_maintenance.py:38`, `airflow/dags/iceberg_orphans.py:32`). Есть четыре пути. Каждый согласует владелец платформы данных ([процесс изменения](../guides/change-process.md#what-writes-data-and-who-approves)).

- `make cdc-snapshot` или `make cdc-snapshot TABLES="shop.orders"`: Просит у работающего коннектора инкрементальный снимок: источник перечитывается в топики как `op=r`, слот и offsets остаются на месте (`connect/snapshot.sh:3`). Ключ, который silver уже держит с потоковым LSN, снимок не меняет: он догоняется следующим потоковым изменением (`OPERATIONS.md:246`, ADR-019). Пишет: база-источник (строка сигнала в `cdc.debezium_signal` и строки watermark на каждый чанк, ADR-019), затем топики Kafka, bronze и, при следующем запуске `silver_upsert`, silver.
- `dbt build ... --select mart_daily_sales --full-refresh`, из silver: Пересобирает витрину целиком; `make dbt-build` флаг не передаёт. Команда в шаге 9 руководства [Добавить модель dbt, метрику или колонку gold](../guides/add-dbt-model.md). Not proven: ни один коммит не добавлял колонку в эту витрину. Пишет: `lake.gold`.
- `airflow dags trigger dbt_build` в контейнере планировщика (`OPERATIONS.md:449` (`trigger`)): Пересобирает все остальные витрины. `dbt_build` запускается сам по Asset silver (`airflow/dags/dbt_build.py:15` (`Asset`)), поэтому ручной запуск нужен, когда слияния silver с событием не будет: событие потеряно, пока DAG был на паузе (`OPERATIONS.md:598` (`paused`)), или silver не меняется, потому что нового bronze нет и `silver_upsert` пропускает прогон без Asset (`OPERATIONS.md:568` (`skips the run`)). Каждый запуск заменяет каждую табличную модель, кроме инкрементальной `mart_daily_sales` (`dbt/dbt_project.yml:20` (`replace`), `dbt/dbt_project.yml:26` (`table`), `dbt/models/marts/mart_daily_sales.sql:5` (`incremental`)); staging и intermediate это view (`dbt/dbt_project.yml:22` (`view`)). Для этих таблиц флаг не нужен; запуска по датам у DAG нет, один запуск берёт silver на этот момент. Нужен `dbt_build` без паузы, а владелец платформы данных согласует запуск, как и пути выше. Колонка, заполненная в источнике через `UPDATE` (шаг 11 руководства [Добавить или изменить колонку](../guides/add-column.md)), доходит до табличных витрин со следующим `dbt_build`, который идёт за следующим merge silver; старые даты `mart_daily_sales` требуют пункта выше. Пишет: `lake.gold`.
- Карантин: События карантина не повторяются. Ключ, которого silver не получал, приходит со следующим изменением или со снимком его таблицы. Событие удаления, попавшее в карантин, правят руками с согласия владельца платформы данных (`OPERATIONS.md:248`). Пишет: само по себе ничего.

## Что нельзя без согласования { #do-not-do-without-approval }

Каждое действие ниже требует явного «да» владельца платформы данных, каждый раз, как сказано в [процессе изменения](../guides/change-process.md#what-writes-data-and-who-approves) и в [OPERATIONS](../../../OPERATIONS.md#maintenance).

- `make nuke` (`OPERATIONS.md:141`), удаление томов, checkpoint или bucket, `expire_snapshots`, `remove_orphan_files` ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance), [disk-full](../../../docs/runbooks/disk-full.md), шаг 4).
- Удаление слота репликации или топика `connect-offsets`: это вынуждает новый начальный снимок, а события между старым и новым слотом пропадают ([connector-failed](../../../docs/runbooks/connector-failed.md), шаг 6, и [slot-wal-growth](../../../docs/runbooks/slot-wal-growth.md), шаг 5).
- Снятие защиты таблицы или удаление таблицы в Lakekeeper: он удаляет файлы (`OPERATIONS.md:413` (`blast-radius`)).
- `make silver` и полный `make verify`: оба пишут в silver. `make verify-fast` только читает.
- `make replay-burst`, `make replay-start`, `make replay-live`, `make replay-reset`.
- Настройки базы-источника или коннектора.
- Смена retention Kafka ([disk-full](../../../docs/runbooks/disk-full.md), шаг 4).
- Пауза DAG ([процесс изменения](../guides/change-process.md#what-writes-data-and-who-approves)) и снятие с паузы DAG обслуживания, включая `iceberg_orphans` ([OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)).

## Источники { #sources }

- [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts)
- [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks)
- [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest)
- [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance)
- [Справочник алертов](../reference/alerts.md)
- [Эксплуатация](index.md)
- [Процесс изменений](../guides/change-process.md)
- [Сценарии отказов](../../../docs/failure-scenarios.md)
