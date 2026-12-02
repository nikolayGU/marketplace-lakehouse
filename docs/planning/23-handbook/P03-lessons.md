# P03. Этап 4: десять уроков, шесть глубоких

Статус: не начат, ждёт «ок» владельца на этап 4. Исполняет новая сессия на Opus:
`/task docs/planning/23-handbook/P03-lessons.md`.

## Цель

Учебный маршрут по-русски: один заказ проходит платформу. Четыре коротких урока и шесть глубоких
про CDC, Kafka, Spark Structured Streaming, Iceberg и silver (`documentation-architecture.md`,
раздел 6). Глубокий урок учит технологии, а не только проекту: раздел «Как это устроено вообще»
стоит на официальной документации той версии, что закреплена в проекте. Это цель 2 владельца.

## Находки пакета

| # | Урок | Файл в `handbook/docs/learn/` | Вид | Схема |
|---|---|---|---|---|
| 1 | Платформа: запуск и результат, витрина GMV | `01-platform.md` | короткий | D02, D05 |
| 2 | Источник: заказ в Postgres, реплей, сдвиг дат | `02-source.md` | короткий | D12, D13 |
| 3 | CDC: WAL, слот, publication, Debezium | `03-cdc.md` | глубокий | D19 новая, D10 |
| 4 | Kafka: топик, ключ, партиция, offset, Connect | `04-kafka.md` | глубокий | D20 новая |
| 5 | Spark Structured Streaming и bronze | `05-spark-bronze.md` | глубокий | D20, D03 |
| 6 | Iceberg изнутри | `06-iceberg.md` | глубокий | D21 новая |
| 7 | Silver: MERGE по LSN, quarantine, обслуживание | `07-silver.md` | глубокий | D21, D10, D11 |
| 8 | Как проверяется правильность | `08-checks.md` | короткий | D18 |
| 9 | Дальше по потоку: dbt, Airflow, BI | `09-downstream.md` | короткий | D11, D06 |
| 10 | Отказ и восстановление, сценарий 2b | `10-failure.md` | глубокий | D14 |

## Решения владельца и действия класса C

- Нужен «ок» на этап 4 (в «ок» 02.12 вошёл только пересмотр списка). Спросить первым сообщением.
- Образец: урок 3. После шага 3 стоп, владелец читает; остальные девять после его слов.
- В-1: переводить ли уроки на английский. Рекомендация: нет в этом пакете; на английском сайте
  урок показывается с пометкой, перевод в P05 по отдельному решению.
- Класс C, в пакет не входит, в уроках только описание: `make iceberg-demo` (`Makefile:121`,
  пересоздаёт `lake.demo.orders`), `make watermark-demo` (`:199`, пишет в учебный топик и
  `lake.demo.orders_per_minute`), `make cdc-snapshot` (`:115`), chaos, реплей, `make silver`.
- Команды уроков только читают: `make kafka-topics` (`:89`), `make kafka-groups` (`:92`),
  `make connector-status` (`:118`), `select` в Trino и Postgres, `make verify-fast`.

## Зависимости

P01, часть Б. Желательно после P02: уроки ссылаются на руководства («хочешь поменять: G2, G3»).

## Вход

Собрано `scout` 02.12 на `608b53d`; строки перепроверены оркестратором. Первым шагом сверить.

Версии (в урок идут со ссылкой на файл):

| Что | Версия | Где |
|---|---|---|
| PostgreSQL | 17 | `docker/compose.yaml:59` |
| Debezium | образ 3.5, коннектор `3.5.2.Final` по ответу `/connector-plugins` | `docker/connect/Dockerfile:1` |
| Kafka | 4.3.1, KRaft, один брокер | `docker/compose.yaml:87`, `:91`; ADR-003 |
| Kafka Connect | 4.2.0 внутри образа Debezium, не равна брокеру | ответ `GET :8083/` |
| Spark | 3.5.9 | `streaming/Dockerfile:1` |
| Iceberg | 1.11.0, `iceberg-spark-runtime-3.5_2.12` | `streaming/Dockerfile:15` |
| Lakekeeper | 0.13.6 | `docker/compose.yaml:227` |
| Trino | 483 | `docker/compose.yaml:460` |

Урок 3.
- `docker/compose.yaml:62`: `wal_level=logical`, `max_replication_slots=4`.
- `oltp/init/01-debezium.sh:13` роль с `replication`, `:21` publication на схему `shop`.
- `connect/shop-connector.json`: `plugin.name: pgoutput` (12), `slot.name: shop_slot` (14),
  `table.include.list` (16), `snapshot.mode: initial` (17), `heartbeat.interval.ms` (18),
  `signal.data.collection` (19), `tombstones.on.delete: false` (20), `decimal.handling.mode:
  double` (21); SMT нет.
