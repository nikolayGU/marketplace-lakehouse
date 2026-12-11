# V2-builders: повторная приёмка, инженеры (пакет 23, P09, часть Д), 11.12.2026

Ветка `study/handbook`, HEAD `ea04686`, предмет: правки в индексе (`git diff --cached`), файлы из
брифа. Отчёты R13, R14 и E5-E13 считались данными, всё сверено по коду. Только чтение.

## 1. Статус находок R13 и R14

| находка | статус | где теперь (file:line) | замечание |
|---|---|---|---|
| R13-01 | закрыта в границах пакета | `docs/runbooks/airflow-dag-failed.md:30-38` | «The model of the failed test is already rebuilt ... only its children keep the previous snapshot», ссылка `docs/failure-scenarios.md:432` (`rebuilt`) верна. Потомки `fct_orders` сверены: `ref('fct_orders')` есть в `fct_order_items.sql`, `mart_daily_sales.sql`, `mart_delivery_sla.sql`, `mart_seller_performance.sql`. `dbt_build` запускает именно `dbt build` (`airflow/dags/dbt_build.py:28` (`build`)). Оборот в `docs/interview-notes.md` и `dbt/tests/assert_chaos_break_test.sql` не правился, это решение оркестратора: их нет в `git diff --cached --stat` |
| R13-02 | закрыта | `handbook/docs/guides/add-source-table.md:44`, `:56`, `.ru.md:44`, `:56` | тест `tests/unit/test_envelope.py:62` и фикстура в шаге 4. Тест требует одну фикстуру на таблицу и все op (`test_envelope.py:65-66`), имя файла роли не играет (`FIXTURES = sorted(FIXTURE_DIR.glob("*.json"))`, `:18`). Ссылка на шаг 13 неточна, см. N10 |
| R13-03 | закрыта | `add-source-table.md:43`, `:58` | все шесть литералов сверены (`test_chaos_silver_kill.py:225,226,384,425,448,455`) и `scripts/chaos/silver-kill.sh:200` (`7/7`). В шаблон добавлен `7/7`. Повтор команды дал `155` строк в `87` файлах, как на странице |
| R13-04 | закрыта | `add-source-table.md:58` | риск заменён результатом прогона от 2026-12-11. `tests/unit/test_verify_script.py:61` это `echo 7; exit 0 ;;` |
| R13-05 | закрыта | `add-source-table.md:45`, `:75` | `test_reconcile_postgres.py:206` без фикстуры `conn`; skip только через фикстуру (`:136` (`pytest.skip`)) |
| R13-06 | закрыта | `add-source-table.md:54` | `tests/unit/test_contracts.py:23` (`numeric\((\d+), (\d+)\)`); `make lint` проверяет `oltp/migrations` (`Makefile:144` (`sqlfluff lint oltp/migrations`)). LT01 взят из прогона R13, я его не повторял |
| R13-07 | закрыта | `add-source-table.md:56` | `streaming/spark_jobs/contracts.py:86` (`disagree`). Форма примера совпадает с `contracts/silver/orders.json:14` |
| R13-08 | закрыта | `handbook/docs/guides/add-dag.md:5`, `:49-59`, `.ru.md` те же строки | все ссылки сверены: `silver_upsert.py:30`, `test_dags.py:963-967`, `DECISIONS.md:117`, `:189`, `alerts.yml:91` (`> 900`), `silver-kill.sh:6`, `:116`. Повтор git grep дал `60` строк в `36` файлах. Пауза и снятие ссылаются на шаги 2 (`:37`) и 12 (`:47`), в них это есть |
| R13-09 | закрыта | `handbook/docs/guides/add-dbt-model.md:11`, `.ru.md:11` | «Not proven: not run on the stand» на месте. Старая фраза «Only `make dbt-parse` writes nothing» теперь ей противоречит, см. N9 |
| R13-10 | закрыта | `handbook/docs/operations/on-call.md:63` («Four paths»), `:69`; `.ru.md:63`, `:69` | в строке неточность про «every table», см. N8 |
| R13-11 | закрыта | `airflow-dag-failed.md:35-37` | запрос проверен на стенде через `lake_ro`, вывод ниже совпал с текстом |
| R13-12 | закрыта | `handbook/docs/guides/add-column.md:29`, `.ru.md:29` | `handbook/tests/test_gold_columns_described.py:53` (`test_real_repo_gold_columns_described`). Тест идёт в `./build.sh --check` (`handbook/build.sh:165-167`, `pytest ... handbook/tests`) и не идёт в `make test` (`Makefile:155` (`pytest tests/unit`)) |
| R13-13 | закрыта | `handbook/docs/engineering/conventions.md:59` | «Every third-party action» |
| R14-01 п. 1 | закрыта | `docs/runbooks/containers.md:69-79` | раздел есть, починка только с «ок» (`:79`). Неточности см. N4, N5 |
| R14-01 п. 2 | закрыта | `docs/runbooks/dq-checks.md:16` | якорь `#after-a-host-or-docker-desktop-restart` есть (`containers.md:69`) |
| R14-01 п. 3 | закрыта с новой ошибкой | `on-call.md:37-42`, `.ru.md:37-42` | блок есть, но вывод про «Airflow не гоняет DAG» неверен, см. N1 |
| R14-01 п. 4 | не правилась (решение оркестратора) | `scripts/report.sh` | `scripts/report.sh` не в индексе |
| R14-02 | закрыта по предложению | `rotate-secret.md:61`, `:90`, `.ru.md:61`, `:90` | то же верно и для `META_PASSWORD`, а этого нет, см. N2 |
| R14-03 | закрыта | `rotate-secret.md:61`, `:66`, `:74-75` | `\password` вместо `ALTER ROLE`, прямая проверка через `pg_stat_replication`. `make psql` входит как `OLTP_USER` (`Makefile:84`), то есть `POSTGRES_USER` образа, суперпользователь: `backend_start` ему виден |
| R14-04 | закрыта | `rotate-secret.md:66`, `:76`, `.ru.md` те же | живой Prometheus: `pg_up` = `1`, `lakehouse_slot_retained_bytes{slot_name="shop_slot"}` есть |
| R14-05 п. 1 | закрыта | `containers.md:49-59`, `on-call.md:27` | маппинг цель → алерты (`containers.md:54-59`) сверен с `prometheus.yml:10-33` и выражениями `alerts.yml`. Неточность в строке `statsd-exporter` (`:55`), см. N7. Ссылки на перезапуск хоста в строке `postgres-exporter` нет (было в предложении R14), но раздел есть рядом |
| R14-05 п. 2 | закрыта | `containers.md:61-64`, `on-call.md:42` | `grep pg_up observability/prometheus/alerts.yml` ничего не находит, «no rule» верно |
| R14-05 п. 3 | не правилась (решение оркестратора) | `alerts.yml` | |
| R14-06 | закрыта | `upgrade-component.md:42-46`, `:57`, `:91`, `.ru.md` те же | все ссылки верны. Для необратимой команды нет отдельного согласования и формы для стенда, см. N3 |
| R14-07 | закрыта | `upgrade-component.md:83` | |
| R14-08 | закрыта | `upgrade-component.md:41` | `streaming/Dockerfile:6` («Kafka and pool versions follow spark-sql-kafka 3.5.9's pom») |

## 2. Новые находки

| # | серьёзность | файл:строка | что не так | доказательство file:line | предложение правки |
|---|---|---|---|---|---|
| N1 | средняя | `handbook/docs/operations/on-call.md:40`, `.ru.md:40` | «`DqChecksStale` with `cause="gone"` together with `FreshnessAbove15m` means Airflow is not running the DAGs». Обе метрики шлёт только `dq_checks`, так что пара значит, что не отчитывается `dq_checks`. Это бывает при его паузе, красной задаче, остановленном планировщике, лежащем `statsd-exporter` или незагруженном DAG. `silver_upsert` при этом может работать. Формулировка пришла из предложения R14-01 | `airflow/dags/dq_checks.py:159` (`lakehouse.silver_lag_seconds`), `:440` (`lakehouse.dq.last_run_timestamp_seconds`); `observability/prometheus/alerts.yml:101` (`absent(lakehouse_silver_lag_seconds)`, `cause: unknown`), `:123` (`absent(lakehouse_dq_last_run_timestamp_seconds)`, `cause: gone`) | «...значат, что `dq_checks` не отчитывается: обе метрики шлёт он (`airflow/dags/dq_checks.py:159` (`silver_lag_seconds`)). Сначала шаг 1 [dq-checks](...): пауза, планировщик; DAG нет в списке: после перезапуска хоста это пустые папки, см. ...». По строке на язык |
| N2 | средняя | `handbook/docs/guides/rotate-secret.md:90` (таблица), `:60` (шаг 6), `.ru.md` те же | Пересоздание при `make start` названо только для `DEBEZIUM_PASSWORD` и `OLTP_PASSWORD` (`postgres-oltp`). `META_PASSWORD` из шага 6 тоже стоит в окружении `postgres-meta`, а тот входит в цепочку зависимостей `make start`. Тогда следующий `make start` пересоздаст базу метаданных Airflow, Lakekeeper и Superset. Это вывод по коду, как и R14-02, на стенде не проверено | `docker/compose.yaml:507` (`POSTGRES_PASSWORD: ${META_PASSWORD}`); `depends_on`: `spark-bronze` (блок `:302`) → `lakekeeper-bootstrap` (`:274`) → `lakekeeper` (`:247`) → `lakekeeper-migrate` (`:226`) → `postgres-meta`; `Makefile:37` (`spark-bronze`) | Строка таблицы: «`DEBEZIUM_PASSWORD`, `OLTP_PASSWORD` или `META_PASSWORD` ... пересоздаёт `postgres-oltp` или `postgres-meta` (`docker/compose.yaml:507` (`META_PASSWORD`))». В шаге 6 одна фраза: «следующий `make start` пересоздаст и саму базу, включите в окно шага 1», с пометкой «вывод по коду» |
| N3 | средняя | `handbook/docs/guides/upgrade-component.md:44`, `:81-86`, `.ru.md` те же | Необратимая `kafka-features.sh upgrade` пишет `metadata.version` кластера на стенде, но в разделе «What writes data and who approves» её нет. Согласование даёт только общая строка «A change ... of Kafka ... Agree it». К тому же команда дана в форме документации (`bin/...`, `<host>`), а в образе стенда путь `/opt/kafka/bin` | документация Kafka (context7, `/apache/kafka`, `docs/getting-started/upgrade.md`): «finalize the upgrade by running `bin/kafka-features.sh ... upgrade --release-version 4.4`», «a downgrade is only possible if there are no metadata changes in the versions between»; `Makefile:90` (`/opt/kafka/bin/kafka-topics.sh`) | Пункт в «What writes data»: «`kafka-features.sh upgrade` меняет версию метаданных кластера без отката; отдельное «ок» владельца платформы данных после проверки на копии». Форма для стенда: `docker compose --env-file .env -f docker/compose.yaml exec kafka /opt/kafka/bin/kafka-features.sh --bootstrap-server localhost:9092 upgrade --release-version <x.y>` с пометкой «не запускалось на стенде» |
| N4 | низкая | `docs/runbooks/containers.md:72` | «Containers that mount a single file stop with `Exited (127)`» дано как правило. Файлы монтируют и другие долгоживущие сервисы, а записан только `postgres-exporter`. Гипотеза: остальные тогда не упали | `docker/compose.yaml:154` (`metrics.yaml`, kafka-connect), `:716` (`mapping.yml`, statsd-exporter), `:777` (`superset_config.py`), `:694` (`queries.yaml`, postgres-exporter); в данных R14 после перезапуска «Up 9 days» у всех, кроме трёх | «A container that mounts a single file can stop with `Exited (127)` (seen: `postgres-exporter`)» |
| N5 | низкая | `containers.md:77` | В списке монтирований папок нет `trino` и папки дашбордов Grafana | `docker/compose.yaml:483` (`./trino/etc:/etc/trino`), `:645` (`dashboards`) | добавить `docker/compose.yaml:483` (`trino`) и `:645` (`dashboards`) или написать «for example» перед списком |
| N6 | низкая | `containers.md:61-64`, `on-call.md:42`, `.ru.md:42` | «No rule watches `pg_up`» верно, но готовый ручной сигнал не назван: healthcheck контейнера ищет `pg_up 1`, и без входа в базу `make status` покажет `postgres-exporter` как unhealthy | `docker/compose.yaml:701` (`grep -q '^pg_up 1'`) | полстроки: «`make status` покажет его `unhealthy` (`docker/compose.yaml:701` (`pg_up`))» |
| N7 | низкая | `containers.md:55` (строка `statsd-exporter`) | «keep their last value for an hour, then their `absent` rules fire»: порядок неверен. При неудачном scrape серии помечаются stale, `absent()` истинен сразу, правила `gone` и `unknown` срабатывают через `for: 15m`. `last_over_time[1h]` держит значение до часа, то есть оба правила идут параллельно. `SilverGoldNotCompared` и `GoldStaleAtRest` тоже на `last_over_time(...[1h])` и первый час не молчат. Поведение staleness это гипотеза по документации Prometheus, context7 не спрашивал | `alerts.yml:101-102` (`absent(...)`, `for: 15m`), `:123-124`; выражения `SilverGoldNotCompared`, `GoldStaleAtRest`: `last_over_time(...[1h])` | «... their `absent` rules fire after 15 minutes, while the `last_over_time` rules keep the last value up to an hour; `SilverGoldNotCompared`, `GoldStaleAtRest` go silent after that hour» |
| N8 | низкая | `on-call.md:69`, `.ru.md:69` | 1) «Each run of `dbt_build` replaces every table of `lake.gold`»: `mart_daily_sales` инкрементальная, а staging и intermediate это view. Строка начинается с «every other mart», так что вывод верен, неточна только фраза. 2) «A column filled ... by an `UPDATE` reaches gold this way»: `dbt_build` сам идёт по Asset silver, ручной запуск не нужен, а старые даты `mart_daily_sales` так не пересчитаются | `dbt/models/marts/mart_daily_sales.sql:5` (`incremental`); `dbt/dbt_project.yml:22` (`view`), `:24` (`view`); `tests/unit/test_dags.py:842` (`Asset(SILVER_ASSET_NAME)`) | «replaces every table model except the incremental `mart_daily_sales`»; «reaches the table marts with the next `dbt_build`, which runs on the silver Asset; old days of `mart_daily_sales` need the row above» |
| N9 | низкая | `handbook/docs/guides/add-dbt-model.md:11`, `.ru.md:11` | «Only `make dbt-parse` writes nothing», а следующая фраза добавляет `dbt show`, который тоже ничего не пишет | та же строка | «Of the build commands only `make dbt-parse` writes nothing» или «`make dbt-parse` and `dbt show` write nothing» |
| N10 | низкая | `add-source-table.md:56`, `.ru.md:56` | «replace yours with a record read from the topic after the first live run (step 13)»: фикстура `<table>_c.json` это запись с `op: c`, её даёт писатель шага 12. `make cdc-snapshot` шага 13 даёт `op: r` | `add-source-table.md:64` (шаг 12, writer), `:65` (шаг 13, `cdc-snapshot`); `tests/unit/test_envelope.py:72-76` (incremental read: `op` `r`) | «after step 12, replace it with an `op: c` record read from the topic» |
| N11 | низкая | `upgrade-component.md:45`, `.ru.md:45` | ссылка на сценарий 8 без якоря, хотя на соседних есть; «15 restarts in 6 minutes»: перезапуски шли с 17:10:24 по 17:15:10, около 5 минут простоя в 6 | `docs/failure-scenarios.md:383` (`### 8. Kafka down for 6 minutes`), `:394-395` (`17:10:24`, `17:15:10`) | `failure-scenarios.md#8-kafka-down-for-6-minutes`; «15 restarts during the 6 minute stop» |
| N12 | низкая | `containers.md:74`, `add-dag.ru.md:53`, `:58`, `on-call.md:69` | стиль: дата «11.12.2026» в английском runbook, рядом ISO (`airflow-dag-failed.md:37` «Checked 2026-12-11»); в ru «11.12.2026» (`add-dag.ru.md:58`) против «на 2026-12-11» (`add-source-table.ru.md:58`); «увидите его отказ» (`add-dag.ru.md:53`) звучит коряво; `OPERATIONS.md:449` без слова-якоря, хотя у остальных новых ссылок строки оно есть | те же строки | ISO-даты; «убедитесь, что он падает»; `OPERATIONS.md:449` (`trigger`) |

