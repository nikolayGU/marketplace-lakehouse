# S3. Факты для руководств «обновить версию компонента» и «сменить секрет», логи, дозаливка, Compose

Разведка 08.12.2026, только чтение, ветка `study/handbook`. Репо и стенд не менялись, `.env` не
читался. Отчёт записан оркестратором по сообщению `scout` (свою запись в файл агент не сделал).
Ф это факт, В вывод, Г гипотеза. Инструкций, адресованных агенту, в прочитанном не встретилось.

## 1. Обновление версии (A2-12)

Ф. Где закреплены версии.

- Образы реестра в `docker/compose.yaml` в виде tag@sha256: postgres:17 (`:59`, `:503`),
  apache/kafka:4.3.1 (`:87`), lakekeeper catalog v0.13.6 (`:227`, `:249`), trinodb/trino:483
  (`:460`), prom/prometheus v3.14.0 (`:612`), grafana 13.2.2 (`:634`), kafka-exporter v1.10.0
  (`:666`), postgres-exporter v0.17.1 (`:688`), statsd-exporter v0.28.0 (`:713`), kafka-ui v1.3.0
  (`:869`).
- Образы `lakehouse/*` собираются локально, у них `pull_policy: never`. Digest стоит в `FROM`:
  `streaming/Dockerfile:1` (apache/spark:3.5.9-java17-python3), `airflow/Dockerfile:3`
  (apache/airflow:3.3.2-python3.12), `docker/connect/Dockerfile:1` (debezium/connect:3.5),
  `docker/superset/Dockerfile:7` (superset:6.1.0), `oltp/Dockerfile:1`,
  `docker/minio/Dockerfile:10,60`.
- Jar-ы Spark в `streaming/Dockerfile:15-21`: iceberg-spark-runtime-3.5_2.12 1.11.0,
  spark-sql-kafka-0-10_2.12 3.5.9, spark-token-provider-kafka 3.5.9, kafka-clients 3.4.1,
  commons-pool2 2.11.1, hadoop-aws 3.3.4, aws-java-sdk-bundle 1.12.262. Проверка `sha1sum -c`
  против Maven Central (`:25`). pip в `streaming/Dockerfile:28-30`.
- Airflow: `airflow/Dockerfile:7-8` pip с `--constraint` базового образа (pydantic-settings
  2.15.0, trino 0.339.0, psycopg 3.3.5); `airflow/Dockerfile:15` dbt-core 1.10.23, dbt-trino
  1.10.4, dbt-adapters 1.24.5, dbt-common 1.39.0 в отдельном venv.
- Superset: pip в `docker/superset/Dockerfile` (trino 0.340.0, fastmcp 3.4.11, psycopg2-binary
  2.9.9) и `docker/superset/constraints.txt`.
- Хост: `pyproject.toml:16-17` (`dbt-core>=1.10,<1.11`, `dbt-trino>=1.10,<1.11`) и `uv.lock`.
- Actions: `owner/repo@<sha> # vX.Y.Z`, например `.github/workflows/smoke.yml:22`.
- `OPERATIONS.md:844-848`: «Every registry image and every `FROM` is
  `name:tag@sha256:<digest>`... `test_pinning.py` fails on a tag alone». `OPERATIONS.md:850-852`:
  команды, чтобы увидеть работающий образ (`docker inspect -f '{{json .ImageManifestDescriptor}}'`,
  `docker image ls --tree`).
- `docs/supply-chain.md`, раздел Pinned images: «Changing a version: edit the tag and the digest
  together»; digest скачанного образа через `docker image inspect --format '{{json .RepoDigests}}'`,
  иначе `docker buildx imagetools inspect`; для action `gh api
  repos/<owner>/<repo>/git/ref/tags/<tag>`; «no Dependabot, no Renovate: updates are by hand»;
  «Another base image means other numbers there; pip stops the build if they disagree». Раздел
  «Not covered»: jar только по sha1, CVE-сканирования нет, `--require-hashes` нет.