- `contracts/cdc-envelope.schema.json`: `op`, `source.lsn`, `source.sequence`.
- ADR: 018 (`DECISIONS.md:232`), 019 (`:248`), 012 (`:193`), 020 (`:274`), 022 (`:330`).

Урок 4.
- `docker/compose.yaml:104`: автосоздание топиков выключено; их создаёт `connect/register.sh:33-38`
  (партиции из `KAFKA_PARTITIONS`, `retention.ms` из `KAFKA_RETENTION_HOURS`, строка 14).
- На стенде 02.12: `oltp.shop.orders`, 3 партиции, `retention.ms=86400000`.
- Ключ записи: JSON первичного ключа, пример `{"order_id":"..."}`.
- `make kafka-groups` на стенде ничего не печатает. Гипотеза `scout`: Spark хранит позицию в
  checkpoint, а не в группе потребителей. В урок это идёт только со ссылкой на документацию Spark.

Урок 5, `streaming/spark_jobs/bronze_cdc_ingest.py`.
- Источник `:127-134` (`startingOffsets earliest`, `maxOffsetsPerTrigger`, `failOnDataLoss`),
  запись `:140-147` (`format("iceberg")`, `trigger(processingTime=...)`, `checkpointLocation`,
  `toTable`), схема и раскладка `:64-65`; `streaming/spark_jobs/settings.py:18`, `:24`, `:25`.
- Проверка «каждый offset один раз»: `scripts/chaos/lib.sh:234` (`bronze_offsets_ok`), вызов в
  `scripts/verify.sh`. ADR-007 (`DECISIONS.md:108`), ADR-008 (`:126`).
- `streaming/spark_jobs/offsets.py` считает только лаг: к гарантиям отношения не имеет.
- Водяной знак: `streaming/spark_jobs/orders_per_minute.py:71`, `:156`; ADR-024 (`:379`).

Урок 6.
- `streaming/spark_jobs/catalog.py:7`, `:33-34`: каталог `lake`, тип `rest`, Lakekeeper.
- Файлы: бакет `lakehouse`, префикс `warehouse/`; пример пути из `silver.orders$files`.
- Trino 02.12 06:14 UTC отвечает на `silver."orders$snapshots"`, `"orders$files"`,
  `"orders$manifests"` (7 манифестов). Последний снимок `silver.orders` от 10.11 (`replace`):
  реплей не идёт, вывод в уроке датировать.
- `streaming/spark_jobs/iceberg_demo.py:6`, `:56`: песочница, пересоздаётся каждый запуск.
- ADR-005 (`DECISIONS.md:71`), ADR-010 (`:141`).

Урок 7, `streaming/spark_jobs/silver_upsert.py`.
- `latest_per_key` 132, `merge_sql` 153 (условие `newer` на 158, ветки 163, 165, 166),
  `ensure_table` 192, `quarantine` 234, чтение bronze 318, `trigger(availableNow=True)` 325.
- Merge-on-read только у `orders` (`:34`, `:43`), остальные шесть таблиц copy-on-write (ADR-010).
- Один писатель checkpoint: `OPERATIONS.md:570`.
- Обслуживание: `streaming/spark_jobs/maintenance.py:71` (запрет `expire_snapshots` для bronze),
  `:31`; `airflow/dags/iceberg_maintenance.py`; ADR-021 (`:298`), ADR-025 (`:406`).

Урок 10. `docs/failure-scenarios.md:111`, «2b. Kafka Connect killed»: один отказ идёт через слот,
повторы в Kafka, bronze с повторами, silver с защитой по LSN, `reconcile`. Запасной: сценарий 1
(`:31`). Вопросы для закрепления: `docs/interview-notes.md:14`, `:87`, `:164`, `:241`.

Не проверено разведкой: свойства `write.*.mode` на живой таблице (Trino их не показывает);
содержимое `s3a://lakehouse/checkpoints`; текст ADR-023 против ссылки в `connect/register.sh:44`.

## Границы

Менять можно: `handbook/docs/learn/`, `handbook/docs/diagrams/d19-*`, `d20-*`, `d21-*`,
`handbook/docs/diagrams/index.md`, `handbook/docs/roles/`, `handbook/zensical*.toml`,
`handbook/tests/`, `docs/planning/23-handbook/`, `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`.

