# F. Изменения вне handbook/ в PR #2 против кода, и не ослаблены ли проверки (`origin/main..study/handbook`)

Диапазон: `origin/main` = `b969e2f`, HEAD = `45e99ad` (в PR head `4fbc0b8`; `45e99ad` не запушен, `git diff --stat 4fbc0b8..45e99ad`: только `docs/HANDOFF.md`, `docs/NEXT_SESSION.md` и `docs/planning/archive/HANDOFF-2026-12-08.md`).

## Итог

- Факт: путь данных не менялся. Вне Markdown и `docs/` в диапазоне только `dbt/models/marts/_core.yml`, `_marts.yml` (там только `name` и `description`), `.gitignore` и `.pre-commit-config.yaml`. Тесты, скрипты, Makefile, CI, `.claude`, pyproject, SQL, Spark, DAG, compose и миграции не тронуты.
- Факт: все 81 колонка 8 моделей gold описаны и совпадают с живым `lake.gold` (лишних и пропущенных нет). Описания не противоречат SQL; пять утверждений описаний подтверждены `select` на стенде. Примечания ADR-005, -025, -029 и строка индекса верны коду и стенду.
- Факт: ослабления проверок в диапазоне нет. Новый exclude pre-commit узкий: 7 файлов логотипов, sha256 каждого совпадает с `LICENSES.md`.
- Находки: одна средняя и две низкие. Тело PR пишет, что проверяется «every `file:line` reference of the pages», но 174 ссылки на 16 страницах handbook не проверяет ни один тест. Тест описаний gold не замечает новую модель без yml. Диапазон строк в runbook на одну строку короче функции.
- Замечание: пока шёл аудит, кто-то другой изменил рабочее дерево (` M tests/unit/test_workflows.py`, `?? .github/workflows/handbook.yml`, mtime 19:24 UTC). Это не мои правки, в отчёт они не входят.

## Оценки

- Верность документов вне handbook коду: 5 из 5. Около 60 утверждений и ссылок `file:line` сверены, расхождение одно, на одну строку.
- Описания колонок gold: 5 из 5. Полнота подтверждена по живому стенду, смысл по SQL и данным.
- Неослабление проверок: 4 из 5. Ослаблений нет, но заявленный в PR охват проверки ссылок шире настоящего.
- Тесты handbook: 4 из 5. Есть отрицательные тесты, мутации ловятся; два пробела по охвату.

## Сильные стороны

- Тест описаний gold сравнивает yml с выходными колонками SQL в обе стороны и проверяет, что описание непустое. Мутация «пустое описание» и «колонка не в SQL» даёт ошибку: `handbook/tests/test_gold_columns_described.py:23-45`, `:57-100`.
- Проверка якорей ловит неверную строку: мутация `dq_checks.py:150` (`silver_lag_seconds`) даёт `anchor ... is not on lines 150-150` (`handbook/tests/test_guides.py:202-234`).
- Номер строки в прозе на страницах `data/` ловится: мутация «line 26» даёт `line number in prose 'line 26'` (`handbook/tests/test_data_refs.py:34-44`).
- Ссылки `file:line` в изменённых документах вне handbook записаны с якорем-словом, например `docker/compose.yaml:538` (`airflow/dags`) в `docs/runbooks/containers.md:77`. Это легко сверить.

## Старый бэклог

Вне брифа: бриф задаёт проверку диапазона PR, а не прежний бэклог.

## Находки «делать»

