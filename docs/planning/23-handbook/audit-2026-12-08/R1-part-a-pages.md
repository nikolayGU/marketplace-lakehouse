# R1. P09, часть А: правки своих страниц справочника (индекс, 08.12.2026)

Область: `git diff --cached` по `handbook/docs/*.md`, `start`, `roles`, `guides`, `data`,
`architecture`, `learn` (46 файлов, +156 -156). Схемы, тесты и `handbook/README.md` не смотрел (по
брифу). Только чтение: репозиторий, индекс и стенд не менял, `.env` не читал.

## Итог

Рекомендация: **вернуть** на один точечный круг. Одна высокая находка (метка Not proven на
`architecture/deployment` при записи в evidence, на которую та же страница ссылается строкой ниже)
и три средние (цитата GMV в `query-gold`, имя `oltp_replayer` в глоссарии, источник меток Verified и
Implemented). Правки по одной фразе в паре файлов, стенд не нужен. Остальное (низкие) можно взять в
тот же круг или оставить.

Закрытие: A4-1...A4-23 закрыты все; Р-3 (четыре места arc42), Р-4, Р-5, Б-12 закрыты; Р-6 закрыт по
смыслу, цитата осталась неверной (находка 2); A1, раздел 3 закрыт.

## Находки

| # | Серьёзность | Файл:строка | Что не так | Источник file:line | Предложение дословно |
|---|---|---|---|---|---|
| 1 | высокая | `architecture/deployment.md:15`, `deployment.ru.md:15` | Факт: новая фраза «the run of all profiles but `tools` together ... has no entry in evidence, so it is **Not proven** by evidence». Та же страница `:25` говорит «so it carries no label here», а `:26` ставит **Measured**, 2026-11-21 по строке evidence «Stop and start of the whole stack». Вывод: это тот же набор контейнеров. Строка evidence: «`make down` of every profile ... 20 of 20 containers healthy»; OPERATIONS о прогоне всех профилей, кроме `tools`: «20 containers»; прогон 2026-11-21 «with 20 containers up». По `docker/compose.yaml` долгоживущих сервисов без `tools`, `jobs`, реплеера и разовых init ровно 20 (подсчёт ниже). Значит, запись в evidence есть, и метка Not proven неверна. По-русски ещё и тавтология «записан там и не имеет записи» | `docs/evidence.md:42`; `OPERATIONS.md:32`, `:176`; `handbook/docs/architecture/deployment.md:25-26` | en `:15`: заменить «the run of all profiles but `tools` together is recorded there and has no entry in evidence, so it is **Not proven** by evidence» на «all profiles but `tools` running together: **Measured**, 2026-11-21, 20 of 20 containers healthy after a stop and start of the whole stack ([evidence, Status](../../../docs/evidence.md#status)); their memory at rest is recorded only in OPERATIONS (below)». ru `:15`: «совместная работа всех профилей, кроме `tools`: **Measured**, 2026-11-21, 20 из 20 контейнеров здоровы после остановки и запуска всего стенда ([evidence, Status](../../../docs/evidence.md#status)); память в покое записана только в OPERATIONS (ниже)». `:25` в обеих версиях оставить: там речь о памяти |
| 2 | средняя | `guides/query-gold.md:77`, `query-gold.ru.md:77` | Факт: «`gmv` and `freight_value` count live items of orders that are neither canceled nor unavailable (`dbt/models/marts/_marts.yml:37` (`Live`))». Строка 37 это описание `items_count`, не `gmv`. Р-6 сам отмечал «`_marts.yml:37` это колонка `items_count`», а предложенный там текст повторил эту цитату. Смысл фразы верен | `dbt/models/marts/_marts.yml:36-37` («name: items_count», «Live items of orders that are neither canceled nor unavailable»), `:38-39` (`freight_value`, «Freight of the live items counted in gmv»), `dbt/models/docs.md:9` («GMV: the sum of `price` over live (not deleted) items of orders whose status is neither») | Заменить `(\`dbt/models/marts/_marts.yml:37\` (\`Live\`))` на `(\`dbt/models/docs.md:9\` (\`GMV\`), \`dbt/models/marts/_marts.yml:39\` (\`Freight\`))` в обеих версиях |
| 3 | средняя | `start/glossary.md:12`, `glossary.en.md:12` | Факт: «Программа `oltp_replayer`» / «The program `oltp_replayer`». В коде такого имени нет: пакет `replayer` в `oltp/` (`oltp/replayer/__main__.py`), контейнер `oltp-replayer`. Имя взято из `ARCHITECTURE.md:70`, а это A3-06 (часть Г). Новая строка глоссария закрепляет неверное имя на своей странице | `docs/planning/23-handbook/audit-2026-12-08/A3-root-docs.md:35` (A3-06); `docker/compose.yaml` (сервис `oltp-replayer`); `rg oltp_replayer` по коду: только `ARCHITECTURE.md:18,70` и `docs/` | ru: «Программа `replayer` в `oltp/` (`python -m replayer`, контейнер `oltp-replayer`): грузит ...»; en: «The program `replayer` in `oltp/` (`python -m replayer`, container `oltp-replayer`): loads ...» |
| 4 | средняя | `architecture/strategy.md:11`, `strategy.ru.md:11`; `index.md:8`, `index.en.md:8`; `start/what-is-this.md:30`, `.en.md:30` | Факт: метка **Verified** у стратегии 5 ссылается на юнит-тест `tests/unit/test_silver_upsert.py:321`, записи в evidence для неё нет. По правилу брифа (Verified и Measured только по записи evidence) это нарушение. По определению сайта (`what-is-this.md:30`: «Verified (есть тест или проверка в репозитории)») так можно. Вывод: на сайте два правила спорят. Новые фразы `index.md:8` («метку статуса и источник в evidence») и `what-is-this.md:30` («Источник меток один: evidence, Status») не сходятся с новыми метками arc42, где Implemented и Verified указывают на код и тесты (`building-blocks.md:41`, `risks.md:23-26`, `deployment.md:15`, `strategy.md:10-11`) | `docs/evidence.md:15` (`done`: «code and a check exist»); `tests/unit/test_silver_upsert.py:321` | Привести правило к практике в двух местах. `what-is-this.md:30` после «Источник меток один: [evidence, Status]»: «; у Implemented и Verified источником может быть код или тест в репозитории, у Measured только запись в evidence с датой». en: «; for Implemented and Verified the source may be code or a test in the repository, for Measured only an evidence entry with a date». `index.md:8`: «имеют метку статуса и источник: evidence для Measured и Not proven, код или тест для Implemented и Verified». Иначе, если владелец держит строгое правило: в `strategy.md:11` заменить Verified на **Measured**, 2026-10-07 со ссылками на сценарии 3 и 4 ([evidence, Failure scenarios](../../../docs/evidence.md#failure-scenarios): 95 повторов без изменений, позднее событие отброшено защитой MERGE) |
| 5 | низкая | `architecture/risks.md:24`, `risks.ru.md:24` | Факт: «the rule that a snapshot row has a null LSN and loses to any streamed change is **Verified** by running it (evidence, ADR-019)». Запуском проверено, что `source.lsn = null`. Что такая строка уступает потоку, evidence пишет как требование: «must treat null as older». Проверяет это юнит-тест, на него ссылки нет | `docs/evidence.md:723-731` («Verified by running it», «must treat null as older»); `tests/unit/test_silver_upsert.py:161` (`test_streamed_change_beats_an_incremental_snapshot_read`), `:393` | После ссылки на evidence добавить: «, and [`tests/unit/test_silver_upsert.py`](../../../tests/unit/test_silver_upsert.py) (`test_streamed_change_beats_an_incremental_snapshot_read`) checks that it loses»; ru: «, а то, что она уступает, проверяет тест `test_streamed_change_beats_an_incremental_snapshot_read` в [`tests/unit/test_silver_upsert.py`](../../../tests/unit/test_silver_upsert.py)» |
| 6 | низкая | `start/glossary.md:13`, `glossary.en.md:13` | Факт: «Начать заново значит пересобрать стенд (`make nuke && make bootstrap`)». Источник называет это действием из blast radius с согласия владельца; в глоссарии разрушительная команда стоит без предупреждения | `OPERATIONS.md:139-140` («`make nuke && make bootstrap` (blast radius, owner's ok)») | ru: «Начать заново значит пересобрать стенд (`make nuke && make bootstrap`): это blast radius, только владелец платформы данных.»; en: «Starting over means rebuilding the stack (`make nuke && make bootstrap`): this is blast radius, for the owner of the data platform only.» |
| 7 | низкая | `start/first-run.md:39` | Факт: на русской странице текст ссылки по-английски «([Glossary](glossary.md), Replay budget)», в обеих версиях без якоря раздела. Остальные ссылки страницы русские («[кто согласует]», «[архитектура за 5 минут]») | `handbook/docs/start/glossary.md:7` (раздел «Источник и поток изменений», якорь `{ #источник-и-поток-изменений }` есть и в `glossary.en.md:7`) | ru: «([глоссарий, Replay budget](glossary.md#источник-и-поток-изменений))»; en: «([Glossary, Replay budget](glossary.md#источник-и-поток-изменений))» |
| 8 | низкая | `guides/change-handbook.md:99`, `.ru.md:99` | Факт: «Two commits that built this handbook» читается как «справочник построили два коммита». `git log --oneline -- handbook/docs \| wc -l` -> 14 | git log | «Two of the commits that built this handbook.» / «Два из коммитов, которые построили этот справочник.» |
| 9 | низкая | `data/lineage.md:11`, `lineage.ru.md:11` | Вывод: страница называет ребро «incremental mark» / «отметка инкрементальной загрузки». Глоссарий заводит термин «Incremental watermark», а подпись на схеме «incremental\nwatermark». Ссылка «[glossary]» ведёт на страницу, термин не назван: читатель ищет «mark» и не находит | `handbook/docs/diagrams/d05-data-flow/model.d2:160`; `start/glossary.md:82` | en: «A dashed edge is the incremental watermark of `mart_daily_sales` (Incremental watermark in the [glossary](../start/glossary.md#оркестрация-и-аналитика)): ...»; ru: «Пунктирное ребро это incremental watermark витрины `mart_daily_sales` (Incremental watermark в [глоссарии](../start/glossary.md#оркестрация-и-аналитика)): ...». Остальной текст оставить |
| 10 | низкая | `architecture/strategy.ru.md:11`, `risks.ru.md:23` | Стиль: «для дублей после kill Connect» (калька); «нескольких писателей в evidence нет» (пропущено существительное) | нет | «для повторов после `docker kill` контейнера Connect»; «прогона с несколькими писателями в evidence нет» |

Подсчёт к находке 1 (команда, только чтение файла): `python3` с `yaml.safe_load('docker/compose.yaml')`
по `profiles`: core 11 (минус `minio-init`, `lakekeeper-migrate`, `lakekeeper-bootstrap`,
`oltp-replayer` = 7), stateful 1, query 1, orchestrate 3, obs 6, bi 3 (минус `superset-init` = 2),
jobs 1 (разовый, не считается), tools 1. Итого 7+1+1+3+6+2 = 20. Факт: числа по профилям; вывод:
это те же 20 контейнеров, что в `OPERATIONS.md:32` и `:176`.

Вне части А, но в правленой строке (факт, не регрессия): `start/first-run.md:58` и `.en.md:58`
оставляют «таблицы bronze и silver защищены», а A3-1 (проверено оркестратором) даёт
`silver.orders_per_minute` без защиты. Это закрывает В-5 и часть Г. Учесть при её правке.

## Закрытие находок

| Находка | Статус | Где закрыто |
|---|---|---|
| A4-1 статусы evidence | закрыта | `start/what-is-this.md:30`, `.en.md:30` (см. находку 4 о согласовании правила) |
| A4-2 языки | закрыта | `what-is-this.md:44`, `.en.md:44`, ссылка на `index.md#как-читать` (якорь есть в `index.en.md:5`) |
| A4-3 одиннадцать отказов | закрыта | `roles/student.md:11`, `.en.md:11`; 11 разделов `docs/failure-scenarios.md:31-446`, 10 скриптов в `scripts/chaos/` без `lib.sh` |
| A4-4 Telegram | закрыта | строки удалены в `roles/index.md`, `.en.md` |
| A4-5 бюджет реплея | закрыта | `glossary.md:13`, ссылка из `first-run.md:39` (находки 6, 7) |
| A4-6 undrop | закрыта | `first-run.md:58`, `.en.md:58`; `OPERATIONS.md:422` «Undrop (not tried on this stack)» |
| A4-7 согласование backfill | закрыта | `guides/add-column.md:53`, `:78`, `.ru.md:53`, `:78` |
| A4-8 три DAG и откат | закрыта | `add-column.md:51`, `:76`, `:86`, `:89`, ru так же; откат совпадает с шагом 10 (`:52`) |
| A4-9 `make replay-live` | закрыта | `change-process.md:74`, `.ru.md:74`; `Makefile:77` «spends the replay budget» |
| A4-10 подписи ссылок | закрыта | `add-source-table.ru.md:22-33`, `change-process.ru.md`; остались английские названия своих страниц, как в `add-dag.ru.md:5`, это принятый образец |
| A4-11 watermark на lineage | закрыта | `data/lineage.md:11`, `.ru.md:11`; `mart_daily_sales.sql:31` это `max(t.source_updated_at)` (находка 9 про термин) |
| A4-12 DAGs and jobs | закрыта | `roles/data-engineer.md:12`, `.en.md:12`; колонки `.cache/stage/en/engineering/dags.md:5` |
| A4-13 каталог gold | закрыта | `data/index.md:7`, `.ru.md:7` |
| A4-14 ADR | закрыта | `what-is-this.md:22`, `.en.md:22`; `DECISIONS.md:11`, `:14`, `:20`, `:23` |
| A4-15 Grafana и Prometheus | закрыта | `first-run.md:28`, `.en.md:28`; `lake_ro` в `docker/superset/dashboards/databases/Lakehouse_Trino_lake_ro.yaml`, `observability/grafana/provisioning/datasources/trino.yml` |
| A4-16 одно имя роли | закрыта на своих страницах вне уроков | `glossary.md:69`, `first-run.md:46`; `rg 'владел\w* стенда'` вне `learn/` -> 0; в уроках 12 мест, уроки вне области (В-9) |
| A4-17 термины | закрыта | `glossary.md:11-13`, `:38`, `:89`, `:98-104` (OLTP, Replayer, Replay budget, MinIO, Compose profile, ADR, arc42, BPMN) |
| A4-18 два года | закрыта | `index.md:3`, `.en.md:3`; `DECISIONS.md:43-44` «~100k orders, 2016-2018» |
| A4-19 «каждое утверждение» | закрыта | `index.md:8`, `.en.md:8` сужено до страниц архитектуры (находка 4) |
| A4-20 «пакет», «пилот» | закрыта | `change-handbook.md:67`, `:99`, ru так же (находка 8) |
| A4-21 `make down` | закрыта | `first-run.md:57`, `.en.md:57`; `OPERATIONS.md:161` «the containers are removed, the volumes stay» |
| A4-22 `int_daily_sales` | закрыта | `glossary.md:80`, `.en.md:80`; `int_daily_sales.sql:1` «Grain: purchase_date, seller_state» |
| A4-23 род | закрыта | `query-gold.ru.md:182` «не запускало» |
| Р-3, четыре места arc42 | закрыта | `strategy.md:10-11`, `risks.md:23-26`, `deployment.md:15`, `building-blocks.md:41` и ru (находка 1 про `deployment`) |
| Р-4 | закрыта | `first-run.md:17`, `:68`, `quality.md:12`, `learn/05-spark-bronze.md:145` на `evidence.md#reconciliation-source-against-silver`; `first-run.md:58` на раздел ADR-005 (в нём `evidence.md:507-516` и `:608-616`); `first-run.md:55` Not proven; `learn/08-checks.md:16` Implemented и вывод 2026-10-30 |
| Р-5 | закрыта | `risks.md:15`, `.ru.md:15`: список заменён ссылкой на `evidence.md#not-proven-yet`, сценарий 10 на `#status` (`evidence.md:16-18`) |
| Р-6 | закрыта по смыслу, цитата неверна | `query-gold.md:77`, `.ru.md:77`; запрос и вывод Query 3 не тронуты; находка 2 |
| Б-12 | закрыта | `add-dag.md:92`, `.ru.md:92`; `git show --numstat 617a8b0`: `28 0 checks.py`, `22 1 clients.py`, `53 1 sql.py`, `50 1 test_dags.py`, `11 6 airflow/README.md` |
| A1 §3 (F-15, F-16, F-21) | закрыта | `what-is-this.en.md:44`; `first-run.md` и `.en.md:20`, `:37`, `:54` теперь `<service>`, `<name>` в обеих (`rg '<[а-яё]+>'` по `*.en.md` -> 0); подписи в `change-process.ru.md` переведены |

## Проверено и чисто

Факт по каждой строке (источник открыт):
- `building-blocks.md:41`, `.ru.md:41`: `settings.py:25` `bronze_trigger_seconds: int = 20`, в
  `bronze_cdc_ingest.py:143` `.trigger(processingTime=...)`; Measured 2026-10-07 совпадает с
  `evidence.md:22` («Spark kill resumed 28 s after the kill ... (2026-10-07)»). Замечание без
  находки: живое значение приходит из `.env` (`docker/compose.yaml:324`, `.env.example:46` = 20).
- `strategy.md:10`: `airflow/dags/silver_upsert.py:30` `schedule="*/5 * * * *"`,
  `streaming/spark_jobs/silver_upsert.py:325` `.trigger(availableNow=True)`; Measured 2026-10-29 =
  `evidence.md:23` и блок `evidence.md:105-116`.
- `strategy.md:11`: 253 события, 2026-10-07, kill Connect = `evidence.md:162` (2b) и `:676-678`;
  тест `test_replaying_a_batch_changes_nothing` есть, `tests/unit/test_silver_upsert.py:321-331`.
- `risks.md:23`: `newer` в `silver_upsert.py:158`, `:163`, `:165`. `:24`:
  `KAFKA_LOG_RETENTION_HOURS`, `KAFKA_LOG_RETENTION_BYTES: 2147483648` в `compose.yaml:102-103`,
  `.env.example:30` 24. `:25`: `iceberg_maintenance.py:5-6` «bronze snapshots are never expired».
  `:26`: `mart_daily_sales.sql:6` `incremental_strategy='delete+insert'`. Вывод: Not proven по
  нескольким писателям, по простою дольше retention, по росту времени прогона и по разрыву gold
  верен, записей в `evidence.md:867-880` нет.
- `risks.md:15`: сценарий 10 «not done (optional ...)» в `evidence.md:16-18`.
- `quality.md:12`, `learn/08-checks.md:16`: вывод `verify-fast` 2026-10-30 16:37 с `verify ok`,
  `evidence.md:117-131`.
- `first-run.md:55`: прогона `replay-reset` в evidence нет (`rg replay-reset docs/evidence.md` -> 0);
  текст про `TRUNCATE` и красный `reconcile` = `OPERATIONS.md:136-139`.
- `first-run.md:58`: 7 дней, 409, `DROP ... PURGE` в `evidence.md:507-513`, `:608-613`,
  `OPERATIONS.md:387-396`.
- Глоссарий: OLTP (`oltp/replayer/replay.py:1` «real INSERT, UPDATE and DELETE», `:87-88`);
  Replayer 80% и 20%, сдвиг дат (`DECISIONS.md:42-45`); Replay budget 2026-10-09, 72 дня, 36 минут
  при 2880 (`DECISIONS.md:218-220`), вспышки `make replay-burst` (`:224-226`); MinIO
  (`OPERATIONS.md:435-436`); Compose profile, восемь профилей и «never all at once»
  (`DECISIONS.md:216-217`, восемь профилей в `compose.yaml`); ADR 30 записей (`grep -c '^| ADR-'
  DECISIONS.md` -> 30; разделов `## ADR-` 25, у ADR-002, 009, 014, 015, 017 только строка таблицы);
  arc42, глава 12 (`architecture/index.md:3`); BPMN, D12 (`architecture/context.md:3`, `:21`);
  Incremental watermark (`mart_daily_sales.sql:27-33`); `int_daily_sales` (`int_daily_sales.sql:1`).
- `query-gold.md:77`: фильтр GMV совпадает с `data/metrics.md:30`; `canceled_gmv` =
  `dbt/models/docs.md:19`; `_core.yml:95` «kept for canceled GMV».
- `change-process.md:74`: `Makefile:77` `replay-live`.
- `change-handbook.md:67`: логотипы только у D18 (`rg -l _icons diagrams --glob '*.d2'` ->
  `d18-quality-flow/icons.d2`; `git log -- diagrams/_icons` -> один коммит `2f783ef`).
- Пары: в каждой изменённой паре правка есть в обеих версиях и значит одно и то же (сверено по
  diff: architecture 6 пар, data 2, guides 5, index, roles 3, start 3). Исключения законные:
  `add-source-table.ru.md`, `change-process.ru.md` (подписи ссылок), уроки только ru.
- Правила (`rg` по 156 добавленным строкам): длинного и среднего тире 0; `agent|claude|агент` 0;
  имён людей, Telegram 0; «пакет» 3 раза, все в смысле batch (микропакеты, пакетный MERGE, пакет
  Spark), не процесс; «этап», «P0n», «аудит», «приёмка», «пилот» 0. Канцелярит в новых строках не
  нашёл; «в части» в `change-process.ru.md:83` старое. Пересказа абзацами вместо ссылки нет:
  `risks.md` стал короче (список заменён ссылкой), новые строки глоссария это определения со
  ссылкой.

Инструкций, адресованных исполнителю, в прочитанных файлах не встретил.

## Не проверено

- Совпадение 20 контейнеров evidence 2026-11-21 с «всеми профилями, кроме `tools`» по живому
  `docker compose ps` того дня: вывод по `compose.yaml` и `OPERATIONS.md:32`, `:176`, не по выводу
  прогона. Команда на стенде с поднятым набором: `make status | grep -c healthy`.
- Рендер страниц и переключатель языков в браузере; якоря и ссылки не перепроверял (`./build.sh
  --check` у оркестратора: `build ok`, 548 passed).
- Схемы (`diagrams/*/facts.md`, `.d2`, SVG), `handbook/README.md`, тесты (в т. ч. новый
  `handbook/tests/test_public_rules.py`): вне брифа.
- Тесты `tests/unit/test_silver_upsert.py` не запускал (`make test-spark
  SPARK_TESTS=test_silver_upsert.py`): существование и текст теста сверены чтением.

## Состояние дерева

`git status --short | wc -l` -> 57 (все `M ` в индексе, плюс `A  handbook/tests/test_public_rules.py`);
`git diff --stat` (не в индексе) -> пусто; `git diff --cached --stat | tail -1` -> `57 files changed,
388 insertions(+), 263 deletions(-)`. Аудитор ничего не менял.