## 3. Проверено и чисто

- rotate-secret: все ссылки шагов 7 и 12, таблиц Checks и What writes верны по строке и слову:
  `docker/compose.yaml:66-69`, `:129-132`, `:700`; `Makefile:36`, `:83`, `:118`;
  `connect/register.sh:62` (комментарий `PUT upserts`), `:72` (`"RUNNING RUNNING"`);
  `docs/failure-scenarios.md:84` (`walsender`); `alerts.yml:23`. Якорь
  `failure-scenarios.md#5-postgresql-restart` соответствует `### 5. PostgreSQL restart` (`:286`), а форма
  `../../../docs/...` встречается и на других страницах (`architecture/runtime.md:41`). Init-скрипт
  создаёт роль только на пустом томе (`oltp/init/01-debezium.sh:2` (`Runs once`)). Метрика и метка
  совпадают с `observability/postgres-exporter/queries.yaml:3-13` (`lakehouse_slot`, `slot_name`).
  Пары ru и en совпадают по смыслу. Пометки «не проверено на стенде» и «гипотеза» стоят там, где
  факт выведен из кода.
- Живой Prometheus (GET): `curl -s -G 127.0.0.1:9090/api/v1/query --data-urlencode 'query=pg_up'` →
  `{"__name__":"pg_up","instance":"postgres-exporter:9187","job":"postgres-exporter"},"value":[...,"1"]`;
  тот же запрос `lakehouse_slot_retained_bytes{slot_name="shop_slot"}` → серия, `"324608"`.
