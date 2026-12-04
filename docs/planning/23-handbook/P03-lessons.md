# P03. Этап 4: десять уроков, шесть глубоких

Статус: исполнен 04.12 (`9b87720`), ждёт чтения владельцем; «ок» владельца на этап 4 дан 02.12. Исполняет новая сессия на Opus:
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

- «ок» на этап 4 дан 02.12 («ок на P03-P07»).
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

04.12.2026, оркестратор на Opus. Рутина сессии: одно «ок» владельца в начале сессии ответом на
вопрос: P03-P06 подряд, коммиты в `study/handbook` после гейта, без push и без слияния в `main`.
Решения владельца в сессии: стоп после урока 3 снят («Без стопа»): образец проверил свежий
`auditor`, весь набор владелец читает после пакета; В-1 «нет»: уроки только на русском, на
английском сайте пометка; P08 владелец решит после чтения.

```text
Критерий: «Готово, когда», строки 1-6; строка 7 (владелец прочитал урок 3) заменена решением
  «Без стопа», чтение всего набора ждёт владельца
Изменение: 9b87720 (35 файлов, +2976): handbook/docs/learn/ (index и десять уроков),
  схемы D19, D20, D21 (model.d2, enterprise.d2, dark.d2, facts.md, enterprise.svg), каталог
  схем, маршруты ролей student, newcomer, data-engineer, nav двух конфигов,
  handbook/tests/test_lessons.py (новый), test_guides.py (регэксп FORBIDDEN), test_facts_refs.py
  (имена заметок `*.md`)
Проверка (04.12 ~18:00 UTC, дерево 109ccde, закоммичено как 9b87720 после хука pre-commit,
  который срезал пробелы в конце строк блоков вывода):
  cd handbook && ./build.sh --check -> 474 passed, build ok (check, 18 s)
  ls handbook/docs/learn/[01]*.md | wc -l -> 10
  ls handbook/docs/diagrams/d19-*/facts.md ...d20-*... ...d21-*... -> три файла
  grep -l 'Как это устроено вообще' handbook/docs/learn/[01]*.md | wc -l -> 6
  grep -rniE 'exactly-once|exactly once' handbook/docs/learn -> 15 мест, прочитаны оркестратором
    и reviewer: цитаты документации с условиями, прямое «сквозного exactly-once нет», вопросы
  grep -rnP '[\x{2013}\x{2014}]' handbook/docs | wc -l -> 0
  make check -> 2245 passed, 149 skipped; make verify-fast -> verify ok (дерево 109ccde)
Независимо: пять auditor (уроки 1, 2, 9; 3, 4, D19, D20; 5, 7; 6, D21; 10, 8): высоких 14,
  средних 30, низких 82; один круг правок docs-writer, все высокие закрыты (reviewer сверил);
  reviewer кода: «принять с замечаниями» (3 средних, 5 низких), после второго круга «принять с
  замечаниями» (4 низких, ниже)
Не проверено: «Упражнение с записью» (только описание, класс C); `set
  default_transaction_read_only = on;` в сеансе `make psql` на стенде; внешние строки D21 facts
  (`rest-catalog-open-api.yaml` 1037 и 3498, `spec.md:1128`, миграция Lakekeeper
  `split_table_metadata` взята из отчёта аудита); якорь Spark 3.5.9
  `#creating-a-kafka-source-for-batch-queries` после правки урока 4; чтение владельцем
Риски: ниже
```

Стенд: только чтение, разведка 04.12 17:00-17:30 UTC (`make verify-fast`, `make reconcile`,
`make kafka-topics`, `make kafka-groups`, `kafka-groups.sh --list`, `make connector-status`,
`select` в Trino через `lake_ro` и в Postgres). Вывод в уроках с датой и UTC. Стенд не менялся.

Аудит и ревью нашли и закрыли среди прочего: ссылку на тест хука разработки в уроке 6 (правило
публичных документов; тест запретных слов её пропустил из-за `\b` после `_`, регэксп исправлен);
`make trino` (пишущий каталог `lake`) в «Командах на чтение» уроков 6 и 7, теперь только
`lake_ro`; неверные якоря документации Debezium и Kafka; ADR-018 и ADR-003 в пересказе;
«каталог хранит только указатель» про Lakekeeper 0.13.6; ссылки `facts.md` D20 на рабочие
заметки, которых нет в репо (ошибка повторилась, поэтому `note_problems` в
`test_facts_refs.py`); ссылки на документацию без версии (теперь `DOC_VERSIONS` в
`test_lessons.py`).

Решения оркестратора (обратимые, строкой): без промежуточного коммита образца (стоп снят),
список уроков в тесте сразу полный; аудит по 2-3 урока на `auditor`, правки по группам
параллельно; обращение к читателю везде на «вы», «согласие владельца стенда»; новый код в
`test_facts_refs.py` в конце файла, потому что руководства `change-handbook(.ru).md` ссылаются на
его строки `:106` и `:228`.

Открыто (низкие и средние, не держат коммит):
- Урок 6, «Таблицу удалили через Spark с PURGE»: своей ссылки на сценарий отказа, runbook или
  тест нет (в репо нет сценария про защиту таблиц Lakekeeper); подраздел держится на ADR-005,
  `scripts/lakekeeper/protect.sh:3`, `OPERATIONS.md:409`. Решение владельца: сценарий или тест.
- Объём: урок 3 225 строк, урок 7 222 (норма 120-220), урок 9 101 (норма 50-100); тест длину не
  проверяет.
- `test_lessons.py`: дата и UTC ищутся один раз на раздел, а не у каждого блока вывода;
  `note_problems` принимает имя с неверной папкой, если такой basename отслеживается; Kafka
  принимает `/42/` и `/43/` для любой страницы; docstring двух тестов не описывают новые
  проверки; в `FORBIDDEN` нет слов AI, ИИ, LLM (правило репо касается агентов). Закрыть при
  следующей правке тестов.
- Глоссарий: нет строки «Blast radius», урок 7 им пользуется; `glossary.md:44` «пакет каждые 20
  секунд» неточно (20 с это умолчание, на стенде значение из compose).
- D21: стрелка previous versions и пунктир указателя пересекают подписи MinIO (раскладка d2).
- Урок 4: тип группы `Classic` у группы воркера Connect документация Kafka 4.3 не объясняет, в
  уроке «не проверено».
- Вне границ пакета: `OPERATIONS.md:570-574` расходится с `Makefile:96-102` (документ `main`).

Риски: R11 (шаги руководств никто не исполнял) не меняется; уроки устаревают вместе с выводом
стенда, у каждого блока дата.
