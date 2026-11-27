# Аудит документации: что есть, что устарело, чего нет

Пакет 23, этап 1, 26.11.2026, ветка `study/handbook` (от `main` на `b969e2f`, тег `v1.0.1`). Только
чтение. Источники: два отчёта разведчиков (сверка с Diátaxis и arc42; инвентаризация системы и
документов) и выборочная перепроверка оркестратором. Номера строк сверены на дату аудита и исправлены по
независимой проверке на Opus 26.11.
Ф: факт, В: вывод.

## 1. Итог в пяти строках

1. Объяснения и инструкции сильные: `ARCHITECTURE.md`, `OPERATIONS.md`, 30 ADR, 8 runbook,
   `docs/interview-notes.md` (36 вопросов), `docs/evidence.md` с датами и цифрами.
2. Нет учебника: Quick start в `README.md:71-108` запускает стенд, но ничему не учит.
3. Нет справочного слоя данных: ни ERD, ни словаря колонок silver и bronze, ни технического
   глоссария, ни lineage от колонки источника до колонки gold.
4. Нет вида «система и окружение» (C4 context): единственная схема `docs/img/architecture.svg` это
   выгрузка Mermaid уровня контейнеров без людей и внешних систем.
5. Почти всё нужное для справочника уже лежит в машиночитаемом виде (контракты, dbt yml, алерты,
   compose, Makefile): справочник лучше генерировать, чем переписывать.

## 2. Что оставить источником истины

| Документ | Сильная сторона | Решение для сайта |
|---|---|---|
| `README.md` | витрина, таблица стека, «Limits», модель безопасности | остаётся лендингом репо; на сайте ссылка, не копия |
| `ARCHITECTURE.md` | слои (:129), effectively-once (:139), production gap (:164) | остаётся; главы arc42 ссылаются на его разделы и добавляют схемы |
| `OPERATIONS.md` (914 строк) | профили (:21), порты (:56), Daily commands (:85), SLI (:646), алерты (:659), бэкап (:888) | остаётся; на сайте подключается целиком и получает навигацию по разделам |
| `DECISIONS.md` | ADR-001..030, индекс (:8-38) | остаётся; на сайте раздел Decisions ведёт в него |
| `docs/evidence.md` | Status (:13), Performance (:45), Reconciliation (:100), Not proven yet (:867) | остаётся; источник статусов Implemented, Verified, Measured, Not proven |
| `docs/interview-notes.md` | лучший учебный материал, формат вопрос-ответ | остаётся; уроки ссылаются на его вопросы, не пересказывают |
| `docs/failure-scenarios.md` | шаблон из 5 вопросов, сценарии 1-9, 2a, 2b, 10b | остаётся; основа схем отказов и восстановления |
| `docs/runbooks/*` | 8 runbook, в алертах есть `runbook_url` (`observability/prometheus/alerts.yml:17`) | остаются как есть |
| `contracts/*.json`, `contracts/README.md` | типы и `x-source-table`, `x-primary-key`, `x-silver-type` | источник для генерации словаря колонок и страниц контрактов |
| `dbt/models/*.yml`, `dbt/models/docs.md` | описания 17 из 17 моделей, 54 из 74 колонок, 65 тестов, определения метрик | источник для dbt docs и раздела Business metrics |

## 3. Устарело или расходится

Ф, все сверено:

- `docs/failure-scenarios.md:7`: «Filled in as scenarios are run», хотя файл закончен; сценария 10
  (память Trino) нет, о чём честно сказано в `docs/evidence.md:17-18`.
- `README.md:26-27`: «last green run 2026-11-17» для `smoke.yml`; по `gh run list --workflow
  smoke.yml` позже были зелёные прогоны 21.11 и 23.11 (последний 45169934097).
- Номер зелёного CI расходится: `README.md:127` даёт run 44899782065, `docs/evidence.md:36` и `:329`
  дают 44897525916. Оба старше релиза `v1.0.1`, на котором зелёный run 44911087611.