- upgrade-component: `docker/compose.yaml:87` (`apache/kafka:4.3.1`), `:130`, `:313` (`kafka` в
  `depends_on`), `:669` (`--kafka.version=4.0.0`); `streaming/Dockerfile:6`, `:18`;
  `docker/connect/Dockerfile:1` (`debezium/connect:3.5`); `handbook/docs/learn/04-kafka.md:153`
  (`"version":"4.2.0"`); `docs/failure-scenarios.md:386`, `:397`; `Makefile:37`, `:39`. Текст про
  `kafka-features.sh` и про откат метаданных совпадает с документацией Kafka (context7). Пары
  совпадают. Kafka-пункт стоит в разделе Rollback (`:91`) и в перечне пересоздаваемых (`:83`).
- add-dag: подраздел `{ #change-the-schedule-of-an-existing-dag }` в ru совпадает с якорем en.
  Якоря ADR-007 и ADR-011 совпадают с заголовками `DECISIONS.md:112`, `:166`.
- containers.md: `scripts/report.sh:26-52` это функция `stopped_containers`, она читает только имя,
  политику, состояние и код выхода (`:29-30`). Подсказка `docker start <name>` совпадает с
  `report.sh:49`. Пути `docker/compose.yaml:538`, `:539`, `:618`, `:644` и цели `ls /opt/airflow/dags`
  (`:597`), `ls /opt/dbt` (`:572`) верны. Починка только с «ок» владельца (`:79`).
