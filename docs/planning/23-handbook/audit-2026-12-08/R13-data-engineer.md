# R13. Роль data engineer, повторная приёмка 11.12.2026

Сравнение с 08.12: уровень роли был 2 (G2 2, G3 1, вопросы 3, 1, 3, 2, 2, 1); сейчас 2 (G2 2, G3 3, вопросы E1-E6: 3, 2, 3, 3, 3, 2; новые E7 1, E8 1). Минимум поднялся только у прошлых вопросов; новые E7 и E8 дали две единицы.

Роль: инженер данных (модели dbt, DAG, контракты, дежурство по качеству данных).
Оценка роли: 2 из 3 (среднее 23/10 = 2,3, округление вниз); минимум 1 (E7, E8).

Сайт читался по `handbook/.cache/stage/en` (сборка 11.12 14:33), выборочно `stage/ru`. Код сверялся по рабочему дереву. Во время аудита дерево менялось другой сессией: HEAD сдвинулся с `996a9cf` на `ea04686`, `git status --short` вырос до 35 строк (правки в `handbook/docs/*`, `OPERATIONS.md`, `docs/runbooks/dq-checks.md`, `containers.md`). Строки страниц сайта даны по stage; строки исходника `handbook/docs/operations/on-call.md` уже отличаются от stage (раздел backfill: stage :54, исходник :61).

## 1. Вопросы

Переходы считаются от `index.md`: index → `roles/data-engineer` = 1.

