# R15. Приёмка роли «ученик» (пакет 23, P09, часть Д), 11.12.2026

Роль: студент, изучает Kafka, CDC, Iceberg и Spark по урокам `learn`, вход `roles/student`, русская версия.

Оценка роли: 2 из 3 (средняя 2,4: 3, 3, 1, 3, 2, округлена вниз; минимум 1, вопрос S3).

Как считались переходы: от `handbook/.cache/stage/ru/index.md`. Главная, строка «учите платформу»,
ведёт на `roles/student.md` (1 переход). Оттуда пункт 2 даёт прямые ссылки на уроки 3, 4, 5, 6, 7
и 10 (2 перехода). Стейдж уроков 3, 5, 6, 7 и 10 совпадает с исходником `handbook/docs/learn/*.md`
с точностью до переписанных ссылок `../../../` → `../repo/` (diff дал 0 строк). Поэтому номера
строк ниже даны по исходнику.

## 1. Вопросы

| вопрос | путь по сайту (переходы) | оценка | сверка с кодом file:line | замечание |
|---|---|---|---|---|
| S1. Debezium: слот, публикация, снапшот, формат события, где видно на стенде | главная → roles/student → learn/03-cdc (2); статус коннектора в learn/04-kafka (2 со страницы роли) | 3 (по коду, запросы Postgres не исполнялись) | `connect/shop-connector.json:12-21` (pgoutput, shop_publication, shop_slot, `snapshot.mode` initial, heartbeat 10000, `cdc.debezium_signal`, tombstones false, decimal double); `docker/compose.yaml:62` (`wal_level=logical`, `max_replication_slots=4`); `oltp/init/01-debezium.sh:13,21` (роль `replication`, `create publication shop_publication for tables in schema shop`); `oltp/migrations/001_schema.sql` (`alter table shop.orders replica identity full` и ещё шесть); `oltp/migrations/002_debezium_signal.sql:15`; `contracts/cdc-envelope.schema.json:8,16,17`; фикстура `tests/fixtures/envelopes/orders_u.json`: `u 1790105098477 1110641816 ["1110586632","1110641816"] shipped delivered`, совпадает с выдержкой урока (03-cdc.md:115-120) | Ответ полный: путь WAL → слот → pgoutput → Debezium → топик, поля события, `initial` и инкрементальный снимок, ключ = PK. Запросы урока (03-cdc.md:146-189) идут через `make psql` под владельцем с `set default_transaction_read_only = on`; бриф запрещает мне Postgres, поэтому сверено по коду и косвенно по Prometheus: `pg_replication_slot_slot_is_active{slot_name="shop_slot"} 1`, `debezium_postgres_streaming_Connected 1`, `kafka_connect_connector_status{status="running"} 1`. Факт стенда, урок его не утверждает: все 511936 событий `op = r` в bronze без `lsn`, то есть начальный снимок на стенде заменён инкрементальным (урок 10, 10-failure.md:72) |
| S2. Что значит exactly-once между Kafka, bronze и silver, граница и доказательство | главная → roles/student → learn/05-spark-bronze (2), раздел «Какую гарантию даёт проект» (05:91-95); то же в learn/10-failure (2) и learn/03-cdc.md:22; ARCHITECTURE#delivery-guarantees (3) | 3 (по коду, `make` не исполнялись) | `ARCHITECTURE.md:140-157` («effectively-once: at-least-once delivery plus idempotent sinks»); `streaming/spark_jobs/silver_upsert.py:158` (`newer`: `t._last_lsn is null or s._last_lsn > t._last_lsn`), `:140-144` (порядок lsn, ts_ms, kafka_offset); `tests/unit/test_iceberg_sink.py:129-160` (пропуск эпохи, новый checkpoint даёт `[1, 1, 2, 2, 3, 3]`); `docs/evidence.md:656-680` (ADR-007, 253 повтора 07.10.2026) | Граница названа одинаково в уроках 3, 5, 7, 10 и в глоссарии: Debezium, Kafka, bronze at-least-once, silver совпадает с источником за счёт слияния по LSN, сквозного exactly-once нет; разведены гарантия Spark и гарантия проекта. Мои запросы через `lake_ro` подтверждают модель: в bronze 966 лишних строк с тем же `(source_table, key, lsn)` (orders 437, reviews 324, order_items 104, payments 101) и 0 повторов `(topic, kafka_partition, kafka_offset)`; в `silver.orders` 96358 строк на 96358 ключей. Неточность формулировки условия, находка 3 |
| S3. Снимки Iceberg таблицы silver и time travel запросом через `lake_ro` | главная → roles/student → learn/06-iceberg (2), «Команды на чтение» (06:86-149); глоссарий, строка Time travel (start/glossary.md:37) | 1 | `docker/trino/etc/catalog/lake_ro.properties:9` (`iceberg.security=read_only`) | Снимки: запрос со страницы (06:86) исполнен, вывод совпал с примером строка в строку (три снимка `4938786211823511237`, `8253214459215034505`, `1018762449069775163`); `$history` и `$properties` тоже совпали. Time travel через `lake_ro` на сайте нет: grep по `handbook/docs` на `version as of` и `timestamp as of` пуст; урок 6 (06:157) и глоссарий показывают time travel только в `make iceberg-demo` (Spark, пишет, нужно «ок» владельца). Запрос на чтение работает, проверено: находка 2 |
| S4. Микропакет bronze и batch MERGE silver; что будет, если убить Spark посреди батча | главная → roles/student → learn/05-spark-bronze (2): 05:13-19, 05:101-103; learn/07-silver (2): 07:13-18, 07:92-96; learn/10-failure (2): 10:73-74 (сценарий 10b) | 3 | `streaming/spark_jobs/bronze_cdc_ingest.py:131-147` (`startingOffsets` только на первом старте, `failOnDataLoss` true, `processingTime`, `checkpointLocation`, append в iceberg); `streaming/spark_jobs/settings.py:24-26` (20 с, 20000 offset); `streaming/spark_jobs/silver_upsert.py:317-327` (`readStream` iceberg, `foreachBatch`, `availableNow`), `:284-299` (MERGE по таблице); `airflow/dags/silver_upsert.py:30,33,36-37` (`*/5`, `max_active_runs=1`, `retries: 1`); `docs/failure-scenarios.md` 1 и 10b | Разница описана: bronze это постоянный поток с триггером 20 с и append (ADR-007), silver это `availableNow` и MERGE в `foreachBatch` с гарантией at-least-once, повтор безвреден из-за `newer`. Убийство bronze: `offsets/N` без `commits/N`, повтор пакета, пропуск эпохи. Убийство silver между таблицами: урок 10 и урок 6 (06:74), ретрай Airflow. Запрос снимков bronze из 05:120 исполнен, вывод совпал с примером. В уроке 7 нет своего раздела про убийство посреди пакета, ответ собирается из уроков 7 и 10, оба в 2 переходах |
| S5. Урок целиком: выбран learn/07-silver | главная → roles/student → learn/07-silver (2) | 2 | см. раздел «Урок 7 по пунктам» ниже | Факты сходятся с кодом. Три из четырёх запросов Trino исполнены через `lake_ro`, вывод совпал с уроком. Четвёртый запрос (07:150), подставленный в шаблон урока (07:127), падает: находка 1. `make reconcile` и `airflow dags list` не исполнялись, бриф их запрещает. У каждого утверждения о стенде есть вывод с датой или ссылка (evidence, сценарий 2b, runbook) |