Ф. Что требует `tests/unit/test_pinning.py` (13 тестов): образы compose по digest (`:77`), compose
собирает всё, что не закрепил (`:89`), образы `lakehouse/*` не тянутся (`:103`), базы Dockerfile по
digest (`:128`), пакеты pip в Dockerfile по версии (`:161`), actions по коммиту с версией в
комментарии (`:194`), один action это один коммит во всех workflow (`:205`), promtool из того же
образа Prometheus (`:216`), `docker run` в Makefile на закреплённом или локальном образе (`:274`),
сервисы workflow по digest (`:301`). Соседние: `test_minio_image.py`, `test_workflows.py`,
`test_makefile.py`, `test_compose.py`, `test_airflow_env.py`, `test_spark_jvm.py`.

Ф. Образец `6e114af`: «infra: minio and mc built from the pinned source, no registry serves them
(adr-026)», 10 файлов. Это замена источника образа, а не подъём тега. Ближайшие: `8fafdbb` (все
образы закреплены по digest), `a21020a` (раннер CI, uv, actions).

Не проверено: есть ли коммит, который только поднимает тег (`git log -S"catalog:v0.13.6"
--oneline -- docker/compose.yaml`).

Ф. Связки версий.

- Spark 3.5.9, Scala 2.12, Iceberg runtime 1.11.0: `streaming/Dockerfile:1,15-21`,
  `streaming/README.md:5`, `DECISIONS.md:100-102` (ADR-006), `README.md:59-60`. Имена jar несут
  `3.5`, `_2.12`, `3.5.9`. Почему kafka-clients 3.4.1, в документах не найдено.
- Lakekeeper 0.13.6: `DECISIONS.md:85` («an image cannot be rolled back after it migrated the
  schema»), `OPERATIONS.md:352`. Образы `lakekeeper-migrate` (`compose.yaml:227`) и `lakekeeper`
  (`:249`) должны иметь один digest.
- dbt-trino: версия дублируется в `pyproject.toml:16-17` и `airflow/Dockerfile:15`. Совместимость
  с Trino 483 в репо не записана.
- Airflow 3.3.2: тег базы и `apache-airflow==3.3.2` в `airflow/Dockerfile:3,7`; провайдеры через
  constraints базового образа; версия в `docker/airflow/airflow.env:1`.
- Версии дублируются в документах: `README.md:57-64`, `ARCHITECTURE.md:177-181`,
  `OPERATIONS.md:302`.

Ф. Проверки после обновления: `make check` (`Makefile:157`), `make test-spark` (`:167`),
`make dags-check` (`:175`), `make dbt-parse` (`:205`), `make alerts-test` (`:150`), `make verify`.
CI `.github/workflows/ci.yml`: compose config (`:72-73`), сборка Dockerfile-ов (`:84-88`),
test-spark (`:131`), dags-check (`:155`). Smoke `.github/workflows/smoke.yml`: вручную или по cron
`0 3 * * 1`; холодная сборка, `make bootstrap`, `replay-burst SECONDS=60`, `make verify`.

Ф. Пересоздание: `make start` это `compose --profile core --profile query up -d --build
spark-bronze kafka-connect trino` (`Makefile:36-37`); остальные профили `make up PROFILE=...`
(`:39-43`), `make down PROFILE=` (`:45-46`). Откат: общей процедуры нет; для MinIO «whole compose
block from git» (`DECISIONS.md:469`); образ Lakekeeper после миграции схемы откатить нельзя
(`DECISIONS.md:85`). В `.github/` только `workflows/`.

В. Единой процедуры обновления в репо нет: есть механика пина, тесты и проверки по отдельности.

## 2. Смена секрета (A2-11)

Ф. `make secrets` (`Makefile:13-14`) запускает `scripts/make_env.py`. `scripts/make_env.py:1-6`:
заменяет каждый `change_me`; «An existing .env is never rewritten: regenerating secrets would lock
the running containers out of their own volumes (postgres passwords, minio keys)»; в существующий
`.env` только дописываются отсутствующие ключи.