| Вопрос | Путь по сайту (переходы) | Оценка | Сверка с кодом file:line | Замечание |
|---|---|---|---|---|
| E1. Откатить неудачный деплой DAG или модели dbt | index → `roles/data-engineer` → `guides/add-dag.md#rollback` или `guides/add-dbt-model.md#rollback` (2) | 3 | монтирование `docker/compose.yaml:571,572,597`; `catchup=False` и пауза; `on_table_exists: replace` (`dbt/dbt_project.yml:17-20`) даёт полную пересборку таблицы | пауза, `git revert`, `make dbt-build`, unpause с ручным trigger; честно Not proven |
| E2. Backfill: дозалить таблицу или период в silver или gold | index → роль, пункт 15 → `operations/on-call.md#reload-data-backfill` (2) | 2 | `catchup=False` во всех пяти DAG (`silver_upsert.py:32`, `dbt_build.py:17`, `dq_checks.py:73`, `iceberg_maintenance.py:38`, `iceberg_orphans.py:32`); `connect/snapshot.sh:3`; `OPERATIONS.md:246,248` | верно и находится; для gold назван только `mart_daily_sales`; не сказано, что табличные витрины пересобираются целиком на каждом `dbt_build` (R13-10) |
| E3. Что запускать перед коммитом, как устроен CI | index → роль → `guides/change-process.md` шаг 5 или `engineering/conventions.md` (2) | 3 | `Makefile:16` (hooks), `:138-146` (lint), `:157` (check); `.pre-commit-config.yaml:30-33` (gitleaks); `.github/workflows/ci.yml:74` | A2-20 закрыт: `make hooks` назван в шаге 5 |
| E4. Прогнать один тест, в том числе Spark | index → роль → `engineering/tests.md#run-one-test` (2) | 3 | `uv run pytest tests/unit/test_dags.py::test_secrets_go_to_private_environment_only -q` в копии репо: `1 passed in 0.24s`; `Makefile:160,167,171` | форма `file::test` для `test-spark` честно помечена Not proven |
| E5. `dq_checks` красный (`silver_matches_postgres`) на дежурстве | index → `operations/index` → `repo/docs/runbooks/dq-checks.md#a-red-dq_checks-task` (2) | 3 | задача `airflow/dags/dq_checks.py:137`; отказ полного verify `scripts/verify.sh:42-51`; `verify-fast` = `--no-merge` (`Makefile:65`) | A2-16 закрыт: согласование и чтение-только `make verify-fast` названы (`dq-checks.md:126-132`) |
| E6. Проверить новую модель, не задев gold для Superset | index → роль → `guides/add-dbt-model.md` «Level and prerequisites» (2) → `change-process.md#where-to-check-a-copy-of-the-stand` (3) | 2 | `dbt/profiles.yml:11-12,21-22` обе цели `lake.gold`; копия по `README.md:74-82`, `smoke.yml:43-57` | честно: песочницы нет, только `make dbt-parse` или копия на другой машине; не назван `dbt show` как чтение без материализации (R13-09) |
| E7. Модель упала тестом в `dbt_build` ночью: какой тест, что с витриной дашборда | index → роль → `operations/on-call.md` (2) → `repo/docs/runbooks/airflow-dag-failed.md` шаг 4 (3); утром через `GoldStaleAtRest` → `dq-checks.md` шаг 1 → тот же шаг 4 | 1 | тест: `Failure in test <name>` в логе задачи (`scripts/chaos/break-dbt-test.sh:32`); dbt собирает модель до её тестов (context7, dbt docs `reference/commands/build.md`); `failure-scenarios.md:432` «`fct_orders` was rebuilt before its test ran» | какой тест: верно. Что с витриной: runbook говорит «the marts keep their previous snapshot», это неверно для модели самого теста (R13-01, высокая); запрос `$snapshots` для проверки есть только в `failure-scenarios.md:442` |
| E8. Поменять расписание `silver_upsert` с 5 на 10 минут | index → роль → `guides/add-dag.md` (2) | 1 | `airflow/dags/silver_upsert.py:30` `schedule="*/5 * * * *"`; ADR-007 `DECISIONS.md:117`, ADR-011 `DECISIONS.md:189`; `alerts.yml:90` (`> 900`); `scripts/chaos/silver-kill.sh:6,116` | руководства для смены расписания нет: G7 про новый DAG или задачу (`add-dag.md:5`); из него собирается пауза, согласование (шаг 2) и две таблицы (шаг 10); не названы ADR, порог свежести, chaos-скрипт, около 60 строк документов (R13-08) |
| G2. Проба: `shop.vouchers` до silver | index → роль → `guides/add-source-table.md` (2) | 2 | прогон в лёгкой копии, ниже раздел 2 | по шагам дошёл до зелёных unit-тестов, но список тестов неполон (R13-02, R13-03); строки для таблицы вне Olist и smoke требуют решения владельца, руководство это честно пишет (`add-source-table.md:63`) |
| G3. Проба: `shop.sellers.seller_rating numeric(3,2)` до `dim_sellers` | index → роль → `guides/add-column.md` (2) | 3 | прогон в копии, ниже раздел 3; все предсказания руководства сбылись | A2-01, A2-07, A2-08, A2-09 закрыты; живые шаги (`ALTER`, пауза) Not proven и не исполнялись |

### 2. Проба G2 по шагам (копия `scratchpad/r13g2`, без `data`, `handbook`, `.venv`)

База копии: `pytest tests/unit -q` → `10 failed, 2228 passed, 149 skipped, 7 errors`; все 17 падений от отсутствия `.git` и `data/` (`test_agent_docs`, `test_docs_hygiene`, `test_sample` и др.), в дальнейших сравнениях вычитаются.