- `dbt/target/catalog.json` и `dbt/target/index.html` от 2026-10-18, а `manifest.json` от
  2026-11-21: последняя сборка dbt docs на месяц старше моделей. Для сайта нужна свежая генерация.
- `DECISIONS.md`: у ADR-002, ADR-009, ADR-015 (принятые) и ADR-014, ADR-017 (заменённые) есть только
  строка индекса, своего раздела нет. Для ADR-009 (мягкие удаления) это заметно: одно из ключевых
  понятий проекта объяснено одной строкой (`DECISIONS.md:17`).
- `docs/evidence.md:580`, `:652` и `:888` ссылаются на `docs/planning` и `docs/HANDOFF.md`, то есть на
  процесс, а не на продукт: ученик уходит в историю сборки.

Противоречий между документами и кодом, которые меняли бы поведение, в выборке не найдено. Две
неточные для ученика формулировки (найдены агентом схем, подтверждены независимой проверкой 26.11):

- `ARCHITECTURE.md:146-147` называет повтор события no-op. Это верно для повторной доставки с тем
  же LSN (жёсткая остановка Connect, повтор батча). Дубль UPDATE от реплеера это новая запись WAL с
  большим LSN (`oltp/replayer/replay.py:169-175`): MERGE перезаписывает строку теми же значениями и
  новыми `_last_lsn`, `_updated_at`. Рядом стоят слова «duplicate updates» (`:74`), отсюда путаница.
- `ARCHITECTURE.md:88`: опоздавшее событие не перезаписывает новое состояние. Верно при одном
  писателе; исключение с несколькими писателями в ADR-021 (`DECISIONS.md:324-328`), второе
  исключение: строка снимка без LSN не перезаписывает потоковую (ADR-019, `DECISIONS.md:263-267`).

`main` заморожен, поэтому `ARCHITECTURE.md` не правится: справочник объясняет оба случая в главе
Cross-cutting concepts и в уроке 6, со ссылками на эти строки.

## 4. Дубли

| Что | Где повторяется | Что делать на сайте |
|---|---|---|
| Таблица стека и версий | `README.md:52`, `ARCHITECTURE.md`, `OPERATIONS.md` | одна страница со ссылкой на README |
| Порты и профили | `OPERATIONS.md:21`, `:56` и `docker/compose.yaml` | генерировать из compose или ссылаться на OPERATIONS |
| Таблица алертов | `OPERATIONS.md:659` и заголовки runbook (`observability/README.md:10` только ссылается на OPERATIONS) | генерировать из `alerts.yml` |
| Цифры статуса | `README.md:14-31` и `docs/evidence.md:13-43` | на сайте только ссылка на evidence |
| Замеры решений | раздел ADR и `docs/evidence.md:459-860` | ADR остаётся главным, замеры по ссылке |
| Слои и гарантии доставки | `README.md:44-50`, `ARCHITECTURE.md:129-156`, `OPERATIONS.md` | одна глава arc42 «Cross-cutting concepts» со ссылками |

## 5. Чего не хватает (по приоритету)

