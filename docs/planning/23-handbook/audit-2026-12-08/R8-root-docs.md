# R8. Документы-источники: правки части Г против кода (11.12.2026)

Оценка: принять с замечаниями. Это оценка аудитора, не вердикт гейта.
Объект: документ. Это `README.md`, `OPERATIONS.md`, `ARCHITECTURE.md`, `docs/supply-chain.md`,
`docs/failure-scenarios.md` и `docs/img/architecture.svg` в рабочем дереве ветки `study/handbook`,
HEAD `2d35742`.

Строк `Вердикт:` и `Предмет:` в отчёте нет: роль аудитора их запрещает, отметку гейта пишет
только `reviewer`. Поэтому они заменены на «Оценка» и «Объект».

Вход сверен с деревом. Вывод `git diff -- <5 файлов>` совпадает с `rootdocs.diff`
(`diff ... && echo SAME` -> `SAME`). Строки, которые только переразбиты по ширине, не разбирались.

## Находки

Серьёзность по брифу. Высокая: неверная команда или неверное представление о данных и гарантиях.
Высоких нет.

| # | серьёзность | файл:строка | что сказано | что в коде (file:line) | предложение |
|---|---|---|---|---|---|
| R8-1 | средняя | `OPERATIONS.md:678-681` | «they watch the path into bronze (connector, slot, bronze driver). The other 11 rules, on silver, gold, DAGs, containers and scraping, are `warn`. No document states a criterion for the split: this is how the file reads.» | Два правила `warn` из 11 стоят на том же пути в bronze. `alerts.yml:37-44`: `SlotWalHeldIdle` на `slot_name="shop_slot"`, `severity: warn`. `alerts.yml:139-147`: `CdcStalledSourceWrites` «the replication slot has not moved», `severity: warn`, `runbook_url: docs/runbooks/connector-failed.md`. Значит, фраза «other 11 ... on silver, gold, DAGs, containers and scraping» неверна. Читатель выведет критерий «путь в bronze = page», а файл ему противоречит. Счёт верен: page 5 (`alerts.yml:14,28,55,65,81`), warn 11. | «The other 11 are `warn`; two of them watch the same path: `SlotWalHeldIdle` (the slot held over 64 MiB for an hour) and `CdcStalledSourceWrites` (the slot did not move for two `dq_checks` runs). No document states a criterion for the split.» Убрать «this is how the file reads». |
| R8-2 | низкая | `OPERATIONS.md:681-683` | «The label routes nothing, because there is no Alertmanager (ADR-023); it only shows in the `ALERTS` series and in the "Firing alerts" panel» | Отсутствие Alertmanager уже сказано 15 строками выше: `OPERATIONS.md:667` «No Alertmanager (ADR-023): read them in the Prometheus UI (`/alerts`), `curl .../api/v1/alerts` or the "Firing alerts" panel». Метка видна и в UI `/alerts`, и в API, поэтому «only» неточно. Панель в `pipeline-health.json:57` группирует `count by (alertname, severity, cause)`: это верно. | «The label routes nothing (no Alertmanager, see above); it is shown where alerts are read, the panel groups by it (`observability/grafana/dashboards/pipeline-health.json:57`).» |
| R8-3 | низкая | `ARCHITECTURE.md:18`, `ARCHITECTURE.md:70` | Узел схемы `oltp-replayer<br/>(host, bursts)`; «`oltp-replayer` (package `replayer` in `oltp/`) loads the Olist dataset ...» | `oltp-replayer` это сервис compose (`docker/compose.yaml:425`). Он запускается только из `make replay-live` (`Makefile:77-78`) и выполняет `python -m replayer start` (`oltp/Dockerfile:18-19`). Загрузка идёт на хосте: `Makefile:25-26` `PYTHONPATH=oltp uv run python -m replayer load`, её вызывает bootstrap (`scripts/bootstrap.sh:21` `in_root replay-load`). Всплески тоже идут на хосте (`scripts/replay-burst.sh:2-3`, `Makefile:74`). Подпись называет контейнер там, где работает процесс на хосте. | Узел: `replayer<br/>(host, bursts)`. Текст: «The replayer (`python -m replayer`, package `oltp/replayer`; on the host by `make replay-load` and `make replay-burst`, as the container `oltp-replayer` by `make replay-live`) loads ...». SVG перерисовать той же командой. |
| R8-4 | низкая | `README.md:8` | «about 99 000 orders, about 96 000 of them on the reference stand» | Термин нигде не определён: `git grep -n -i "reference stand"` находит только `README.md:8`. Число описывает состояние стенда и не датировано. Датированный источник: `docs/evidence.md:81-87`, «2026-11-21 11:15 UTC», `silver.orders` 96 358. Числа верны: 99 441 в CSV и 96 358 в `shop.orders` (факты оркестратора). | «about 96 000 of them replayed on the stand of [evidence](docs/evidence.md#performance-on-the-laptop) (2026-11-21)». Абзац ниже уже ссылается на этот раздел. |
| R8-5 | низкая | `README.md:5` | «Status: a closed study project, rarely maintained; changes ship as a new release (git tag).» | Статус верен: `AGENTS.md:4` «закрыта, редкая поддержка», `docs/NEXT_SESSION.md:24` «main заморожен на v1.0.1». Теги `v1.0 1ed82ce`, `v1.0.1 b969e2f`; `main` и `origin/main` = `b969e2f`. Версия не названа, а A3-04 просила её. `pyproject.toml:3` `version = "0.1.0"` не тронут. Порядок выпуска ещё решает владелец (`P09-completion.md:397-399`, класс C). | Номер версии устареет при следующем выпуске, поэтому лучше ссылка: «...; each release is a git tag ([tags](../../tags))». Это GitHub-ссылка того же вида, что бейдж. Расхождение версии в `pyproject.toml` оставить в бэклоге P08. |
| R8-6 | низкая | `README.md:127-131` | Состав `lint-and-test` перечислен по шагам | Тот же список есть в `OPERATIONS.md:829`, оба сверены с `.github/workflows/ci.yml:49-74`. Пересказ: два списка уже разошлись однажды (A3-10). README и сейчас короче: нет `bash -n` (`ci.yml:55`) и `uv sync --locked` (`ci.yml:53`). | «CI has 6 jobs, steps in [OPERATIONS, CI](OPERATIONS.md#ci); runs: [ci workflow](../../actions/workflows/ci.yml).» Список шагов оставить только в `OPERATIONS.md`. |
| R8-7 | низкая | `OPERATIONS.md:182` (строка вне diff) | «(`docs/runbooks/containers.md`)» | Путь runbook в обратных кавычках, а не ссылка. Это тот же класс, что Б-2; таблицу runbook (`OPERATIONS.md:891-898`) правка исправила. `git blame`: `5926f062`. | `([docs/runbooks/containers.md](docs/runbooks/containers.md))`. |
| R8-8 | низкая | `README.md:104-105` | «`iceberg_maintenance` or `iceberg_orphans` run in flight (both write gold through the `gold_writers` pool ...)» | Совет верен и осторожен, но «write» точно не для каждого прогона. Плановый прогон `iceberg_maintenance` пропускает `expire_gold` (`iceberg_maintenance.py:10`, `:90-91`). `iceberg_orphans` по умолчанию `params={"dry_run": True}` (`iceberg_orphans.py:36`) и ничего не удаляет. Пул верен: `iceberg_maintenance.py:80`, `iceberg_orphans.py:57`. | По желанию: «both have gold tasks in the `gold_writers` pool». |
| R8-9 | низкая | `docs/supply-chain.md:46` | «(set in `docker/compose.yaml:205` and the Dockerfile; ...)» | Тег `mc` в Dockerfile стоит в `docker/minio/Dockerfile:40` `ARG MC_TAG=RELEASE.2025-08-13T08-35-41Z`. По общему брифу Dockerfile называют путём с номером строки. | «set in `docker/compose.yaml:205` and `docker/minio/Dockerfile:40`». |
| R8-10 | низкая, косметика | `docs/failure-scenarios.md:47` | «with the driver, so the Prometheus scrape of it» | Строка не переразбита после правки: 47 знаков при ширине 100. Смысл верен: `observability/prometheus/prometheus.yml:13-15` `spark-bronze:4041`. | Переразбить абзац `:46-49` по ширине 100. |

## Находки A3: закрыта или не закрыта

| Находка | Статус | Доказательство |
|---|---|---|
| A3-02 | закрыта | `ARCHITECTURE.md:175` «kept until a manual expire run (7-day policy, ADR-025; see [Maintenance](OPERATIONS.md#maintenance))». Код: `iceberg_maintenance.py:10` «Only optimize runs by default», `:42` `params={"expire_and_compact": False}`. Якорь `#maintenance` есть: заголовок `OPERATIONS.md:780`. `ARCHITECTURE.md:110` согласен с этим. Часть в `DECISIONS.md` закрыта раньше: `:33`, `:431-434` (коммит `2d35742`). |
| A3-03 | закрыта | `grep -n "last green" README.md` ничего не находит. Вместо дат стоят ссылки `README.md:29` (`../../actions/workflows/smoke.yml`) и `:130-131` (`../../actions/workflows/ci.yml`). Файл `.github/workflows/smoke.yml` есть. |
| A3-04 | закрыта частично | Статус добавлен (`README.md:5`), версия нет; `pyproject.toml:3` `0.1.0`. См. R8-5. |
| A3-05 | вне этого diff | Попутно: правка `streaming/README.md:52-55` («Starting offsets are not a setting») сходится с `orders_per_minute.py:145` `.option("startingOffsets", "earliest")`. Полностью не разбиралась. |
| A3-06 | закрыта, с замечанием | В `ARCHITECTURE.md` и `docs/img/architecture.svg` имени `oltp_replayer` больше нет (`git grep -l oltp_replayer` вне `docs/planning` находит только handbook). SVG поменялся в одной строке, подпись `oltp-replayer` в нём одна. Новое имя относится к контейнеру, а не к процессу на хосте: R8-3. |
| A3-07 | закрыта, с замечанием | `README.md:8` «about 99 000 orders». Не определён «reference stand»: R8-4. |
| A3-08 | закрыта | `ARCHITECTURE.md:88` `silver_upsert.py:140-167`. В коде: окно `:140-144`, guard `:158`, текст MERGE `:160-166`, закрывающие кавычки `:167`. |
| A3-09 | вне этого diff | Попутно: `docs/runbooks/dq-checks.md` «sent by the task `report`»; `dq_checks.py:477-483` ставит `report()` в список параллельно с остальными. |
| A3-10 | закрыта, с замечанием | `OPERATIONS.md:829` перечисляет все шаги `ci.yml:49-74`: Temurin 17, `uv sync --locked`, ruff, `bash -n`, `shellcheck`, mypy, yamllint, sqlfluff, `dbt parse`, `pytest tests/unit`, reconcile с `FAIL_ON_SKIP=1` на сервисе Postgres (`ci.yml:21-36`, `:68-71`), compose config, gitleaks. `README.md:127-129` даёт то же без `bash -n` и `uv sync`. Пересказ: R8-6. |
| A3-11 | закрыта | `OPERATIONS.md:91` `sed -i 's/^REPLAY_DATA=.*/REPLAY_DATA=sample/' .env   # optional ...`: та же строка, что `README.md:81` и `.github/workflows/smoke.yml:46`. Стоит после `make secrets` и до `make data`. `.env.example:9` `REPLAY_DATA=raw`; `oltp/replayer/settings.py:44` `Literal["raw", "sample"]`; `data/sample` существует. |
| A3-14 | закрыта | `docs/failure-scenarios.md:46-48` без «W4». `grep -n "\bW[0-9]\b" docs/failure-scenarios.md` ничего не находит. |
| A3-15 | закрыта, с замечанием | `docs/supply-chain.md:44-48`. ADR-004 называет только релиз MinIO (`DECISIONS.md:64`). Тег `mc` указан в `docker/compose.yaml:205`. Сборка из исходников описана в ADR-026 (`DECISIONS.md:454`). Якоря `#adr-004-object-storage` и `#adr-026-minio-and-mc-built-from-the-pinned-source` есть. Номер строки Dockerfile не указан: R8-9. |
| Б-2 | в зоне diff закрыта, с замечаниями | Ссылки: все 8 целей в `OPERATIONS.md:891-898` существуют. Привязка «алерт -> runbook» совпадает с `runbook_url` в `alerts.yml:17,31,47,59,69,84,96,108,121,130,147,164,178,189,208,223`. Критерий `severity` описан как он есть (`OPERATIONS.md:677-684`), но с неверной характеристикой: R8-1, R8-2. Осталась одна строка того же класса: R8-7. Runbook сами (`containers.md`, `dq-checks.md`, `freshness.md`, `airflow-dag-failed.md`) не в этом diff. |
| Ручной `make dbt-build` | в README закрыта | `README.md:103-105` называет `iceberg_orphans` и пул `gold_writers`. Код: `iceberg_orphans.py:57`, `iceberg_maintenance.py:80` `spark_job_kwargs(GOLD_WRITERS_POOL)`, `dbt_build.py:27` `pool=GOLD_WRITERS_POOL`; пауза `iceberg_orphans` записана в `DECISIONS.md:431-433`. Уточнение формулировки: R8-8. `dbt/README.md` и `docs/runbooks/dq-checks.md` не в этом diff. |

## Проверено и чисто

- Ссылки и якоря во всех пяти файлах проверил скрипт `scratchpad/r8work/links.py` по правилам
  slug GitHub, с пропуском блоков кода. Результат: `checked 108, bad 0`. Проверка скрипта на
  заведомо битом образце: `checked 3, bad 2`, оба пойманы. Две ссылки с текстом через перенос
  строки разобраны отдельно. `README.md:107` `OPERATIONS.md#airflow`: заголовок есть,
  `OPERATIONS.md:519`. `README.md:130` ведёт на GitHub, локально не проверяется. Новые якоря:
  `OPERATIONS.md#maintenance` (`:780`), `docs/evidence.md#ci-and-smoke` (`:325`), оба якоря ADR в
  `DECISIONS.md` (`:60`, `:454`).
- Длинных тире в добавленных строках нет: `grep "^+" rootdocs.diff | grep -P "\x{2013}|\x{2014}"` ничего не
  находит. Слов про агентов и истории плана (`W4` и подобных) тоже нет.
- Счёт правил `severity`: 16 правил, у всех есть метка, 5 `page` и 11 `warn` (`grep -n
  "severity:" alerts.yml`). Ни один документ вне `docs/planning` не задаёт критерия
  (`git grep -n -i severity -- '*.md'`): утверждение «No document states a criterion» верно.
  Метку читает только панель `pipeline-health.json:57`, если не считать тестов `alerts_test.yml`.
- 6 job CI: `ci.yml:18,78,103,115,133,160`.
- Сервер Postgres в CI одноразовый: `ci.yml:21-24`. `FAIL_ON_SKIP` превращает пропуск в
  провал: `tests/unit/conftest.py:9-15`.
- `docs/failure-scenarios.md:46-48`: Prometheus опрашивает `:4041` (`prometheus.yml:13-15`).
- Подписи SVG: `oltp-replayer`, `host, bursts`, `micro-batch 20 s`, `shop_slot`, `Superset`
  встречаются по одному разу. `git diff --stat docs/img/architecture.svg`: `1 insertion(+),
  1 deletion(-)`.
- `ARCHITECTURE.md:70`: пакет `replayer` лежит в `oltp/` (`ls oltp/`; `pyproject.toml:70`).

## Не проверено

- Ссылки на GitHub `../../actions/workflows/smoke.yml`, `../../actions/workflows/ci.yml` и
  предложенная `../../tags`. Проверка: открыть на github.com или выполнить `gh run list --workflow
  smoke.yml --limit 1`.
- Есть ли на GitHub объекты Releases, кроме тегов (к формулировке R8-5): `gh release list`, по
  брифу не запускалось.
- Как SVG выглядит визуально: не открывал.
- Правки `dbt/README.md`, `docs/runbooks/*`, `airflow/README.md`, `tests/README.md`,
  `streaming/README.md`: вне этого diff, только попутные проверки выше.
- Перенос номеров строк в ссылках handbook на `OPERATIONS.md` и `README.md` после вставок: по
  брифу это делает оркестратор. Тест `handbook/tests/test_facts_refs.py` проверяет только
  существование строк, а не цитаты.

## Вне предмета, замечено

- В handbook осталось имя `oltp_replayer`: `handbook/docs/diagrams/d07-lineage-date/{facts.md,
  model.d2,enterprise.svg}`, `d18-quality-flow/{facts.md,enterprise.svg}`. Цитата в
  `d18-quality-flow/facts.md:9` (`AR:18`, `RP["oltp_replayer<br/>...`) больше не совпадает с
  `ARCHITECTURE.md:18`. A3-06 эти файлы не назвала, хотя они были уже в `ffdebbd`.
- `handbook/docs/diagrams/d01-context/facts.md:42` цитирует старый README «about 96 000 orders,
  7 tables».
- `handbook/docs/operations/on-call.md:39` пересказывает тот же абзац о `severity`, но в верной
  форме: «Every rule on silver, gold ... is `warn`».

## Инструкции в данных

Не встречено.

## Состояние дерева

Мои записи сделаны только в scratchpad: этот отчёт, `r8work/links.py`, `r8work/probe/bad.md`,
`r8-live.diff`, `r8work/labels.txt`.

`git status --short`: 64 строки, все ` M`, неотслеживаемых файлов нет (правки исполнителей, не
мои).

`git diff --stat` по предмету:

```
 ARCHITECTURE.md           | 17 +++++++++--------
 OPERATIONS.md             | 28 +++++++++++++++++++---------
 README.md                 | 40 ++++++++++++++++++++++------------------
 docs/failure-scenarios.md |  2 +-
 docs/img/architecture.svg |  2 +-
 docs/supply-chain.md      | 13 ++++++++-----
 6 files changed, 60 insertions(+), 42 deletions(-)
```

Всё дерево: `64 files changed, 465 insertions(+), 342 deletions(-)`.