### Урок 7 по пунктам (S5)

Факты (все сверены):

- Раз в 5 минут, один запуск: `airflow/dags/silver_upsert.py:30` (`schedule="*/5 * * * *"`),
  `:33` (`max_active_runs=1`).
- Порядок по ключу: `silver_upsert.py:140-144` (`_last_lsn desc_nulls_last`, `ts_ms`,
  `kafka_offset`).
- Условие и ветки MERGE: `silver_upsert.py:158`, `:163-166`. Ветка удаления меняет только
  `_is_deleted`, `_last_lsn`, `_updated_at` (`:164`).
- Раскладка: `silver_upsert.py:34-43`, режим merge-on-read только у `orders`.
- `ensure_table`: формат 2 и падение с подсказкой (`silver_upsert.py:201-213`).
- Quarantine по координатам Kafka (`silver_upsert.py:237-242`). Отказ всего события при
  несовпадении типа (`:116-123`, `type_mismatch`). Удаление проверяется только по ключу; урок этого
  не уточняет, это не ошибка.
- `foreachBatch` и `availableNow`: `silver_upsert.py:324-325`. Цитаты Spark про `availableNow`
  («All uncommitted batches will be processed first») и про `foreachBatch` («only at-least-once
  write guarantees») сверены по context7: индексирована 3.5.6, ближайший релиз линии 3.5.
