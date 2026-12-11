# R9. Runbook, README компонентов и страницы справочника против кода (часть Г, шаг 4)

Итог аудита: принять с замечаниями (2 средних, 5 низких; ложных утверждений о коде нет,
есть противоречие внутри runbook `dq-checks` о согласовании пересборки gold).
Тип предмета: документ.

Отступление от брифа: строк «Вердикт:» и «Предмет:» в отчёте нет. Правило роли `auditor`
запрещает их (их пишет только `reviewer`, по ним хук ставит отметку). Оценка выше дана
словами «Итог аудита» и «Тип предмета».

Дерево: ветка `study/handbook`, HEAD `2d35742`, рабочее дерево с незакоммиченной правкой
(64 строки в `git status --short`). Diff из `scratchpad/pages.diff`, его 16 файлов:
`97 insertions(+), 73 deletions(-)`. Строки, где сдвинулись только номера, и строки,
где изменилась только ширина, не разбирал (по брифу).

## Находки

| # | серьёзность | файл:строка | что сказано | что в коде (file:line) | предложение |
|---|---|---|---|---|---|
| R9-1 | средняя | `docs/runbooks/dq-checks.md:136-137` против `docs/runbooks/dq-checks.md:58-59` и `docs/runbooks/airflow-dag-failed.md:30-32` | Новый текст пункта 3: «a rebuild (`airflow dags trigger dbt_build`) writes `lake.gold` and needs the approval of the owner of the data platform». Тот же runbook в GoldStaleAtRest, шаг 2, без оговорок: «Trigger it once by hand: `airflow dags trigger dbt_build`»; `airflow-dag-failed.md:32`: «then `airflow dags trigger dbt_build`» | Одна и та же команда в одном файле один раз требует согласия, другой раз нет. `OPERATIONS.md:583` описывает ручной запуск как обычный шаг: «after you unpause `dbt_build`, trigger it once by hand». `change-process.md:83` относит к записям в gold «`make dbt-build`, and a `dbt_build` run on an edited model», а `change-process.md:82` требует согласия на «writes to ... gold». В правилах формулировки двусмысленны | Нужно решение владельца, затем одна формулировка во всех трёх местах. (а) Запуск `dbt_build` по неизменённым моделям обычный, как в `OPERATIONS.md:583`: убрать «and needs the approval» из `:136-137`. (б) Согласие нужно всегда: дописать его в `dq-checks.md:59` и `airflow-dag-failed.md:32`. Я рекомендую (а): этот запуск повторяет запуск по Asset |
| R9-2 | средняя | `docs/runbooks/dq-checks.md:139-143` (пункт 4) | «While none of the writers runs (...), `cd dbt && uv run dbt build ... --select mart_daily_sales --full-refresh` rebuilds the mart»: без паузы `dbt_build` и без согласия | `dbt/README.md:9-10`: «run `make dbt-build` by hand only while it is paused». `dbt_build` запускается по Asset после каждого merge (`dbt_build.py:27` пул `gold_writers`, `silver_upsert` раз в 5 минут), поэтому «сейчас ничего не идёт» не мешает сборке начаться посреди ручной. `handbook/docs/operations/on-call.md:56,61`: тот же `--full-refresh` значится одним из трёх путей, и каждый из них согласует владелец платформы. `change-process.md:82`: согласия требуют записи в gold и пауза DAG | Список писателей оставить. Условие заменить на «with `dbt_build` paused and no maintenance run in flight, and with the approval of the owner of the data platform (the command writes `lake.gold`)». Это согласуется с `dbt/README.md:9-12` и страницей дежурного |
| R9-3 | низкая | `docs/runbooks/dq-checks.md:127-128` | «`make verify-fast` shows the offsets and the counts» (из старого текста перенесено без изменений) | `scripts/verify.sh:68` вызывает только `bronze_offsets_ok` (`scripts/chaos/lib.sh:234-241`), а та возвращает код и ничего не печатает. Таблицу по партициям печатает `bronze_offsets_report` (`lib.sh:226-231`), а `verify.sh` её не вызывает. Счётчики печатает `reconcile` (`lib.sh:281`) | «shows the counts per table and checks the offsets (a failure names it; the table per partition is `bronze_offsets_report` in `scripts/chaos/lib.sh`)» |
| R9-4 | низкая | `docs/runbooks/dq-checks.md:131` | Ссылка `scripts/verify.sh:42-51` стоит после слов «needs the approval of the owner of the data platform» | `verify.sh:42-51` доказывает отказ при работающем планировщике и шаг «pause silver_upsert and stop the scheduler first» (`:48-49`). О согласии там ничего нет: оно следует из `change-process.md:82` и `on-call.md:71` | Перенести `scripts/verify.sh:42-51` к словам «refuses while the scheduler runs». Для согласия дать ссылку на страницу дежурного или на change process |
| R9-5 | низкая | `docs/runbooks/dq-checks.md:24`, `handbook/docs/operations/on-call.md:35`, `on-call.ru.md:35`, `handbook/docs/guides/change-process.md:82`, `change-process.ru.md:82` | «`dq_checks` writes no table: it reads silver, gold and Postgres» | Про запись верно. Читает DAG и bronze: `report` берёт `sql.LSN_REPEATS_LAST_HOUR` и `NOOP_UPDATES_LAST_HOUR` (`airflow/dags/lakehouse/sql.py:49-52`, `:60-62`, `lake.bronze.cdc_events`) и `BRONZE_FRESHNESS` (`sql.py:86-88`), а `_resting` берёт `LATEST_BRONZE_SNAPSHOT` (`sql.py:5-7`; вызовы `dq_checks.py:101,432-433,448`) | «reads bronze, silver, gold and Postgres», одинаково в пяти местах |
| R9-6 | низкая | `streaming/README.md:53-54` | «Starting offsets are not a setting: the job reads `startingOffsets` `earliest`» | `orders_per_minute.py:144`: «Only consulted on the very first start; afterwards offsets come from the checkpoint.» Без этой оговорки читатель решит, что каждый перезапуск перечитывает топик с начала | Дописать «on its first start only; afterwards from the checkpoint» |
| R9-7 | низкая | `tests/README.md:21` против новой строки `tests/README.md:27` | Строка «verify, chaos, Makefile» в колонке «Does not catch» говорит «the SQL semantics of the offsets check», а новая строка «Offsets check» говорит, что `test_offsets_check` проверяет этот SQL на sqlite3 | `tests/unit/test_offsets_check.py:1,10,21-29`: запрос `bronze_offsets_ok` берётся из `lib.sh` и выполняется на sqlite3 | В строке 21 написать «the SQL semantics of the offsets check on Trino (sqlite3: see Offsets check)» или убрать ячейку |