Нельзя: файлы платформы и документы `main`; любые команды записи. Живой стек: только чтение.

## Шаги

1. Сверка «Входа» и первоисточники (`scout`, context7 и официальные сайты): на каждую технологию
   список страниц документации закреплённой версии по темам урока. Тезис без страницы в урок не
   идёт. Результат: таблица «тезис, ссылка, версия» на урок в scratchpad.
2. Шаблон урока в `learn/index.md`: шапка (уровень, что нужно знать, цель), разделы короткого и
   глубокого урока по `documentation-architecture.md`, раздел 6. Тест `handbook/tests/test_lessons.py`
   (`implementer`, тест первым): набор уроков равен точному списку десяти файлов из «Находок»;
   разделы шаблона, шапка, у глубокого урока не меньше трёх ссылок на документацию и не меньше
   трёх ссылок на код. Тест на отказ на временном дереве: урок без раздела и пустая папка дают
   находки. Список растёт по шагам, чтобы коммит образца был зелёным: на шаге 3 в нём только
   урок 3, с шага 4 полный список; сокращённого списка в итоговом коммите нет. Ссылки на код с якорным словом, `` `path:N` (`имя`) ``, и проверкой, что имя стоит
   на строке N (тот же разбор, что в `handbook/tests/test_guides.py` из P02; если P02 не
   исполнен, сделать здесь).
3. Образец: урок 3 и схема D19 (`model.d2`, `facts.md`, стили по `handbook/README.md`).
   `auditor`: факты проекта по коду, каждый общий тезис по открытой ссылке. Коммит. Стоп:
   владелец читает.
4. Уроки 4, 5, 6, 7, 10 и схемы D20, D21: по `docs-writer` на урок, параллельно, разные файлы.
5. Короткие уроки 1, 2, 8, 9.
6. Команды уроков на стенде (`scout`, только чтение): вывод с датой UTC в урок. Пустой вывод
   `make kafka-groups` показать как есть и объяснить ссылкой.
7. Раздел «Упражнение с записью»: что делает команда, что она пишет, как убрать за собой, чьё
   согласие нужно. Без запуска.
8. `nav` обоих конфигов, маршруты по ролям (ученик, новичок, инженер данных), каталог схем.
9. `auditor` (свежий, по одному на 2-3 урока), не больше двух кругов. `./build.sh --check`,
   `make check`, `reviewer`, `make verify-fast`, коммит: `handbook: ten lessons, six deep on cdc,
   kafka, spark streaming, iceberg and silver, diagrams d19 d20 d21`. «Итог», критерии 2.11,
   2.22, 2.23, HANDOFF, NEXT_SESSION.

## Готово, когда

- [ ] `ls handbook/docs/learn/[01]*.md | wc -l` -> `10` (без переводов)
- [ ] `cd handbook && ./build.sh --check` -> `build ok (check, N s)`
- [ ] `ls handbook/docs/diagrams/d19-*/facts.md handbook/docs/diagrams/d20-*/facts.md handbook/docs/diagrams/d21-*/facts.md` -> три файла
- [ ] `grep -l 'Как это устроено вообще' handbook/docs/learn/[01]*.md | wc -l` -> `6` (уроки 3-7 и 10)
- [ ] `grep -rniE 'exactly-once' handbook/docs/learn` -> каждое место прочитано, сквозной гарантии никто не заявляет
- [ ] `make check` -> успех; `make verify-fast` -> `verify ok`
- [ ] Владелец прочитал урок 3 и сказал «дальше»

## Не входит

Запуск демо и chaos, перевод уроков, медиа для канала (P07), правка `main`.

## Риски и откат

- R12: ошибка в общем тезисе о технологии. Только со ссылкой на версию; `auditor` открывает ссылки.
- Документация Kafka Connect 4.2.0 и брокера 4.3.1 разная: в уроке 4 назвать обе версии.
- Вывод команд устаревает: дата у каждого примера, чисел из вывода в тексте не повторять.
- Стенд после простоя может стоять: команды шага 6 только при healthy, иначе «не проверено».
- Откат: `git revert` коммитов пакета.

## Расхождения с отчётом аудита

- `scout` дал строки `silver_upsert.py` со сдвигом (например, `merge_sql` на 151, `availableNow`
  на 226); здесь стоят строки по `grep -n` от 02.12.
- План схем называл для D20 источником `offsets.py`; файл считает только лаг. Источники D20:
  `bronze_cdc_ingest.py:127-147` и `scripts/chaos/lib.sh:234`.

## Итог

Заполняет исполнитель по разделу 6 `13-harness.md`.