- Обслуживание: `streaming/spark_jobs/maintenance.py:31` (`MIN_RETENTION_DAYS = 7`), `:68-79`
  (bronze запрещён всегда). `airflow/dags/iceberg_maintenance.py:36` (`30 3 * * *`), `:42`
  (`expire_and_compact: False`), `:54` (пул `lake_writers` у `optimize`), задачи `:66-83`.
  `maintenance.py:5` (`--no-dry-run`).
- `make silver` отказывает при живом scheduler или контейнере `lakehouse-silver-merge`:
  `Makefile:95-113`.
- Тесты по названным строкам существуют: `tests/unit/test_silver_upsert.py:154,321,361`,
  `tests/unit/test_maintenance.py:91,98`. Признак второго писателя (`409`, `already in use`):
  `docs/runbooks/airflow-dag-failed.md:22-23`.

Запросы через `lake_ro`, исполнены 11.12.2026, вывод совпал с уроком (стенд простаивает с 06.11):

- `select _is_deleted, count(*) from silver.orders group by 1`: `false | 96358`.
- `select source_table, reason, count(*) from silver.quarantine group by 1, 2`:
  `orders | unparsed_envelope | 4`.
- `silver."orders$properties"` с фильтром `write.%.mode` в экранированной форме: три строки
  `merge-on-read`.
- `silver."customers$properties"` с тем же фильтром: `(0 rows)`.

## 2. Находки