- airflow-dag-failed, п. 4: `select committed_at from gold."fct_orders$snapshots" order by 1 desc
  limit 3` через `docker exec lakehouse-trino-1 trino --catalog lake_ro --execute ...` вернул
  `"2026-11-20 20:28:20.248 UTC"`, `"2026-11-20 20:12:54.278 UTC"`, `"2026-11-12 14:14:25.997 UTC"`, как
  в тексте.
- on-call: «Four paths» в en и «четыре пути» в ru; `dbt/dbt_project.yml:20` (`replace`), `:26`
  (`table`); `OPERATIONS.md:449` содержит `airflow dags trigger dbt_build`; ADR-015 и ADR-023 про
  Alertmanager (`DECISIONS.md:23`, `:31`); якорь `containers.md#scrapetargetdown` есть (`:33`).
- change-handbook: `handbook/tests/test_guides.py:277` это `def guide_problems`; описание правила
  `test_data_refs.py` совпадает с его docstring (`handbook/tests/test_data_refs.py:2-15`).
- Длинного тире в добавленных строках моих файлов нет: `git diff --cached -U0 -- <файлы> | grep '^+' |
  grep -cP '\x{2014}'` → `0`. `git diff --cached --check` по `docs/runbooks`, `handbook/docs/{guides,operations,engineering}` ничего не выводит.