Ф. Секреты в `.env.example`: `OLTP_PASSWORD`, `DEBEZIUM_PASSWORD`, `META_PASSWORD`,
`LAKEKEEPER_ENCRYPTION_KEY`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `AIRFLOW_FERNET_KEY`,
`AIRFLOW_JWT_SECRET`, `AIRFLOW_API_SECRET_KEY`, `GRAFANA_ADMIN_PASSWORD`, `SUPERSET_SECRET_KEY`,
`SUPERSET_ADMIN_PASSWORD`. Комментарий у ключа Lakekeeper: «never change it afterwards». Паролей
Kafka и Trino нет (аутентификации нет, имя пользователя Trino это метка). Отдельного пользователя
базы у Superset нет: `SUPERSET_DATABASE_URI` строится из `META_USER` и `META_PASSWORD`
(`compose.yaml:38`).

Ф. Где потребляется и где остаётся в состоянии.

| Секрет | Потребители | Где остаётся после первого запуска |
|---|---|---|
| `OLTP_PASSWORD` | `postgres-oltp` (`compose.yaml:66-67`), `oltp-replayer` (`:436`), `postgres-exporter` (`:691`), Airflow | роль в томе `postgres_oltp`; `POSTGRES_PASSWORD` действует только на пустом томе |
| `DEBEZIUM_PASSWORD` | `postgres-oltp` (`:68-69`), `oltp/init/01-debezium.sh:9` (initdb, один раз), `connect/register.sh:58` | роль в томе и конфиг коннектора в топике `connect-configs` (`OPERATIONS.md:347-349`) |
| `META_PASSWORD` | `postgres-meta` (`:506-507`), Lakekeeper (`:234`), Superset (`:38`), Airflow (`airflow.env`) | роль в томе `postgres_meta` |
| `S3_ACCESS_KEY`, `S3_SECRET_KEY` | MinIO root (`:183-184`), `minio-init` (`:214-215`), Spark (`:31-32`), `lakekeeper-bootstrap` (`:287-288`), Trino (`:478-479`) | warehouse Lakekeeper: `scripts/lakekeeper/bootstrap.sh:70-72` кладёт ключи в каталог, там они зашифрованы (`docs/evidence.md:520-528`) |
| `LAKEKEEPER_ENCRYPTION_KEY` | `compose.yaml:236` | база `lakekeeper`; «The key never changes once a warehouse exists» (`docs/evidence.md:520-528`) |
| `AIRFLOW_FERNET_KEY` | `docker/airflow/airflow.env:10`, три контейнера Airflow | шифрует соединения и переменные в базе `airflow` |
| `AIRFLOW_JWT_SECRET`, `AIRFLOW_API_SECRET_KEY` | `docker/airflow/airflow.env:14,16`; «must be the same in all three» (`:1-2`) | нигде: это подписи |
| `SUPERSET_SECRET_KEY` | `compose.yaml:37`, `docker/superset/superset_config.py:7` | шифрует данные в базе Superset |
| `SUPERSET_ADMIN_PASSWORD` | `compose.yaml:774,809`, `docker/superset/init.sh:13-19` | админ создаётся, только если его нет |
| `GRAFANA_ADMIN_PASSWORD` | `compose.yaml:637` | Г: Grafana может хранить пароль в своей базе, том не проверен |

Ф. Документы: `README.md:143-158` (общие учётные записи; пароль Debezium виден открытым текстом
через REST API Kafka Connect), `OPERATIONS.md:905-907` (копия `.env` вне репо).

В. «Изменить `.env` и пересоздать контейнеры» хватает только для `AIRFLOW_API_SECRET_KEY` и
`AIRFLOW_JWT_SECRET` (все три контейнера Airflow сразу). Для остальных мало: пароль роли в томе
(`OLTP`, `META`, `DEBEZIUM`: нужен `ALTER ROLE`, это ручной DDL и «ок» владельца; у Debezium ещё
повторная регистрация коннектора без касания слота), ключи S3 в warehouse Lakekeeper, ключ
шифрования менять нельзя, Fernet и ключ Superset шифруют данные в базах. Процедуры смены секрета
в репо нет.

Не проверено: обновляет ли повторный `scripts/lakekeeper/bootstrap.sh` ключи S3 существующего
warehouse; ключи S3 в `docker/trino/etc/catalog/*.properties`; тома Grafana и Airflow; поиск слова
`rotat` по документам.

## 3. Минимальная версия Compose (A2-17)