| # | Пробел | Чем закрыть | Источник фактов |
|---|---|---|---|
| 1 | Технический глоссарий (CDC, WAL, slot, LSN, offset, bronze, silver, gold, AvailableNow, MoR, CoW, checkpoint, quarantine, fingerprint) | страница Glossary: термин по-английски и объяснение по-русски | `ARCHITECTURE.md`, `docs/interview-notes.md`, ADR |
| 2 | Определения слоёв bronze, silver, gold | глава arc42 и урок 3-6 | `ARCHITECTURE.md:129-137`, ADR-007, ADR-008, ADR-030 |
| 3 | ERD источника и silver, словарь колонок с техническими (`_last_lsn`, `_is_deleted`, `_updated_at`) | ERD (D2) и генерируемая таблица колонок | `oltp/migrations`, `contracts/silver/*.json` |
| 4 | Lineage от колонки источника до gold | схема на 1-2 метрики и колоночный lineage из dbt-colibri | код Spark, dbt-модели, `dbt/target` |
| 5 | C4 System Context и Container | две схемы | `docker/compose.yaml`, `ARCHITECTURE.md` |
| 6 | Runtime-сценарии: путь одного события, прогон `silver_upsert`, отказ и восстановление | UML sequence и схемы отказов | ADR-007, 021, 022, `docs/failure-scenarios.md` |
| 7 | Процесс заказа и его состояния для аналитика | BPMN и state diagram только по данным реплеера | `oltp/replayer`, `data/README.md` |
| 8 | Учебный путь: порядок чтения и «что должно получиться» | 10 уроков по-русски | всё выше |
| 9 | Развёртывание по профилям | deployment-схема | `OPERATIONS.md:21`, compose |
| 10 | SLO и цели свежести | не придумывать: на сайте честно показать SLI из `OPERATIONS.md:646-657` и пометку «targets for a laptop, not SLOs» | `OPERATIONS.md:657` |

Сознательно не закрываются, а показываются как есть: RPO и RTO (`OPERATIONS.md:894`: «No RPO or
RTO is defined»), restore (`README.md:138`), 24-часовой прогон (`README.md:137`), модель угроз.

## 6. Где спотыкается читатель без истории проекта

| Место | Проблема |
|---|---|
| `README.md:44-50` | bronze, silver, gold и LSN без определений |
| `ARCHITECTURE.md:84` | порядок `_last_lsn` по убыванию с nulls last, затем `ts_ms`, затем `kafka_offset`; откуда null (строка снимка без LSN), сказано только через 60 строк, в `:146` |
| `ARCHITECTURE.md:104` | «row fingerprints» и `reconcile_values` не объяснены на месте (объяснение в `docs/evidence.md:733`) |
| `ARCHITECTURE.md:99-102` | Asset в Airflow 3 и пауза DAG как неявное знание |
| `ARCHITECTURE.md:145` | связь checkpoint Spark с таблицей не раскрыта |
| `dbt/README.md:11` | пул `gold_writers` без объяснения пулов Airflow |
| `dbt/models/docs.md:2-3` | сдвиг дат реплея на константу: без него «сегодняшние» даты непонятны |
| `contracts/README.md:29` | `decimal.handling.mode=double` выглядит противоречием правилу «деньги только decimal», пока не прочитан порядок «parse wire, cast silver» (`:32`) |
| `OPERATIONS.md:651`, `:655` | числа (1561 s, about 25 MB) без условий замера; условия есть в `docs/evidence.md:307` и `OPERATIONS.md:676` |
| `README.md:131-135` | «paused by decision, ADR-025» вместо одной фразы причины |

## 7. Ключевые понятия и качество их объяснения