- Тесты ссылок справочника: `uv run --offline pytest -p no:cacheprovider handbook/tests/test_guides.py
  handbook/tests/test_facts_refs.py -q` → `78 passed in 4.04s`.
- Опасные шаги в новом тексте согласуются: пауза и смена расписания (`add-dag.md:59`), `docker
  restart`/`docker start` (`containers.md:79`), ручной `dbt_build` (`on-call.md:69`), пересоздание
  `postgres-oltp` (`rotate-secret.md:90`). Исключение: N3.

## 4. Не проверено

- Что Debezium после `PUT` приходит новым walsender и что `backend_start` виден в
  `pg_stat_replication`: psql бриф запрещает. Команда: `make psql`, затем `select usename, backend_start
  from pg_stat_replication`.
- POST-форма `curl ... --data-urlencode` без `-G`, как на странице: я проверял только GET. Команда:
  `curl -s 127.0.0.1:9090/api/v1/query --data-urlencode 'query=pg_up'`.
- Пересоздание зависимостей при `make start` (R14-02, N2, шаг 8 upgrade): только по коду. Проверка на
  копии стенда: сменить значение в `.env` копии, `make start`, затем `docker ps --format '{{.Names}}
  {{.Status}}'`.
- Гипотеза к шагу 12 rotate-secret: экспортёр, который ещё не пересоздан, может держать в пуле
  соединение со старым паролем, и тогда `pg_up` = 1. Проверка на копии: сменить пароль роли, не
  пересоздавать экспортёр, прочитать `pg_up`.