| Шаг руководства | Хватает без коллеги? | Факт прогона |
|---|---|---|
| 1. Тест первым: добавить контракт и прочитать, что краснеет | да | только `contracts/silver/vouchers.json`: 45 failed в семи файлах списка; краснеют `test_contracts` (2), `test_reconcile` (2), `test_dags` (1), `test_reconcile_sql` (4), `test_verify_script` (4), `test_chaos_silver_kill` (32) |
| 2. Миграция `003_vouchers.sql`, тест контрактов учит поздние файлы | почти | после расширения `source_tables()` на все файлы верхнего уровня: `amount numeric(12,2)` (как в брифе) молча пропущен регэкспом `COLUMN`, `test_contract_matches_the_source_table[vouchers]` красный «At index 2 diff: amount != issued_at»; с `numeric(12, 2)` зелёный (`29 passed, 4 skipped`). `sqlfluff` LT01 ловит запятую без пробела (R13-06) |
| 4. Контракт и `table.include.list` | почти | все четыре типа поддержаны (`contracts/README.md:27-30`); правило nullable (`"null"` в `type` тогда и только тогда, когда колонки нет в `required`, `streaming/spark_jobs/contracts.py:84-86`) в G2 не сказано (R13-07) |
| 6. `verify.sh` и места с семью таблицами | почти | `git grep` из шага даёт ровно `140` строк в `82` файлах, как написано; не ловит `scripts/chaos/silver-kill.sh:200` «reconcile is not 7/7» (R13-03). Риск с фейком `echo 7` подтвердился: 3 теста `test_verify_script` красные до `echo 8` (R13-04) |
| 10. `SILVER_KEYS`, `TABLES` | да | зелёные `test_dags`, `test_reconcile` |
| Прочие тесты списка | нет | после правок по списку остались красными `test_chaos_silver_kill.py` (литералы «of 7 tables» :225,:425,:448,:455, «7/7» :384, «6 tables differ» :226) и `test_envelope.py:62` `test_fixtures_cover_every_contract_and_every_op` («Extra items in the right set: 'vouchers'»): нужна envelope-фикстура новой таблицы в `tests/fixtures/envelopes/`, руководство её не называет (R13-02). `test_reconcile_postgres.py::test_the_seed_covers_every_table_reconcile_knows` краснеет на хосте, хотя `add-source-table.md:44` говорит «run only in CI» (R13-05) |
| Итог unit | | после фикстуры, литералов и текста `silver-kill.sh:200`: полный прогон совпал с базой копии (`SAME-FAILURES-AS-BASELINE`, `10 failed, 2235 passed`) |
| 7-9, 11, 13-15 (образ, пауза, коннектор, снимок, protect, verify) | по тексту да | не исполнялось: пишут в стенд; порядок и согласования описаны |
| 12. Писатель и строки | нет | откуда строки `vouchers` в Olist и в `data/sample` для smoke, руководство честно говорит «no generator: Not proven»; нужно решение владельца (старый A2-04) |

### 3. Проба G3 по шагам (копия `scratchpad/r13g3`)

| Шаг | Хватает? | Факт прогона |
|---|---|---|
| 2. Миграция верхнего уровня `003_sellers_seller_rating.sql` | да | одна миграция: `27 passed, 4 skipped`, ровно как `add-column.md:62` |
| 5. Свойство в контракте | да | `test_contract_matches_the_source_table[sellers]` и `test_columns_follow_the_contract[sellers]` красные, как `add-column.md:39` |
| 1. Научить тест верхнему уровню | да (код пишет сам инженер) | `evolution_columns()` читает и верхний уровень, `ADD_COLUMN` знает `numeric\(\d+, \d+\)`, плюс тест колонки: `28 passed, 4 skipped` |
| 6. `TABLES` и цепочка dbt | да | `test_gold_columns_exist_in_the_model[dim_sellers]` красный до `dim_sellers.sql`; после `stg_sellers.sql` и `dim_sellers.sql` зелёный; полный прогон совпал с базой (`10 failed, 2229 passed`). Описание колонки в `_core.yml` G3 не называет явно, только ссылкой на G4 (R13-12) |
| 8. `ALTER` с типом `decimal(3,2)` | по тексту да | таблица типов есть (`add-column.md:47-53`); не исполнялось |
| 4, 7, 9-11 | по тексту да | не исполнялось: пауза, образ, unpause, backfill через `UPDATE` пишут в стенд |

## 4. Находки