- Ф. На хосте `Docker Compose version v5.5.1`.
- Ф. `required: false` стоит в `depends_on` (длинный синтаксис): `docker/compose.yaml:359,362,365`,
  `:405,408`, `:465,468`, `:534`, `:675`, `:698`, `:766-771`, `:801-804`, `:842`; причина в
  комментарии `:670`. `README.md:71-73` версию Docker и Compose не называет.
- Ф. Используются `profiles`, `condition: service_healthy` и `service_completed_successfully`,
  якоря и `x-` блоки, `${VAR:?msg}`, `pull_policy`, `deploy.resources.limits`, именованный
  контекст сборки `contracts`. Не используются `include`, `develop`, `extends`, `!reset`,
  `!override`.
- Г. `required: false` поддержан с Compose 2.20.0: по памяти, подтверждения из документации
  получить не удалось. В руководстве писать с пометкой «не проверено».

## 4. Логи (A2-15)

- Контейнер: `make logs S=<сервис>` это `compose logs -f --tail=200 $(S)` (`Makefile:51-52`;
  `OPERATIONS.md:144,203,222`).
- Ротация: `docker/compose.yaml:12-15` `x-logging` json-file, `max-size: "20m"`, `max-file: "3"`,
  через `x-common` (`:20`) и явно у разовых сервисов; `docs/runbooks/disk-full.md:23`. Покрыт ли
  каждый сервис, не проверено.
- Airflow: логи задач в UI; без `AIRFLOW_API_SECRET_KEY` «the UI shows no task log»
  (`OPERATIONS.md:533`, `docker/airflow/airflow.env:15-16`). Папка логов на диске не проверена.
- Spark UI (`OPERATIONS.md:67-71`): 4040 bronze, 4041 метрики bronze, 4042 silver на время
  `make silver`, 4043 orders_per_minute.
- Kafka Connect: порт 8083 (`OPERATIONS.md:63`), `make connector-status` (`Makefile:118`),
  `make logs S=kafka-connect`.
- Smoke CI при сбое: артефакт `smoke-logs`, последние 200 строк каждого сервиса
  (`OPERATIONS.md:836`).

## 5. Дозаливка (A2-14)

- `OPERATIONS.md:204-206`: `make cdc-snapshot` (все таблицы) или `make cdc-snapshot
  TABLES="shop.orders"` перечитывает источник в топики, не трогая слот (ADR-019).
- `OPERATIONS.md:244-247`: события карантина не повторяются; ключ, которого нет в silver, придёт со
  следующим изменением или через `make cdc-snapshot TABLES=shop.<table>`; ключ, который в silver
  есть, догоняется только следующим потоковым изменением («a snapshot never beats a streamed
  LSN»); delete из карантина правится руками с согласованием.
- `Makefile:115`, `connect/snapshot.sh:1-3`: incremental snapshot через сигнальную таблицу, строки
  приходят как `op=r`; неизвестная таблица отвергается (`:20-22`). `DECISIONS.md:248` (ADR-019).
- `DECISIONS.md:558-563`: мягко удалённый заказ оставляет старые даты в `mart_daily_sales` «until
  `--full-refresh`. Recovery is a rebuild from silver».
- `handbook/docs/guides/add-dbt-model.md:41` (шаг 9): `dbt build ... --select mart_daily_sales
  --full-refresh`; `make dbt-build` флаг не передаёт (`Makefile:208-209`). `dbt/README.md:17-20`.
- Airflow: у всех пяти DAG `catchup=False`, `start_date=datetime(2026, 10, 1)`:
  `dq_checks.py:72-73` (`*/15 * * * *`), `dbt_build.py:16-17` (по Asset), `silver_upsert.py:31-32`
  (`*/5 * * * *`), `iceberg_maintenance.py:37-38` (`30 3 * * *`), `iceberg_orphans.py:31-32`
  (`0 4 * * 0`).
- В. Дозаливки по датам средствами Airflow нет. Источник дозаливается только `make cdc-snapshot`,
  gold пересборкой dbt из silver, карантин не повторяется.
- Не проверено: параметры периода у DAG (`grep -n "params\|logical_date\|data_interval"
  airflow/dags/*.py`).