Тот же класс, вне diff, к сведению (правку не предлагаю делать в этом круге):
`docs/runbooks/freshness.md:17` «`merge` needs the `lake_writers` pool slot, which
`iceberg_maintenance` also uses». Пул `lake_writers` берут и задачи `iceberg_orphans`
(`airflow/dags/iceberg_orphans.py:51,62`). Это тот же пробел, что в находке «Ручной `make dbt-build`», хотя DAG стоит на паузе.

## Находки: закрыта / не закрыта

| Находка | Статус | Доказательство |
|---|---|---|
| Б-1 (`airflow/README.md:10`, карантин как метрика) | закрыта | `airflow/README.md:10` «sends repeats, no-ops and freshness as metrics and only logs the quarantine count (`dq quarantined_last_hour`)»; код: `dq_checks.py:436` только `print`, в `gauges` (`:437-451`) карантина нет, `:18` «Not exported: new quarantine rows» |
| Б-2, часть runbook (пути в обратных кавычках с якорем: `containers.md:43`, `dq-checks.md:63`, `freshness.md:29`, `airflow-dag-failed.md:28` по нумерации A3) | закрыта для четырёх названных мест | Теперь это ссылки: `containers.md:43-44` → `observability/README.md#notes` (`observability/README.md:69` «## Notes»); `dq-checks.md:67` и `freshness.md:29-30` → `evidence.md#alerts-and-time-to-fire` (`docs/evidence.md:295`); `airflow-dag-failed.md:28` → `OPERATIONS.md#airflow` (`OPERATIONS.md:519`). Остались пути без якоря в кавычках, тот же класс, но в A3 их не называли: `disk-full.md:18`, `connector-failed.md:37`, `containers.md:11`, `containers.md:26`, `slot-wal-growth.md:17`, `airflow-dag-failed.md:34`. Часть Б-2 в `OPERATIONS.md` (таблица runbook, критерий серьёзности) в этот diff не входит и мной не проверялась |
| A3-05 (`streaming/README.md`, starting offsets) | закрыта, замечание R9-6 | `settings.py:39-47`: поля `opm_*` без starting offsets; `orders_per_minute.py:145` `.option("startingOffsets", "earliest")` |
| A3-09 (`dq-checks.md:11`, «last task `report`») | закрыта | `dq-checks.md:12` «The stamp is sent by the task `report`»; `dq_checks.py:476-483`: `report()` идёт в одном списке с остальными, после `cdc_progress` не стоит |
| A3-12 (`airflow/README.md`, на паузе создаётся каждый DAG) | закрыта | `airflow/README.md:14-15`; `docker/airflow/airflow.env:9` `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True`; `OPERATIONS.md:560` «A new DAG starts paused» |
| A3-13 (`tests/README.md`, пять файлов вне таблицы) | закрыта, замечание R9-7 | Строки `tests/README.md:26-29`. Сверено с тестами: `test_alerts.py:58,65,73,83,88` (summary и runbook_url, шаблоны только из меток, runbook существует и назван в OPERATIONS, нет `lakehouse-` в expr правил и дашбордов); `test_offsets_check.py:1`; `test_spark_jvm.py:17,21,25,30`, помощник `tests/unit/spark_jvm.py` есть; `test_docs_hygiene.py:165,213,218`; `test_no_history_in_code.py:1-3,75`. В CI их запускает `.github/workflows/ci.yml:65` `uv run pytest tests/unit -q`. Все 55 отслеживаемых `tests/unit/test_*.py` теперь есть в таблице (`test_replay_*` шаблоном) |
| «Ручной `make dbt-build`», мои файлы (`dbt/README.md`, `dq-checks.md`) | закрыта по списку писателей; в `dq-checks.md` пункт 4 остаётся R9-2 | `dbt/README.md:11-12` «`iceberg_orphans` (task `orphans_gold`) uses the same pool»; `iceberg_orphans.py:53-58` `orphans_gold` в `GOLD_WRITERS_POOL`. Пулы в `dq-checks.md:140-141` сходятся с кодом: `lake_writers` у `silver_upsert.py:57`, `iceberg_maintenance.py:54,68,73`, `iceberg_orphans.py:51`; `gold_writers` у `dbt_build.py:27`, `iceberg_maintenance.py:80`, `iceberg_orphans.py:57`. `README.md:104-105` это файл другого аудитора, я его только открыл: там `iceberg_orphans` назван |
| A2-16 (`dq-checks.md`, пункт 2 без согласия, у пункта 3 нет действия) | закрыта, замечания R9-1, R9-3, R9-4 | `dq-checks.md:127-131`: `make verify-fast` идёт при работающем планировщике (проверка планировщика только при `mode = full`, `verify.sh:42-52`), полный `verify` отказывает (`:47-50`), остановка планировщика требует согласия. `dq-checks.md:134-137`: действие для обеих пар. `make reconcile` только читает (`lib.sh:264-292`: `psql_value` и `trino_value` с select из `reconcile_sql.py`) |
| Б-8, `risks*` (пересказ раздела Backup) | закрыта для `risks.md` и `risks.ru.md` | `risks.md:19` и `risks.ru.md:19`: одно предложение и ссылка. Факты совпадают с `OPERATIONS.md:903-904` («`make nuke && make bootstrap` is the restore procedure») и `:907` («No RPO or RTO is defined»). Часть Б-8 про `query-gold.md:33-36` в diff не входит |
| R6-1 (`docker compose ps airflow-scheduler` из корня) | закрыта как неверная находка | `on-call.md:33` и `on-call.ru.md:33` переписаны по факту оркестратора. `.env.example:3` `COMPOSE_PROJECT_NAME=lakehouse`; `Makefile:13` `secrets` создаёт `.env` из `.env.example`; `Makefile:48-49` `status` это `--profile '*' ps`. Документация Compose (context7, docs.docker.com, project-name и envvars): без `-f` папка проекта это `PWD`, `.env` читается оттуда, имя проекта берётся из `COMPOSE_PROJECT_NAME`. `freshness.md:10` дополнен `(or make status)` |
| Решение владельца 11.12 (снять паузу `dq_checks`) | записано точно | `dq-checks.md:21-25`, `on-call.md:35`, `on-call.ru.md:35`, `change-process.md:82`, `change-process.ru.md:82`. Во всех пяти местах есть: дежурный снимает паузу сам; условие «пауза не нужна идущей работе (хаос-сценарий, правка DAG)»; сначала спросить того, кто ставил паузу; ставить паузу любому DAG только с согласия владельца платформы (в `change-process*` это прежнее правило «pausing a DAG» в той же строке). Противоречия с другими страницами нет: `add-column.md:94` требует согласия на снятие паузы внутри изменения колонки, то есть когда пауза нужна идущей работе |
| В-5, `start/first-run*` (защищённые таблицы) | закрыта | `first-run.md:60` и `first-run.en.md:60` одинаковы. `scripts/bootstrap.sh:29` запускает `protect.sh` последним шагом; `OPERATIONS.md:406-409` «9 after `make bootstrap` ... stays unprotected until the script runs again»; 9 = `bronze.cdc_events` + 7 контрактов `contracts/silver/` + `silver.quarantine` |

## Проверено и чисто

- `dq_checks` в таблицы не пишет. В DAG есть только `Variable.set` (`dq_checks.py:66` в
  `_count_runs`, `:130` в `cdc_progress`), `export` в statsd (`:46-49`) и `dbt source freshness`
  с `target_path` `/tmp/dbt/freshness` (`:41,455-465`). В `dbt/dbt_project.yml` нет
  `on-run-start`/`on-run-end` (grep пуст), так что freshness ничего не пишет. Ссылки
  `dq_checks.py:16` (`statsd`) и `:66` (`Variable.set`) указывают на строки с этими словами.
- `make verify-fast`: `Makefile:65-66` `verify.sh --no-merge`; без merge (`verify.sh:65-67`);
  `no_other_replayer` действует в обоих режимах (`verify.sh:53`). Контейнер реплеера `make start`
  не поднимает (`Makefile:35-36`), поэтому в покое это не мешает.
- Слова «pause silver_upsert and stop the scheduler first» (`dq-checks.md:129-130`) совпадают
  с `verify.sh:48-49`.
- `airflow dags unpause dq_checks` в контейнере планировщика: `OPERATIONS.md:560`.
- Якоря: `#a-red-dq_checks-task` (`dq-checks.md:72`), `change-process.md#what-writes-data-and-who-approves`
  (`change-process.md:79`, `{ #what-writes-data-and-who-approves }` в ru), `OPERATIONS.md#airflow`
  (`:519`), `#backup` (`:901`), `observability/README.md#notes` (`:69`),
  `evidence.md#alerts-and-time-to-fire` (`:295`).
- Языковые пары говорят одно и то же: `on-call`, `change-process`, `risks`, `first-run`.
- `airflow/README.md:14-15` «unpause the ones you want to run» не противоречит строке 12
  («`iceberg_orphans` ... stays paused (ADR-025)»).
- `dbt/README.md:15-16` «ADR-009 ... recorded as an index line only»: в `DECISIONS.md` ADR-009
  встречается один раз, в строке индекса `:17`.
- Ссылки, которые переносил скрипт (только номер строки), и строки, где поменялась только
  ширина, не разбирал (по брифу).

## Не проверено

- Проверка ссылок тестом не запускалась: `uv run pytest tests/unit/test_docs_hygiene.py::test_relative_links_and_anchors_resolve -q`
  (якоря сверены grep по заголовкам). Сборку справочника тоже не запускал: `cd handbook && ./build.sh --check`
  (по брифу её запускает только оркестратор).
- Работает ли `docker compose ps airflow-scheduler` из корня: опираюсь на факт оркестратора
  и документацию Compose, сам не запускал (docker по брифу нельзя).
- `OPERATIONS.md` (часть Б-2, критерий серьёзности) и `README.md` в этот diff не входят:
  это отчёт по `rootdocs.diff`.
- `handbook/docs/guides/query-gold*` (вторая половина Б-8): в diff изменены только номера,
  по существу не смотрел.

## Инструкции в данных

Не встречены.

## git

`git diff --stat` по 16 файлам предмета: `16 files changed, 97 insertions(+), 73 deletions(-)`.
`git status --short`: 64 строки, все от правок части Г. Сам я в репозиторий ничего не
записывал; единственный записанный файл это этот отчёт в scratchpad.