| # | Серьёзность | Страница:строка | Что не так | Доказательство file:line | Предложение правки |
|---|---|---|---|---|---|
| R13-01 | высокая | `docs/runbooks/airflow-dag-failed.md:30-32` (на сайте `repo/docs/runbooks/airflow-dag-failed.md`) | «`dbt build` skips the children of a failed test, and the marts keep their previous snapshot»: модель, чей тест упал, уже пересобрана. Если тест на `fct_orders`, дашборд читает новую, не прошедшую тест `fct_orders`, а `fct_order_items`, `mart_daily_sales`, `mart_delivery_sla` остаются старыми | dbt docs `reference/commands/build.md` (context7): модель материализуется до своих data tests, откатов нет; `failure-scenarios.md:432` «`fct_orders` was rebuilt before its test ran»; `dbt/dbt_project.yml:24-25` marts = table; Superset читает `fct_orders` (`docker/superset/dashboards/datasets/Lakehouse_Trino_lake_ro/fct_orders.yaml`) | шаг 4: «модель упавшего теста уже пересобрана (тесты идут после модели), её потомки пропущены и держат прошлый снимок; какие таблицы пересобраны: `select committed_at from gold."<t>$snapshots" order by 1 desc limit 3` в `lake_ro`». Тот же оборот в `docs/interview-notes.md:376,572` и `dbt/tests/assert_chaos_break_test.sql:2` |
| R13-02 | средняя | `handbook/docs/guides/add-source-table.md:35-44` (и `.ru.md`) | в списке тестов с семью таблицами нет `tests/unit/test_envelope.py:62` (фикстура на каждый контракт); шаги не называют `tests/fixtures/envelopes/` | прогон G2: `FAILED tests/unit/test_envelope.py::test_fixtures_cover_every_contract_and_every_op` «Extra items in the right set: 'vouchers'»; `test_envelope.py:1-2` фикстуры «shaped after records read from the live topics» | пункт в список и строка в шаг 4: «envelope-фикстура `<table>_c.json` по образцу `tests/fixtures/envelopes/payments_c.json`; после шага 11 заменить записью из живого топика» |
| R13-03 | низкая | `add-source-table.md:43,57` | список называет в `test_chaos_silver_kill.py` только `:17` и `:313`; ещё литералы `:225,:226,:384,:425,:448,:455` и текст скрипта `scripts/chaos/silver-kill.sh:200` «reconcile is not 7/7»; `git grep` шага 6 его не находит | прогон G2: 4 теста chaos красные после правки `TABLES`; `git grep -n '7/7' -- scripts tests` → `silver-kill.sh:200`, `test_chaos_silver_kill.py:384` | дописать строки; в шаблон поиска добавить `\|7/7` |
| R13-04 | низкая | `add-source-table.md:57` | «Risk ... may need the fake to answer 8. Check on a copy» уже проверено | прогон G2: `test_verify_is_ok_when_the_stamp_cannot_be_written`, `..._when_the_tree_cannot_be_stamped`, `test_verify_stamps_the_tree_it_started_on` красные до `echo 8` в `tests/unit/test_verify_script.py:61` | заменить риск фактом с датой 11.12 |
| R13-05 | низкая | `add-source-table.md:44` | «These need a Postgres and run only in CI» неверно для `test_the_seed_covers_every_table_reconcile_knows` (`tests/unit/test_reconcile_postgres.py:205`): он идёт на хосте | прогон G2: этот тест красный локально, без `RECONCILE_TEST_DSN` | «проверка покрытия сида идёт на хосте; остальные тесты файла только в CI» |
| R13-06 | низкая | `add-source-table.md:53` | «matches only the types its regex knows» не говорит, что `numeric` нужен с пробелом `numeric(12, 2)`; `numeric(12,2)` молча пропускается | `tests/unit/test_contracts.py:23` `numeric\((\d+), (\d+)\)`; прогон G2; `sqlfluff lint` → `LT01 Expected single whitespace between comma ','` | полстроки: «пишите `numeric(p, s)` с пробелом, как в `001_schema.sql`; иначе колонку не видит тест, `make lint` ловит LT01» |
| R13-07 | низкая | `add-source-table.md:55` | шаг 4 не даёт правило nullable: `"null"` в `type` ровно у колонок вне `required` | `streaming/spark_jobs/contracts.py:84-86` (`'required' and a null type disagree`); в G3 правило есть (`add-column.md:65`) | одна строка с примером `{"type": ["string", "null"], ...}` |
| R13-08 | средняя | `handbook/docs/guides/add-dag.md:5` (раздел «When to use»); вопрос E8 | нет пути «сменить расписание существующего DAG»: не названы ADR (`DECISIONS.md:117` ADR-007, `:189` ADR-011 «every 5 minutes»), порог `FreshnessAbove15m` (`observability/prometheus/alerts.yml:90` `> 900`, запас падает с 10 до 5 минут, вывод по коду), ожидание chaos-скрипта (`scripts/chaos/silver-kill.sh:6,116`, `SILVER_KILL_START_WAIT:-360`, гипотеза), около 60 строк «5 min» в 36 файлах; тест на расписание отсутствует (образец `tests/unit/test_dags.py:967`) | `airflow/dags/silver_upsert.py:30`; `git grep -nE '(\*/5\|every 5 min\|5 minutes\|5-minute\|5 min\b)' -- ':!docs/planning' ':!*.svg' ':!handbook/docs/diagrams/prototypes' \| grep -iE 'silver\|merge\|upsert' \| wc -l` → `60` | подраздел G7 «Сменить расписание» на 8-10 строк: тест как `test_dags.py:967`, пауза, запись или as-built заметка в ADR, пороги алертов и chaos, команда поиска, согласование владельцем платформы |
| R13-09 | низкая | `handbook/docs/guides/add-dbt-model.md:11` | «Only `make dbt-parse` writes nothing»: не назван `dbt show --select <model>`, который выполняет запрос модели без материализации | dbt docs `reference/commands/show.md` (context7): результаты «aren't materialized in the data warehouse» | строка: «посмотреть строки новой модели без записи: `cd dbt && uv run dbt show --select <model> --limit 20`; работает, если её `ref` уже есть в gold». Не проверено на стенде |
| R13-10 | низкая | `handbook/docs/operations/on-call.md:61-69` (stage :54-62) | для gold назван только `mart_daily_sales --full-refresh`; не сказано, что остальные витрины это `CREATE OR REPLACE` на каждом прогоне, и перезалить их = trigger `dbt_build`; нет ссылки на backfill колонки через `UPDATE` (G3 шаг 11) | `dbt/dbt_project.yml:17-20` (`on_table_exists: replace`); `add-column.md:71` | одна строка в таблицу и ссылка на G3 шаг 11 |
| R13-11 | низкая | `docs/runbooks/airflow-dag-failed.md:30-32` | для «что с витриной» нет запроса проверки; запрос `$snapshots` есть только в `failure-scenarios.md:442` | `select ... from gold."fct_orders$snapshots"` через `lake_ro` работает (раздел 5) | войдёт в правку R13-01 |
| R13-12 | низкая | `handbook/docs/guides/add-column.md:29` (пункт 6) | цепочка dbt названа (stg → dim), но описание колонки в YAML (`dbt/models/marts/_core.yml:193` для `dim_sellers`) только ссылкой на G4; в G4 пример `fct_order_items` | прогон G3: unit-тесты зелёные без YAML; тест `handbook/tests/test_gold_columns_described.py` (коммит `ea04686`) не входит в `make check` (`engineering/tests.md:45`) | полстроки: «и колонка с описанием в `_core.yml` или `_marts.yml` модели» |
| R13-13 | низкая | `handbook/docs/engineering/conventions.md:59` | опечатка «Every every third-party action» | `grep -n "Every every" handbook/docs/engineering/conventions*.md` → `conventions.md:59` | убрать повтор |