| # | серьёзность | файл:строка | что не так | сценарий | как проверить (команда) | предложение |
|---|---|---|---|---|---|---|
| F-01 | средняя | тело PR #2 (`gh pr view 2`), строка «checks links (lychee, offline), typos and every `file:line` reference of the pages»; охват тестов: `handbook/tests/test_guides.py:290-299`, `test_data_refs.py:48-51`, `test_lessons.py:276-277`, `test_facts_refs.py:195-204` | Ссылки проверяются только на страницах `guides/`, `data/`, `learn/` (якорь и диапазон) и в `diagrams/*/facts.md` (только диапазон). На `engineering/conventions*`, `engineering/tests*`, `operations/on-call*`, `architecture/building-blocks*`, `architecture/runtime*`, `start/*` их 174, и ни диапазон, ни якорь там никто не проверяет; у 122 из них якоря нет | Правка `OPERATIONS.md` или `Makefile` сдвигает строки. `on-call.md` (41 ссылка, в основном на `OPERATIONS.md` и `Makefile`) начинает указывать мимо, а `./build.sh --check` остаётся зелёным. Сейчас все 174 в диапазоне, около 50 сверены выборочно и верны | `python3 -I <scratchpad>/audit/F-work/scan_refs.py` -> `('other', 'refs') 174`, `('other', 'no_anchor') 122`; `grep -n "anchor_problems\|check_facts(" handbook/tests/*.py`: вызовы только в test_guides, test_data_refs, test_lessons, test_facts_refs | Дешевле всего: исправить формулировку тела PR (guides, data, lessons с якорем; facts только диапазон). Полнее: тест на все `handbook/docs/**/*.md`, кроме `facts.md` и сгенерированных, с `check_facts` и `anchor_problems`; сначала тест на отказ на копии `on-call.md` со сдвинутой строкой, затем дописать якоря к 122 ссылкам |
| F-02 | низкая | `handbook/tests/test_gold_columns_described.py:27-44` | Цикл идёт по моделям из yml. Модель, у которой есть `.sql` в `dbt/models/marts/`, а записи в yml нет, не видна; число 8 зашито и сверяется только с yml | Новая витрина без yml не попадает в справочник колонок, тест зелёный | Мутация в копии: `PYTHONDONTWRITEBYTECODE=1 uv run --project  --offline python -B <scratchpad>/audit/F-work/mutate.py <scratchpad>/audit/F-work/mut` -> `A1 new SQL model without yml: []` | Сравнить множество `*.sql` в `marts/` с именами моделей yml; тест на отказ: лишний `mart_new.sql` в tmp-копии |
| F-03 | низкая | `docs/runbooks/containers.md:76` | `scripts/report.sh:26-52`: функция `stopped_containers` кончается `}` на строке 53, вызов на строке 55 (`sed -n 50,56p scripts/report.sh`: строка 52 это `fi`, 53 это `}`) | Ссылка почти верна, читатель не увидит закрывающую скобку и вызов | `sed -n '26p;52,55p' scripts/report.sh` | `scripts/report.sh:26-55` или `:26-53` |

## Находки «не делать»

| ID | что | почему не делать |
|---|---|---|
| F-n1 | В `facts.md` у 669 ссылок проверяется только диапазон, якоря нет | Так задумано и записано в `handbook/tests/test_facts_refs.py:1-20`; переписывать 669 строк ради якорей дорого |
| F-n2 | Якорь доказывает, что слово стоит на строке, но не смысл | Предел признан в `handbook/tests/test_data_refs.py:14-15` («The anchor proves the word is on the lines, not that the line still says what the page claims») |
| F-n3 | `_typos.toml`: исключены `*.svg`, `*.bpmn`, `*.png` и слова из hex 7-40 знаков | Текст SVG генерируется из исходников схем; hex-фильтр нужен для коротких хэшей, и ложных пропусков почти не даст |
| F-n4 | Тест описаний не ловит описание, противоречащее SQL (мутация A2: «Processing time (_updated_at), in cents» -> `[]`) | Семантику тестом не проверить; это задача ревью, сделана вручную ниже |

## Проверено и чисто

Путь данных и проверки (пункты 4 и 6):
- `git diff --stat origin/main..HEAD -- dbt/models dbt/macros dbt/tests dbt/seeds dbt/dbt_project.yml streaming airflow/dags docker oltp contracts scripts Makefile observability superset pyproject.toml uv.lock .github .claude tests` -> только `_core.yml | 82`, `_marts.yml | 5`, `streaming/README.md | 11`, `tests/README.md | 7` (два последних это Markdown). Утверждение PR «no SQL model, Spark job, DAG, compose service or migration differs» верно. Оговорка: `git diff --stat origin/main..HEAD -- '*.sql'` находит 4 SQL-фикстуры в `handbook/tests/fixtures/gen_reference/`, к моделям они не относятся.
- `git diff origin/main..HEAD -- tests scripts Makefile .github .claude pyproject.toml` пуст: assert не удалялись, skip, xfail и exclude не добавлялись.
- `.pre-commit-config.yaml:11,13`: exclude `^(data/sample/|handbook/docs/diagrams/_icons/.*\.(svg|png)$)` только для `trailing-whitespace` и `end-of-file-fixer`. Под него попадают 7 файлов (`git ls-files handbook/docs/diagrams/_icons`). sha256 всех 7 есть в `LICENSES.md` (цикл `sha256sum` + `grep`: 7 раз `match`); `LICENSES.md` под regex не попадает. Хуки `check-*`, `detect-private-key`, `gitleaks` не тронуты. Дыры нет.
- `.gitignore`: `handbook/site/`, `handbook/.cache/` это выход сборки и кэш (`handbook/build.sh:4,23,91,119`). `git ls-files handbook/site handbook/.cache | wc -l` -> `0`, `git ls-files -i -c --exclude-standard` пуст. Ничего нужного это правило не прячет.
- `handbook/zensical*.toml:130-131` `not_found = "ignore"` с комментарием «Missing targets are caught by lychee on the built site; anchors stay validated by Zensical». `handbook/lychee.toml`: `offline = true`, `include_fragments = "anchor-only"`, `exclude_path` только сгенерированные `dbt-docs/` и `lineage-colibri/`. Замену проверки вижу, сам не прогонял (см. «Не проверено»).
- CI PR: `gh run view 48854942802 --json jobs` -> 12 джобов, все `success`, head `4fbc0b8`. Совпадает с «12 проверок ci зелёные» в HANDOFF.
- Тесты handbook не входят в `make check` и CI (`pyproject.toml:69` `testpaths = ["tests"]`), их запускает только `build.sh --check` (`handbook/build.sh:166-167`). Тело PR это и пишет: «Not in this PR: a handbook CI workflow». Отклонением не считаю.

