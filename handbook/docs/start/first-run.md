# Безопасный первый запуск

Что можно делать на стенде без риска (команды только на чтение), а что требует отдельного согласования и ведёт к записи или потере данных. Читатель: новичок, который собирается запускать проект. Незнакомые слова: [Глоссарий](glossary.md).

Стенд это набор контейнеров на вашей машине с настоящим состоянием: данные Postgres, топики Kafka, файлы озера, контрольные точки Spark. Часть команд это состояние читает, часть меняет, часть уничтожает, и по названию команды это не всегда видно. Правило первой сессии: сначала только чтение, запись только осознанно, уничтожение только после того, как вы поняли, что именно пропадёт. Полные описания команд остаются в [OPERATIONS](../../../OPERATIONS.md), эта страница их называет и сортирует по риску.

## Если стенда ещё нет

Код лежит в [репозитории на GitHub](https://github.com/nikolayGU/marketplace-lakehouse). Поднять стенд с чистого клона на маленькой выборке из репозитория можно по [README, Quick start](../../../README.md#quick-start). Эти команды создают состояние с нуля, а не меняют чужое. `make bootstrap` делает много: запускает стек, применяет миграции, регистрирует коннектор Debezium, загружает данные в источник, запускает `make verify` (а он делает слияние silver) и ставит защиту таблиц через `scripts/lakekeeper/protect.sh`. Ни один шаг ничего не удаляет ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)). Какие профили поднимать вместе и сколько памяти им нужно: [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together). Прежде чем что-то менять в сетевых настройках, прочитайте [README, Limits and security](../../../README.md#limits-and-security): все порты привязаны к `127.0.0.1`, и это не нужно менять.

Для Docker нужна версия Compose, которая понимает необязательные зависимости `depends_on` с `required: false` (`docker/compose.yaml:359`). Стенд работает на Docker Compose v5.5.1 (замер 2026-12-08, `docker compose version`). Минимальная версия не проверена: [справочник Compose о `depends_on`](https://docs.docker.com/reference/compose-file/services/#depends_on) описывает `required` без версии. Not proven.

## Уровень 1: только чтение

Эти команды ничего не пишут в Postgres, Kafka, bronze, silver и gold. Начинайте с них.

| Что | Зачем | Где описано |
|---|---|---|
| `make verify-fast` | проверить bronze и сверить silver с Postgres без слияния; последняя строка `verify ok` | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver) |
| `make reconcile` | сверить Postgres с silver по 7 таблицам; только читает | [evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver), [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make report` | факты о состоянии стенда, в том числе контейнеры, которые упали после сна ноутбука | [OPERATIONS, Alerts](../../../OPERATIONS.md#alerts) |
| `make status`, `make logs S=<service>`, `make kafka-topics`, `make connector-status`, `make replay-status` | посмотреть контейнеры, логи, топики, коннектор, позицию реплеера | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --catalog lake_ro --execute "<select>"` (каталог `lake_ro`, без `--user`) | читать таблицы всех слоёв bronze, silver, gold; коннектор только читает. С `--user superset` видны только витрины gold. `make trino` для чтения не нужен: он открывает записываемый каталог `lake` | [Команды на чтение](../learn/07-silver.md#команды-на-чтение), [Запрос к gold](../guides/query-gold.md), [OPERATIONS, Access control](../../../OPERATIONS.md#access-control) |
| Интерфейсы: Grafana, Superset, Airflow, Lakekeeper UI | смотреть дашборды, DAG и таблицы каталога | [OPERATIONS, Ports](../../../OPERATIONS.md#ports-all-on-127001) |

Что нужно знать про эти команды:

- `make verify-fast` и `make verify` не одно и то же. `make verify` перед проверкой запускает слияние silver и пишет в него: это уже уровень 2.
- `make psql` и `make trino` открывают сеанс, в котором можно и писать. Безопасно только то, что вы набираете сами: `select`, `show`, `describe`.
- Интерфейсы Airflow и Lakekeeper открываются без входа, и каждый посетитель Airflow администратор ([README, Limits and security](../../../README.md#limits-and-security)). Просматривайте, но не нажимайте Trigger и Unpause: это запускает записи (уровень 2). Из таблиц озера Superset и Grafana читают только витрины gold, каталог `lake_ro`; Grafana ещё показывает метрики Prometheus ([README, What is proven](../../../README.md#what-is-proven), [OPERATIONS, Access control](../../../OPERATIONS.md#access-control), [evidence, Status](../../../docs/evidence.md#status)).
- Если `make verify-fast` отказывает до проверок, он говорит причину: Trino, каталог или MinIO не отвечают, либо отвечает реплеер на порту 8000. Это отказ от запуска, а не поломка данных ([OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)).

## Уровень 2: пишет данные

Эти команды нужны в работе, но каждая что-то записывает. Запускайте их, понимая, куда пишут, и по одной.

| Что | Куда пишет | Где описано |
|---|---|---|
| `make secrets`, `make start`, `make up PROFILE=<name>` | создают `.env` и контейнеры; `make up` никогда не вызывают с профилем `jobs`: его единственный сервис `spark-silver` делает слияние silver, и запускают его только `make silver` или DAG; профиль `stateful` запускает `orders_per_minute`, и он пишет в `lake.silver.orders_per_minute` | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together), [OPERATIONS, Stateful job](../../../OPERATIONS.md#stateful-job) |
| `make bootstrap` | миграции и начальные данные источника, регистрация коннектора Debezium, слияние silver через `make verify`, защита таблиц Lakekeeper | [README, Quick start](../../../README.md#quick-start), [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make replay-burst SECONDS=<n>`, `make replay-start`, `make replay-live` | меняют Postgres, расходуют ограниченный бюджет реплея ([глоссарий, Replay budget](glossary.md#источник-и-поток-изменений)), изменения идут дальше по цепочке | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands), [OPERATIONS, Profiles](../../../OPERATIONS.md#profiles-and-what-runs-together) |
| `make silver`, `make verify` | слияние в silver | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert) |
| `make dbt-build` | таблицы `lake.gold`; писатель в gold должен быть один | [README, Quick start](../../../README.md#quick-start) |
| Unpause или trigger DAG в Airflow | запускают слияния silver и сборку gold; `iceberg_maintenance` по ночам делает optimize в silver | [OPERATIONS, Airflow](../../../OPERATIONS.md#airflow), [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance) |
| `make cdc-snapshot` | перечитывает источник в топики Kafka | [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest) |
| `make iceberg-demo` | запускает контейнер `spark-silver`, но пишет только в песочницу `lake.demo`, bronze и silver не трогает; нужен заполненный silver | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |

Расход бюджета реплея и записи в silver и bronze это те шаги, которые стоит согласовывать с владельцем платформы данных ([кто согласует](../guides/change-process.md#what-writes-data-and-who-approves)). Цепочка записей идёт дальше: изменение в Postgres приводит к bronze, затем к silver, затем к gold ([архитектура за 5 минут](architecture-in-5-minutes.md)).

## Уровень 3: ломает состояние или удаляет данные

Не запускайте на стенде, на котором есть что терять, пока не прочитали описание и не поняли, что вернуть нельзя.

| Что | Что происходит | Где описано |
|---|---|---|
| `make chaos-<name>` | намеренно ломает сервисы (убивает Spark, Connect, Kafka, Postgres) и проверяет восстановление | [OPERATIONS, Failure scenarios](../../../OPERATIONS.md#failure-scenarios) |
| `make replay-reset` | очищает таблицы `shop` командой `TRUNCATE`; Debezium такие события пропускает, bronze и silver остаются, и `make reconcile` краснеет по числу строк (так сказано в OPERATIONS; в evidence прогона этого сценария нет, Not proven) | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `make nuke` | удаляет тома, контрольные точки и данные; запрашивает подтверждение | [OPERATIONS, Runbooks](../../../OPERATIONS.md#runbooks), [OPERATIONS, Backup](../../../OPERATIONS.md#backup) |
| `make down` | останавливает и удаляет контейнеры выбранных профилей: пока их нет, приём изменений не идёт; тома и данные остаются. Без `PROFILE` останавливает только `core`, поэтому сначала прочитайте, что запущено | [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands) |
| `DROP TABLE` и REST `DELETE` в Lakekeeper | обычное удаление мягкое: файлы удаляются через 7 дней, до этого таблицу, по документации Lakekeeper, можно вернуть (undrop на стенде не проверялся); `DROP ... PURGE` и `force=true` удаляют файлы сразу, вернуть нельзя; таблицы bronze и silver защищены (`make bootstrap` защищает 9 таблиц, которые есть в момент запуска; `silver.orders_per_minute` появляется только с профилем `stateful` и остаётся без защиты, пока `protect.sh` не запустят снова), и на обычное удаление каталог отвечает 409, но `force=true` защиту обходит | [OPERATIONS, Lakekeeper](../../../OPERATIONS.md#lakekeeper-rest-catalog), [evidence, ADR-005](../../../docs/evidence.md#adr-005-catalog-side-by-side-and-cutover) |
| `expire_snapshots`, `remove_orphan_files`, команды `maintenance` | удаляют снимки и файлы; регулярной резервной копии нет | [OPERATIONS, Maintenance](../../../OPERATIONS.md#maintenance) |
| Удаление префикса контрольной точки Spark | у silver следующий запуск перечитает весь bronze (долго, результат тот же); новая контрольная точка bronze читает Kafka с `earliest` и дописывает всё заново: bronze только дописывается, поэтому появятся дубли, и `make verify` упадёт на проверке offsets. Это ручное решение (в том числе `make cdc-snapshot` для того, что вышло из Kafka по retention), автоматически ничего не восстанавливается; на живом стенде не проверялось | [OPERATIONS, Silver upsert](../../../OPERATIONS.md#silver-upsert), [OPERATIONS, Bronze ingest](../../../OPERATIONS.md#bronze-ingest), [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet) |

Про восстановление честно: регулярной резервной копии нет, RPO и RTO не определены, восстановление из копии не проверялось. Процедура «восстановления» это `make nuke && make bootstrap`, то есть пересборка с нуля ([OPERATIONS, Backup](../../../OPERATIONS.md#backup), [README, Limits and security](../../../README.md#limits-and-security)).

## Порядок первой сессии

1. Прочитать [что это за платформа](what-is-this.md) и [архитектуру за 5 минут](architecture-in-5-minutes.md).
2. Убедиться, что стенд поднят: `make status`.
3. `make verify-fast`: должен закончиться `verify ok` ([evidence, Reconciliation](../../../docs/evidence.md#reconciliation-source-against-silver)).
4. Прочитать данные через каталог `lake_ro`: команда из уровня 1, примеры по слоям в [уроке 7, команды на чтение](../learn/07-silver.md#команды-на-чтение), витрины gold в [Запрос к gold](../guides/query-gold.md#query-steps). `make trino` для анализа не открывайте: он подключает каталог `lake` с правом записи.
5. Открыть Superset (витрины и бизнес-цифры, [дашборд Marketplace](../data/dashboard.md)) и Grafana (здоровье конвейера и свой дашборд `Marketplace` за всю историю, его числа с Superset не сравнивать, см. [дашборд Grafana с тем же именем](../data/dashboard.md#the-grafana-dashboard-with-the-same-name)), если их профили подняты.
6. Только потом решать, нужна ли запись, и идти по уровню 2 по одной команде.

Незнакомый термин ищите в [глоссарии](glossary.md).

## Источники { #sources }

- [README, Quick start](../../../README.md#quick-start)
- [OPERATIONS, Daily commands](../../../OPERATIONS.md#daily-commands)
- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [README, Limits and security](../../../README.md#limits-and-security)
- [OPERATIONS, Failure scenarios](../../../OPERATIONS.md#failure-scenarios)
- [OPERATIONS, Backup](../../../OPERATIONS.md#backup)
- [evidence, Not proven yet](../../../docs/evidence.md#not-proven-yet)