## 5. Проверено и чисто

- Якоря `path:line` (`слово`) страниц, скрипт `scratchpad/r13_anchors.py`: `add-source-table.md: 102 ok, 0 bad`, `add-column.md: 84 ok`, `add-dbt-model.md: 37 ok`, `add-dag.md: 52 ok`, `change-process.md: 60 ok`, `on-call.md: 11 ok`, `add-quality-check.md: 41 ok`; RU `add-column.md: 84 ok`, `add-source-table.md: 102 ok`.
- Старый бэклог A2 для роли закрыт на дереве: A2-01 (`add-column.md:24-25`), A2-02 (`change-process.md:70-77`), A2-03 (G2 шаг 4, G3 «Types»), A2-05 (G2 шаг 6), A2-06 (G2 шаг 2), A2-07 (`add-column.md:41`), A2-08 (`add-column.md:45-55`), A2-09 (`add-column.md:29`), A2-13 (`add-dbt-model.md:11`), A2-14 (`on-call.md` backfill, роль пункт 15), A2-16 (`dq-checks.md:126-132`), A2-18 (G2 шаг 8), A2-20 (`change-process.md:36`). A2-04 частично: источник строк назван, генератора нет, решение владельца.
- Предсказания G3 подтвердились прогоном: `27 passed, 4 skipped` до контракта; красные `test_contract_matches_the_source_table[sellers]` и `test_gold_columns_exist_in_the_model[dim_sellers]` в названных местах.
- Счёт `git grep` из G2 шага 6: `140` строк, `82` файла.
- Команда одного теста из `engineering/tests.md:59`: `1 passed in 0.24s`.
- Запрос снимков gold через `lake_ro` (`scratchpad/r13_q1.sql`): `fct_orders 2026-11-20 20:28:20.248 UTC`, `fct_order_items 2026-11-20 20:28:22.448 UTC`, `mart_daily_sales 2026-11-06 16:20:50.759 UTC`, `silver.orders 2026-11-10 13:32:24.814 UTC`.
- RU выборочно (E2 и G3): раздел backfill `ru/operations/on-call.md:54-62` совпадает с EN по фактам и якорям; `ru/guides/add-column.md` той же длины (140 строк), 18 меток Not proven как в EN, есть `27 passed, 4 skipped`, таблица типов и оговорка про `numeric`.