Описания gold (пункт 2):
- `select ... from lake.information_schema.columns where table_schema='gold'` по 8 моделям, сравнение с yml скриптом `<scratchpad>/audit/F-work/cmp_cols.py`: у каждой модели `in_yml_not_live=[] in_live_not_yml=[] no_desc=[] dups=[]` (fct_orders 22, fct_order_items 14, dim_customers 8, dim_products 10, dim_sellers 4, mart_daily_sales 9, mart_delivery_sla 7, mart_seller_performance 7).
- Деньги decimal: `price`, `freight_value` `decimal(10,2)`; `items_value`, `payment_value`, `gmv`, `canceled_gmv` `decimal(38,2)`. `double` только у долей и средних, и эти колонки в диапазоне не менялись.
- SQL против описаний: `fct_orders.sql:23-34` (`delivery_days` при любом статусе, `is_late` только при delivered); `int_orders_enriched.sql:88,107` (`payment_installments_max` без coalesce); `dim_customers.sql:66-81` (`orders_count`, `is_repeat`); `stg_products.sql:5-6` (переименование `lenght`); `fct_order_items.sql:18` (`updated_at`); `mart_seller_performance.sql:11,73` (`purchase_month`, `orders_count` по всем статусам). Даты везде от `order_purchase_timestamp`; `updated_at` везде назван временем обработки.
- Данные (Trino): `dd_not_delivered 6` (delivery_days бывает и не у delivered), `late_null_with_date 0`, `pim_null 1, pim_null_paid 0`, `no_items 793` (совпадает с `_core.yml:4`), dim_products `n_name 610, n_w 2`, dim_customers `rep 2883 = oc 2883`.

DECISIONS.md (пункт 3):
- ADR-005 «9 after make bootstrap»: `scripts/bootstrap.sh:29` вызывает `protect.sh` последним; `protect.sh:51` берёт только `bronze silver`; `make start` поднимает профили `core` и `query` (`Makefile:37`), `spark-orders-per-minute` идёт в профиле `stateful` (`docker/compose.yaml:355`) и создаёт таблицу сам (`orders_per_minute.py:138` `ensure_table`). На стенде (`select ... from tabular` в БД `lakekeeper`): 10 таблиц bronze и silver с `protected = t`, включая `silver.orders_per_minute`. Совпадает с `OPERATIONS.md` («all 10 are protected since»); у `gold` и `demo` `f`.
- ADR-025: `iceberg_maintenance.py:42` `params={"expire_and_compact": False}`, `:89-92` Spark-шаги и `expire_gold` идут за переключателем. `iceberg_orphans` на паузе: `select dag_id, is_paused from dag` -> `iceberg_orphans|t`. Снимки: `select min(committed_at) from lake.silver."orders$snapshots"` -> `2026-10-23 16:05:34 UTC`.
- ADR-009 записан только строкой индекса (`DECISIONS.md:17`, раздела `## ADR-009` нет). Это подтверждает `dbt/README.md`.