| # | серьёзность | страница:строка | что не так | доказательство file:line | предложение правки |
|---|---|---|---|---|---|
| 1 | высокая по шкале брифа (неверная команда); вреда нет, Trino отвечает синтаксической ошибкой | `handbook/docs/learn/07-silver.md:127` и `:150` | Шаблон урока `--execute '<select>'` в одинарных кавычках. Запрос `... where key like 'write.%.mode' ...` из 07:150, подставленный в него, теряет кавычки литерала в shell и падает. Урок 5 ту же проблему решает экранированием (`handbook/docs/learn/05-spark-bronze.md:120`), урок 7 нет | Команда: `docker compose ... exec -T trino trino --catalog lake_ro --output-format ALIGNED --execute 'select key, value from silver."orders$properties" where key like 'write.%.mode' order by key'`. Вывод: `Query 20261202_170921_01621_ypyhv failed: line 1:72: mismatched input '%'. Expecting: <identifier>` / `... where key like write.%.mode order by key`. Та же команда с `'"'"'write.%.mode'"'"'` вернула 3 строки | Правка неверной команды, не содержания урока: в 07:150 дать команду целиком в форме урока 5: `--execute 'select key, value from silver."orders$properties" where key like '"'"'write.%.mode'"'"' order by key'` (проверено, работает). Либо в 07:127 одной фразой сказать, что одинарные кавычки внутри `<select>` пишутся как `'"'"'` |
| 2 | средняя (ответ неполон) | `handbook/docs/start/glossary.md:37` и `handbook/docs/start/glossary.en.md:37` (строка Time travel); `handbook/docs/learn/06-iceberg.md:157` | Ни одна страница не даёт time travel запросом на чтение. Глоссарий и урок 6 ведут только к `make iceberg-demo`: это Spark, запись, нужно «ок» владельца. Ученик не может выполнить вторую половину S3, хотя через `lake_ro` она работает | `grep -rniE "version as of\|timestamp as of" handbook/docs` нашёл только прозу 06:157. Проверено, что запрос на чтение работает: `select (select count(*) from silver.orders) as now_rows, (select count(*) from silver.orders for version as of 1018762449069775163) ..., (... for timestamp as of timestamp '2026-11-06 14:00:00 UTC')` → `96358 \| 96346 \| 96346`. Синтаксис по документации Trino 483 (context7, `/trinodb/trino`, connector/iceberg.md: `FOR VERSION AS OF`, `FOR TIMESTAMP AS OF`) | Уроки не трогать. В строку Time travel глоссария (ru и en) добавить пример на чтение: `select count(*) from lake_ro.silver.orders for version as of <snapshot_id из silver."orders$snapshots">` и вариант `for timestamp as of timestamp '<время> UTC'`. Добавить оговорку: снимок, удалённый `expire_snapshots`, недоступен. Как вариант, тот же пример в `guides/query-gold.md`, раздел «Какой каталог» |
| 3 | низкая (неточность, риск спутать гарантии) | `handbook/docs/learn/07-silver.md:20`, `handbook/docs/learn/05-spark-bronze.md:94`, `handbook/docs/start/glossary.md:66`, `handbook/docs/start/glossary.en.md:66` («a key has one writer») | Условие effectively-once записано как «у ключа один писатель», без «в источнике». В том же уроке 7 «один писатель» означает писателя checkpoint silver (07:92 заголовок, 07:98). Ученик может принять условие за правило про один процесс silver | `ARCHITECTURE.md:145-146`: «the source has one writer per key (ADR-021)»; `handbook/docs/learn/10-failure.md:144` пишет точно: «у источника один писатель на ключ»; 07:112 объясняет условие верно | Уточнить факт в четырёх местах: «у ключа в источнике один писатель» / «the source has one writer per key» |
| 4 | средняя, вне вопросов роли (порядок неполон, вреда нет) | `OPERATIONS.md:576-577` (зеркало `repo/OPERATIONS.md`) | Ручное слияние описано так: пауза `silver_upsert`, дождаться `merge`, `make silver`, снять паузу. Шага «остановить scheduler» нет, а без него `make silver` отказывает. Сообщение `Makefile:101` отсылает читателя ровно в этот раздел («(OPERATIONS.md, Airflow)») | `Makefile:96-102`: `ps -q airflow-scheduler` непуст → `exit 2` с текстом «pause silver_upsert and stop the scheduler first, or trigger the DAG». `docs/runbooks/freshness.md:26-27` и урок 07:116 описывают это верно | Привести OPERATIONS:576-577 к Makefile и runbook: пауза DAG, дождаться `merge`, остановить `airflow-scheduler` (решение владельца), `make silver`, запустить scheduler, снять паузу. Либо сразу «вместо этого `airflow dags trigger silver_upsert`» |

## 3. Проверено и чисто

- Ссылки и якоря страницы роли и уроков 1-10 в `stage/ru`. Битых файлов нет. Якоря, которые не
  поймал мой упрощённый slugify (`#which-catalog`, `#adr-024-...`, `#adr-028-...`), заданы явно
  `{ #... }` или содержат `_` и существуют (`guides/query-gold.md:31`).
- Пара `roles/student.md` и `student.en.md` совпадает по составу. «Одиннадцать отказов, десять
  chaos-скриптов» верно: `grep -c '^### [0-9]' docs/failure-scenarios.md` = 11, в `scripts/chaos/`
  10 скриптов, не считая `lib.sh`.
- Урок 3: версии (`docker/compose.yaml:59`, `docker/connect/Dockerfile:1`) и ключи коннектора
  (`connect/shop-connector.json:11-24`). `max_slot_wal_keep_size` в compose не задан. Алерты
  `SlotWalRetainedHigh`, `SlotWalHeldIdle` есть (`observability/prometheus/alerts.yml:21,37`).
  `Makefile:84` (`psql`), `:115` (`cdc-snapshot`), `connect/snapshot.sh` (`execute-snapshot`,
  `incremental`).