| Понятие | Где сейчас | Для ученика |
|---|---|---|
| CDC, WAL, replication slot, REPLICA IDENTITY FULL | `docs/interview-notes.md:58`, ADR-018 | хорошо |
| Kafka: партиции, ключ, порядок, offset, retention | `docs/interview-notes.md:16-41` | хорошо |
| At-least-once против effectively-once | `ARCHITECTURE.md:139-156`, `docs/interview-notes.md:243` | хорошо |
| Защита MERGE по LSN | `ARCHITECTURE.md:82-90`, ADR-021, ADR-022 | хорошо, но без глоссария тяжело |
| Micro-batch, checkpoint, foreachBatch | `docs/interview-notes.md:89`, `:105` | хорошо в вопросах, слабо в ARCHITECTURE |
| AvailableNow против ProcessingTime | `docs/interview-notes.md:89`, `OPERATIONS.md:225-232` | слабо |
| Watermark и state (`orders_per_minute`) | `streaming/README.md:49-57`, ADR-024 | хорошо |
| Снапшоты, манифесты, time travel | `docs/interview-notes.md:166`, `make iceberg-demo` | хорошо |
| Merge-on-read против copy-on-write | ADR-010, `docs/evidence.md:683` | хорошо |
| Мягкие удаления `_is_deleted` | строка ADR-009, `README.md:47` | слабо |
| Quarantine и контракты | `contracts/README.md:32-35`, `docs/interview-notes.md:346` | хорошо |
| Reconcile и fingerprints | `docs/interview-notes.md:326`, `docs/evidence.md:733` | слабо в ARCHITECTURE |
| Каталог Iceberg, Lakekeeper REST | ADR-005, `OPERATIONS.md:350` | хорошо |
| Airflow Assets и разделение стрим и батч | `ARCHITECTURE.md:96-102`, `docs/interview-notes.md:466` | слабо |
| Медальонная модель и grain витрин | `ARCHITECTURE.md:129-137`, `dbt/models/docs.md:55-71` | слабо: нет определений слоёв |

## 8. Статусы главных утверждений

Справочник показывает четыре метки: Implemented (есть код), Verified (есть тест или проверка в
репо), Measured (живые цифры с датой), Not proven. В `docs/evidence.md:15-16` статусов три, и
переводятся они так: `done` («code and a check exist») даёт Implemented и Verified со ссылками на код
и тест; `measured` даёт Measured с датой прогона; `not done (<reason>)` и раздел «Not proven yet»
дают Not proven с причиной. Метка Verified без `done` ставится, только если тест назван по имени.
Сводка:

| Утверждение | Статус | Где видно |
|---|---|---|
| CDC, bronze без дыр offsets, MERGE по LSN, reconcile 7 таблиц | Measured | `docs/evidence.md:22-23`, `README.md:17-18` |
| Quarantine, maintenance, BI только на чтение | Measured | `docs/evidence.md:27`, `:28`, `:35` |
| Gold: 17 моделей, 65 тестов | Measured (`dbt build` 2026-11-20: 0 ошибок, 4 предупреждения) | `docs/evidence.md:24` |
| Алерты, 16 правил | Verified promtool; Measured 7 из 16 | `docs/evidence.md:31` |
| Мягкие удаления | Verified (тесты `dbt/tests/assert_gold_has_no_deleted_entities.sql`, `tests/unit/test_dbt_soft_delete.py`), Measured косвенно через reconcile | названные файлы |
| Smoke с чистого клона | Measured до silver; gold не покрыт | `README.md:127-129` |
| Потеря checkpoint вживую, restore, 24 часа, orphans, rewrite-position-deletes, сценарий 10 | Not proven | `docs/evidence.md:867-880`, `README.md:131-138` |

«Effectively-once» в проекте означает конечное состояние silver, равное источнику, а не сквозную
транзакционную гарантию (`ARCHITECTURE.md:141`). На сайте и на схемах это формулируется так же.

## 9. Метаданные, из которых справочник генерируется

| Источник | Что даёт | Свежесть |
|---|---|---|
| `contracts/silver/*.json`, `contracts/cdc-envelope.schema.json` | колонки, типы, ключи, источник | актуально |
| `dbt/target/manifest.json` | модели, описания, тесты, граф | 2026-11-21 |
| `dbt/target/catalog.json` | фактические типы колонок gold | 2026-10-18, устарел |
| `observability/prometheus/alerts.yml` | 16 правил с summary и `runbook_url` | актуально |
| `observability/grafana/dashboards/*.json` | 3 дашборда (26, 8, 4 панели) | актуально |
| `docker/compose.yaml` | 27 сервисов, профили, лимиты памяти, порты | актуально |
| `Makefile` | цели с описаниями `##` (`make help`) | актуально |
| докстринги DAG в `airflow/dags/*.py` | назначение каждого DAG | актуально |