Документы вне handbook (пункт 1), ссылки `file:line` сверены `sed -n`:
- `ARCHITECTURE.md:88` `silver_upsert.py:140-167`: окно дедупликации (140-150) и `merge_sql` (153-167). `compose.yaml:425` `oltp-replayer`, `Makefile:77-78` `replay-live`. Анкоры `OPERATIONS.md#maintenance` (`:798`) и `#ci` (`:840`) есть; `uv run --offline pytest -p no:cacheprovider tests/unit/test_docs_hygiene.py tests/unit/test_no_history_in_code.py -q` -> `30 passed`.
- `README.md:8` «about 99 000 orders»: в CSV 99 441 строка; на стенде `shop.orders` 96 358, но фраза говорит о датасете. Тег релиза есть: `git tag` -> `v1.0`, `v1.0.1`. «CI has 6 jobs»: `ci.yml` (lint-and-test, hadolint, alerts-test, spark-tests, airflow-image, minio-images).
- `airflow/README.md`: `dq_checks.py:436` quarantine только в `print`, гейджи `:437-451`; `docker/airflow/airflow.env:9` `DAGS_ARE_PAUSED_AT_CREATION=True`.
- `dbt/README.md`, `README.md:105`: `iceberg_orphans.py:53-57` `orphans_gold` в `GOLD_WRITERS_POOL`.
- `streaming/README.md`: `orders_per_minute.py:144-145` (комментарий и `startingOffsets earliest`); в `settings.py:39-47` нет `opm_starting_offsets`.
- `tests/README.md`: `test_alerts.py`, `test_offsets_check.py` (sqlite3, `:4,22`), `test_spark_jvm.py` и `spark_jvm.py`, `test_docs_hygiene.py`, `test_no_history_in_code.py` существуют, и тесты в них такие, как описано.
- `OPERATIONS.md`: 16 правил, 5 `page` и 11 `warn` (`alerts.yml`, подсчёт по `severity`); `pipeline-health.json:57` это выражение `ALERTS{alertstate="firing"}` панели `Firing alerts` (`:18`). Строка `lint-and-test` совпадает с `ci.yml:53-76` (shellcheck `:56`, `FAIL_ON_SKIP` `:68-71`). `SUPERSET_DATA_ANCHOR` по умолчанию `2026-07-01` (`compose.yaml:775,848`, `.env.example:73`); `max(order_purchase_timestamp)` -> `2026-07-18`. Отказ при работающем планировщике: `Makefile:95-101`, `scripts/verify.sh:42-51`; `LocalExecutor` (`airflow.env:3`); у `dbt_build` нет ретраев (`dbt_build.py:3`). Asset и Variable: `silver_upsert.py:47,56,64`. `airflow dags list-runs <dag_id> --state running` для Airflow 3 верен (context7, cli-and-env-variables-ref: `[--state queued, running, success, failed] ... dag_id`). `sed -i` для `REPLAY_DATA` работает: строка `REPLAY_DATA=raw` идёт в `.env` из `.env.example:9` (`scripts/make_env.py`).
- `docs/runbooks/airflow-dag-failed.md`: `failure-scenarios.md:432` («`fct_orders` was rebuilt before its test ran»); три последних снимка `fct_orders`: `2026-11-20 20:28:20.248 UTC`, `20:12:54`, `2026-11-12`, как и написано.
- `docs/runbooks/containers.md`: `compose.yaml:538,539,483,618,644,645` это монтирования папок из текста; `:700-701` `pg_up`; `alerts.yml:91` `last_over_time`, `:102` `for: 15m`; `prometheus.yml` содержит 8 `job_name` в строках 10-31 (диапазон 10-33 их покрывает). `postgres-exporter` монтирует один файл (`compose.yaml:694`).
- `docs/supply-chain.md`: `compose.yaml:205` и `docker/minio/Dockerfile:40` содержат `RELEASE.2025-08-13T08-35-41Z`; заголовки `## ADR-004 Object storage` и `## ADR-026 MinIO and mc built from the pinned source` есть.
- `docs/img/architecture.svg`: `oltp_replayer` 0 раз, `>replayer<` 1 раз.

## Разрыв с продом

- Тесты handbook идут вне CI, пока нет workflow `handbook` (P08). Зелёный `main` ничего не говорит о справочнике.
- Ссылки `file:line` на страницах без якоря устаревают молча (F-01). В проде генерировали бы ссылки или проверяли бы их в CI.

## Не проверено

- Что lychee ловит битую внутреннюю ссылку при `not_found = "ignore"`. Прогон нужен на копии справочника с намеренно битой ссылкой; `./build.sh` брифом запрещён: `cd handbook && ./build.sh --check`.
- `1333 passed` и `build ok` сам не повторял, это факты оркестратора: `uv run pytest handbook/tests -q`.
- `gitleaks git --log-opts=origin/main..HEAD` из тела PR: `gitleaks git --log-opts=origin/main..HEAD`.
- Тексты внутри `docs/HANDOFF.md` и `docs/NEXT_SESSION.md` (журнал и состояние) по существу не сверял. Число 12 проверок CI подтверждено, остальное это история сессий.
- Наблюдение 11.12 про `Exited (127)` у `postgres-exporter`: его не воспроизвести без перезапуска хоста.

Инструкций в данных не встретил. Окон подтверждения и отказов не было. Около 19:22-19:26 UTC том `/tmp` был полон, два служебных вызова упали; оба повторены, на результаты это не повлияло.

`git status --short` в конце (изменения не мои, появились в 19:24 UTC):
```
 M tests/unit/test_workflows.py
?? .github/workflows/handbook.yml
```
`git diff --stat`: `tests/unit/test_workflows.py | 78 +++++-, 1 file changed, 77 insertions(+), 1 deletion(-)`. HEAD `45e99ad` не менялся.