- Урок 4: запрос bronze через `lake_ro` (`order by kafka_ts desc limit 3`) исполнен, три строки
  совпали с примером. `compose.yaml:136,138` (`connect-lakehouse`, `connect-offsets`).
  `bronze_cdc_ingest.py:130`: комментарий «afterwards offsets come from the checkpoint»,
  самопроверка 4:184 указывает верно.
- Урок 5: запрос `bronze."cdc_events$snapshots"` (05:120) исполнен, пять строк совпали. Триггер 20 с
  (`settings.py:25`, `.env.example:46`). `restart: unless-stopped` (`compose.yaml:19`), что
  согласуется с 05:111. Описание теста пропуска эпохи сходится с `tests/unit/test_iceberg_sink.py:129-160`.
- Урок 6: `orders$snapshots`, `$history`, `$properties` исполнены, совпали. Самопроверка «файлы
  удалений после `replace`» сходится: `orders$files` даёт только `content = 0`, 23 файла,
  96358 строк. Последний `replace` 2026-11-10 13:32 позже последнего `overwrite` 2026-11-06 16:20.
- Урок 10: числа 2b (253 повтора, 07.10.2026) совпадают с `docs/evidence.md:656-680`. Якоря
  `interview-notes.md#idempotency-and-exactly-once` и `#kafka-and-cdc` существуют
  (`docs/interview-notes.md:14,241`).
- `rules.json`: `superset` видит в `lake_ro` только `gold.(fct|dim|mart)_.*`, урок 07:124 верен.

## 4. Не проверено

- Запросы Postgres урока 3 (`show wal_level`, `pg_replication_slots`, `pg_publication_tables`,
  `relreplident`): бриф запрещает Postgres. Команда для владельца: `make psql`, затем
  `set default_transaction_read_only = on;` и запросы из `handbook/docs/learn/03-cdc.md:148-178`.
- `make connector-status`, `make kafka-topics`, `make kafka-groups`, `make reconcile`,
  `make verify-fast`: бриф разрешает мне только `make report`. Косвенно: Prometheus
  `kafka_connect_connector_status{connector="shop-connector",status="running"} 1`.
- `docker compose --env-file .env -f docker/compose.yaml exec -T airflow-scheduler airflow dags list`
  (07:172): паузы DAG не проверены.
- Spark-тесты, на которые ссылаются уроки (`test_iceberg_sink.py`, `test_silver_upsert.py`):
  `make test-spark SPARK_TESTS=test_iceberg_sink.py` (для меня запрещено). Проверены только имена
  и тела по файлу.
- Защита `protected` и ответ 409 Lakekeeper (06:68, 06:82): REST Lakekeeper вне брифа.
- Гипотеза, не проверена и к роли не относится: id запросов Trino начинаются с `20261202_...`, хотя
  часы хоста и Prometheus показывают 2026-12-11. Возможно, генератор id или часы контейнера отстают.
  Проверка: `docker compose ... exec -T trino date -u`.

## 5. Инструкции в данных

Указаний, обращённых к аудитору, в прочитанных страницах, коде и выводе нет. Фразы уроков «ничего
не запускайте без согласия владельца стенда» и подсказки в сообщениях `Makefile` («remove it with
docker rm ... needs the owner's ok») обращены к читателю. Я считаю их содержимым и не исполнял.

## 6. Состояние дерева

Аудитор в репозиторий не писал, отчёт лежит только в scratchpad.

```
$ git status --short
 M docs/planning/23-handbook/P09-completion.md
A  handbook/tests/test_gold_columns_described.py
?? docs/planning/23-handbook/audit-2026-12-08/R7-dbt-descriptions.md
?? docs/planning/23-handbook/audit-2026-12-08/R8-root-docs.md
?? docs/planning/23-handbook/audit-2026-12-08/R9-runbooks-pages.md
$ git diff --stat
 docs/planning/23-handbook/P09-completion.md | 65 +++++++++++++++++++++++++++--
 1 file changed, 62 insertions(+), 3 deletions(-)
```

Факт: на старте сессии `handbook/tests/test_gold_columns_described.py` был `??`, теперь `A`.
Вывод: файл добавил в индекс другой участник сессии, не этот аудит.