- LT01 у sqlfluff на `numeric(12,2)` (R13-06): берётся из прогона R13. Команда: `uv run sqlfluff lint
  <копия миграции с numeric(12,2)>` в scratchpad.
- `dbt show` без записи: только документация (R13). Команда: `cd dbt && uv run dbt show --profiles-dir .
  --target dev --select fct_orders --limit 5`.
- Staleness при неудачном scrape (N7). Команда: context7 `/prometheus/docs` «staleness failed scrape»
  или promtool-тест в копии `alerts_test.yml`.
- `docker exec ... ls` из `containers.md:77` не запускался: бриф запрещает docker.
- Падают ли с `Exited (127)` другие контейнеры с монтированием файла (N4). Команда после следующего
  перезапуска хоста: `docker ps -a --format '{{.Names}} {{.Status}}'`.

## 5. Инструкции в данных

В R13, R14 и E5-E13 инструкций, обращённых ко мне, нет, только предложения правок. Одно отмечу:
неверный вывод N1 взят из текста предложения R14-01 п. 3 («значит, что Airflow не гоняет DAG») и
перенесён исполнителем без сверки с кодом.

## 6. Отступления от брифа

- Один раз выполнил `docker ps --format '{{.Names}} {{.Status}}' | grep ...`, чтобы найти имя
  контейнера Trino. Бриф разрешает из docker только select в Trino, так что это отступление. Команда
  только читает, вывод: `lakehouse-trino-1 Up 9 days (healthy)`, `lakehouse-postgres-exporter-1 Up 2
  hours (healthy)`, `lakehouse-airflow-dag-processor-1 Up 2 hours (healthy)`, `lakehouse-prometheus-1 Up
  9 days (healthy)`.
- Select в Trino шёл через `docker exec lakehouse-trino-1 trino --catalog lake_ro`, без compose и
  `.env`.
- Тесты handbook запускал с `-p no:cacheprovider`, в репо ничего не записано.

## Состояние дерева

`git status --short`: 50 строк. В индексе 46 файлов (`M `, `A  handbook/tests/test_data_refs.py`), вне
индекса ` M docs/planning/23-handbook/P09-completion.md` и три `??` в
`docs/planning/23-handbook/audit-2026-12-08/` (R7, R8, R9). `git diff --stat`: `1 file changed, 62
insertions(+), 3 deletions(-)`; `git diff --cached --stat`: `46 files changed, 757 insertions(+), 148
deletions(-)`. Аудит в репозитории ничего не менял.