## 6. Не проверено

- Spark-тесты новой таблицы и колонки: `make test-spark SPARK_TESTS=test_silver_upsert.py` (запрещено брифом).
- `make dbt-parse` и `dbt show` на копии G3: `cd scratchpad/r13g3/dbt && uv run dbt parse --profiles-dir . --target ci`; `dbt show` требует стенд.
- Тесты справочника на копии G3 (описание колонки): `uv run pytest handbook/tests/test_gold_columns_described.py -q` на копии с `handbook/`.
- Живые шаги G2 и G3 (`make migrate`, `register.sh`, `ALTER`, пауза, `cdc-snapshot`, `protect.sh`, verify): не исполнялись.
- Запас `FreshnessAbove15m` при `*/10` и ожидание `silver-kill.sh` 360 с: вывод по коду, не прогон (`make alerts-test` с изменённым правилом на копии).
- Шаг `test_reconcile_postgres.py` с `ROWS` для `vouchers` и `seller_rating`: нужен Postgres (`RECONCILE_TEST_DSN`), только CI.
- HTML-сборка `handbook/site/en/` не открывалась; переходы считались по Markdown stage.
- RU-версии E1, E3-E8 и G2 целиком не читались.
- Номера строк исходников `handbook/docs/*` могли сдвинуться: дерево правилось другой сессией во время аудита; перед правкой сверить `grep -n`.

## 7. Инструкции в данных

Текста, адресованного агенту, в прочитанных страницах, коде и выводе не встретилось. Повелительные шаги runbooks и руководств адресованы оператору; не исполнялись.

## Состояние

Запись только в scratchpad: копии `r13copy`, `r13g2`, `r13g3`, `r13sql`, скрипт `r13_anchors.py`, запрос `r13_q1.sql`, логи `r13-*.txt`, этот отчёт. В репозиторий и стенд не писал. `git status --short` в конце: 35 строк чужих правок (`M OPERATIONS.md`, `M docs/runbooks/dq-checks.md`, `M handbook/docs/...` и др.); `git diff --stat` по `dq-checks.md` и `OPERATIONS.md`: 4 и 14 строк, цитированных здесь строк не затрагивают (hunks `dq-checks.md:15`, `OPERATIONS.md:475,575`).
