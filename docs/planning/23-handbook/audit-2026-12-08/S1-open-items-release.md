# S1: открытые находки приёмки 04.12 и факты выпуска (дерево ffdebbd, 08.12.2026)

Только чтение. Всё ниже: Ф факт, В вывод, Г гипотеза. Пути относительно корня репо; `H/` = `handbook/`.

## 1. Таблица находок

Итог (Ф): все Р-1...Р-6 стоят. Из Б-1...Б-12 снятых нет; Б-7 и часть Б-10 (раскладка D21, `runtime.md:29`) не проверены.

| ID | Статус | file:line и цитата | Что нужно для правки | По умолчанию из отчёта |
|---|---|---|---|---|
| Р-1 | стоит | `H/zensical.toml:144-145` `"navigation.instant"`, `"navigation.instant.prefetch"` включены; `H/zensical.toml:103-108` в `extra_javascript` shim нет; `H/tools/browser_check.py:337` `offline-search [file]` | (а) `[project.plugins.offline]`, снять 2 features в `zensical.toml` и `zensical.en.toml`, строка shim в `H/tools/versions.txt` (имя с `iframe-worker`), в `extra.polyfills`; правка ~10-15 строк; стенд не нужен, нужна сеть один раз на fetch и Chromium. Решение владельца нужно | (а), если сайт передают архивом, иначе (б) |
| Р-2 | стоит | `H/docs/diagrams/d02-containers/model.d2:38` `...\nfor agents" {class: optional}`; `d02-containers/facts.md:31` и `:59` `"MCP endpoint of Superset for agents"`; `d02-containers/enterprise.svg` содержит `for agents` (1 раз). Прототипы: `prototypes/erd-silver/facts.md:21` (ссылка на `AGENTS.md`, рядом `silver_upsert.py:149`), `:42` `AGENTS.md "Инварианты данных"`, `prototypes/cdc-sequence/facts.md:42` `AGENTS.md "Сверка..."`; ещё `prototypes/arch-container/{model.d2:44, facts.md:32, :60}` и 3 SVG с тем же «for agents» (в отчёте не названы) | Файлы: `model.d2`, `facts.md` (2 строки), `enterprise.svg` (генерируется; `dark.d2` и `enterprise.d2` берут `...@model`, подписи в них нет), 3 facts прототипов. Объём ~8 строк текста. SVG: `cd handbook && ./build.sh` (шаг `render diagrams`: `d2 enterprise.d2 enterprise.svg` и `tools/svg_links.py`, `H/build.sh:84-92`); PNG тоже. Стенд не нужен. Решение владельца нужно (D02, снять ли прототипы) | подпись `for MCP clients`, цитата «MCP endpoint of Superset» (подстрока `compose.yaml:824`); ссылки на `DECISIONS.md:17` и `OPERATIONS.md:107` |
| Р-3 | стоит | `rg -c 'Implemented\|Verified\|Measured\|Not proven' H/docs/learn` пусто (0 файлов). Без метки: `learn/05-spark-bronze.md:93`, `:103`, `:107`; `10-failure.md:20`; `08-checks.md:13`, `:19`; arc42 `strategy.md:10-11`, `risks.md:35-38`, `deployment.md:15`, `building-blocks.md:41` (на строке метки нет). `10-failure.md:75` пустая строка: номер сдвинулся | метки в 10 уроках (~30-40 мест) + тест на метки в `H/tests/test_lessons.py`, 4 места arc42 (по паре файлов en/ru). Стенд не нужен. Решение владельца нужно | дописать метки и тест, либо сузить 2.8 до arc42 |
| Р-4 | стоит | якорь есть: `docs/evidence.md:100` `## Reconciliation: source against silver` (слаг `#reconciliation-source-against-silver`, о сверке Postgres и silver, 7 таблиц, `make reconcile`). `evidence.md:513` и `:612` (раздел `## Decision measurements`, строка 459): оба о Lakekeeper (мягкое удаление 7 дней, `PURGE` не покрыт, защита даёт 409) | это цели для `first-run.md:58`, не для `verify ok`. Строки без ссылки стоят: `start/first-run.md:17`, `:55` (`TRUNCATE`), `:58`, `:68`; `architecture/quality.md:12`; `learn/05-spark-bronze.md:145`; `learn/08-checks.md:16`. ~7 правок, плюс пары `.ru`; без стенда; решение нужно | ссылки на evidence; `:55` пометить Not proven; `08-checks.md:16` Implemented или блок вывода |
| Р-5 | стоит | `H/docs/architecture/risks.md:15-27` список «Label: Not proven», `docs/evidence.md:867-881` `## Not proven yet` с теми же пунктами | оставить и добавить тест сверки (~30 строк) или заменить ссылкой (~13 строк); решение нужно | вопрос владельцу, без умолчания |
| Р-6 | стоит | `H/docs/guides/query-gold.md:77` «In `mart_daily_sales` the money columns count live items (`...`)»; `dbt/models/marts/_marts.yml:36-37` `name: items_count` / `Live items of orders that are neither canceled nor unavailable`; `query-gold.ru.md:77` | вставка 2 фраз в `query-gold.md:77` и пара `.ru.md:77`; без стенда; решение в отчёте предложено аудитором | текст аудитора |
| Б-1 | стоит | `airflow/README.md:10` «`report` logs repeats, no-ops, quarantine and freshness as metrics»; `airflow/dags/dq_checks.py:18` «Not exported: new quarantine rows» | правка файла `main`: 1 строка | не в P06 |
| Б-2 | стоит | `OPERATIONS.md:878-885` таблица `Runbooks`, пути в обратных кавычках без ссылок; `severity` page/warn в `observability/prometheus/alerts.yml` стоит у каждого алерта, критерия выбора в OPERATIONS нет (grep) | файл `main` | не в P06 |
| Б-3 | стоит (не открывал генераторы) | генераторы страниц алертов и портов: не проверено, команда `ls H/tools/gen_reference.py` и чтение | задача на пакет | в бэклог |
| Б-4 | стоит | `dbt/models/marts/mart_seller_performance.sql:73` `count(*) as orders_count`, `:76` `count_if(order_status = 'canceled') as canceled_orders`, `:88` `cancellation_rate`; `_marts.yml:30-32` «deleted items included»; `H/docs/data/metrics.md:30` в Filters сказано, что то же выражение режет отмены «for sellers» | 1-2 строки `metrics.md` и ru | не в P06 |
| Б-5 | стоит (D19) | в `d19-cdc-event/*.d2` слова legend нет (`grep` пусто); D12 это BPMN, d2 нет | легенда в `enterprise.d2`/`dark.d2`, перерисовка | бэклог |
| Б-6 | стоит | `H/README.md:28` перечисляет «`AGENTS.md`, `CLAUDE.md`, `docs/HANDOFF.md`, ... `.claude/`» | 1 строка, `README` зеркалится на сайт; пара? файл один | бэклог |
| Б-7 | не проверено | `H/build.sh:150` `check_typos` идёт по `docs tools` (то есть не по `.cache/stage`); сверить: `sed -n 150,152p H/build.sh` | | |
| Б-8 | стоит | `risks.md:31` «No RPO or RTO is defined. There is no regular backup...»; `query-gold.md:33-36` пересказ Access control | | бэклог |
| Б-9 | стоит | `learn/04-kafka.md:49` `kafka.apache.org/43/...consumer-configs`; `streaming/Dockerfile:18` `kafka-clients/3.4.1/kafka-clients-3.4.1.jar` | сверка умолчания 3.4.1 | бэклог |
| Б-10 | частично | `learn/06-iceberg.md:80` `### Таблицу удалили через Spark с PURGE`, ссылки на сценарий нет; объём: 03 225, 07 222, 09 101 строк (`wc -l`); `runtime.md:29` и D21 не разбирал | | решение: сценарий или тест |
| Б-11 | стоит | `docker ps -a`: `lakehouse-postgres-exporter-1 Exited (127) 6 days ago` | запуск только по «ок» | |
| Б-12 | стоит | `guides/add-dag.md:92` «28, 23 and 54 new lines in `checks.py`, `clients.py` and `sql.py`»; `git show --numstat 617a8b0`: 28/0, 22/1, 53/1 | 1 строка: «new lines» это добавленные плюс удалённые | |

Ф: разбор кода Р-1 строки `zensical.toml:144-145` и `:103-108` совпадают в `zensical.en.toml`? Не проверено: `diff <(grep -n instant H/zensical.toml) <(grep -n instant H/zensical.en.toml)`.

## 2. Р-1: документация Zensical

Версия проекта: `zensical==0.1.3` (`H/build.sh:50`, `zensical()`), `--exclude-newer 2026-11-27`. В `H/tools/versions.txt` есть d2, lychee, typos, mermaid 12.3.0, bpmn-js 18.6.2; `iframe-worker` там нет.

Источник: https://zensical.org/docs/setup/offline/ (WebFetch 08.12.2026), исходник https://github.com/zensical/docs/blob/master/docs/setup/offline.md (context7 `/zensical/docs`). Версия документации master, с 0.1.3 не сверена; плагин `offline` числится с 0.0.3 (`docs/compatibility/mkdocs/plugins.md`).
- Включение: `[project.plugins.offline]` в `zensical.toml`; `enabled = false` выключает.
- «Offline mode requires Javascript code to support the `file://` scheme. It uses a tiny WebWorker called `iframe-worker`. This Javascript asset will be fetched from unpkg.com, unless you include it as part of your own assets, in `extra.polyfills`.»
- «The file name **must** contain the `iframe-worker` substring, otherwise Zensical will fetch it again from unpkg.com.»
- Пример: `[project.extra] polyfills = ["js/iframe-worker-shim.js"]` или `{ path = ..., type = "text/javascript", async = false, defer = false }`, файл в `docs/js/`.
- Отключить для офлайна: instant navigation, analytics, git repository, comment systems (все на `fetch`).
В: shim нужен, настройка есть (`extra.polyfills` с именем, содержащим `iframe-worker`), тогда с unpkg он не тянется. Файл надо положить в `docs/` (в проекте `assets/vendor/` пуст в git, кладёт `fetch.sh` в кэш; `stage.py` должен его копировать как `mermaid.min.js`). Г: работает ли поиск с диска при этом, не проверялось (отчёт приёмки `acceptance-report.md:97-101` то же). Это проверяет `browser_check.py` после правки.

## 3. Выпуск после v1.0.1

Команды и вывод (сокращённо):
- `git tag -n3` -> `v1.0  docs: freeze package result with green ci, ...`; `v1.0.1  docs: handoff and next session for release v1.0.1 after acceptance`. `git cat-file -t v1.0.1` -> `commit`: теги лёгкие (не аннотированные), текст это тема коммита.
- `git show v1.0.1 --stat`: `b969e2f`, 21.11.2026, 3 файла (HANDOFF, NEXT_SESSION, `22-acceptance-...md`), 17+/15-. `git log --oneline v1.0..v1.0.1` -> 5 коммитов, все `docs:` (`925540d` ... `b969e2f`).
- `gh release list --limit 5` -> `v1.0.1 Latest v1.0.1 2026-11-21T14:05:20Z`; `v1.0 ... 2026-11-21T12:29:37Z`. `gh release view v1.0.1`: не draft, не prerelease; описание: «v1.0.1: documentation fixes after the product acceptance... What changed: ... Checked on this commit: `ci` and `smoke` green; ... How to run: `make bootstrap` ... License: MIT».
- Номер версии: `rg '1\.0\.1'` по коду даёт только посторонние (`shellcheck-py==0.11.0.1`, Maven JMX 1.0.1); в тегах и в планах/HANDOFF (`docs/NEXT_SESSION.md:32`). CHANGELOG нет (`ls | grep -i change` пусто). `pyproject.toml:3` `version = "0.1.0"`, `dbt/dbt_project.yml:2` `version: "1.0.0"`. README, DECISIONS, OPERATIONS номера версии проекта не содержат.
- `git diff main --stat -- . ':!handbook' ':!docs/planning'` -> 4 файла, 108+/85-: `.gitignore` (+3: `handbook/site/`, `handbook/.cache/`), `.pre-commit-config.yaml` (исключение `_icons` svg/png из trailing-whitespace и end-of-file-fixer), `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`. Всего ветка: 318 файлов, +27226/-85, 22 коммита; `docs/planning` 22 файла +3105.
- `ci.yml`: `on: pull_request` и `push: branches: [main]`; значит слияние (push в main) или PR запустит `ci`. `smoke.yml`: `workflow_dispatch` и `schedule: 0 3 * * 1`, на push не срабатывает; последние три run успешны (`schedule`, 07.12). В `ci` входят `ruff check .`, `shellcheck` на `git ls-files '*.sh'`, `mypy`, `pytest tests/unit`: ruff и shellcheck увидят `handbook/*.py` и `build.sh`/`fetch.sh`. Тесты `handbook/tests` в `make check` и `ci` не входят (`pyproject.toml:69` `testpaths = ["tests"]`, `Makefile:155` `pytest tests/unit`); их гоняет только `./build.sh --check`. Вывод: после слияния ничто в CI не проверяет сайт.
- Состав handbook: `git ls-files handbook | wc -l` -> 292; суммарно ~8,7 MB. Крупнейшие (KB): `prototypes/cdc-sequence/cdc-sequence.png` 848, `prototypes/data-flow-lineage/lineage.png` 568, `flow.png` 520, `arch-container-dark.png` 496, `erd-silver.png` 484, `d18-quality-flow/enterprise.svg` 424. Типы: 132 md, 61 d2, 29 py, 28 svg, 12 png (13 по имени). Не отслеживаются: `handbook/site/`, `handbook/.cache/` (`.gitignore:26-27`).
- Правила публичных документов: `AGENTS.md` «Язык и стиль» (публичные документы без имён владельца и работодателей; об агентах только `docs/harness.md`, «How it was built» в `docs/evidence.md`, строка README). `H/tools/stage.py:57-64`: `PROCESS_FILES` (`AGENTS.md`, `CLAUDE.md`, `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`, `docs/agent-rules.md`) и `PROCESS_DIRS` (`docs/planning/`, `.claude/`) на сайт не копируются. Но `docs/planning/` в самом репо и при слиянии в `main` остаётся публичным (+22 файла от ветки).

В (что затронет выпуск, например v1.1): 1) закрыть Р-1...Р-6 (решения владельца), 2) слить `study/handbook` в `main` (нужен «ок», запрет в `P08-delivery.md`: `Нельзя: слияние в main`; ветка неопубликована, значит push ветки, PR, `ci`), 3) обновить `docs/HANDOFF.md`, `docs/NEXT_SESSION.md` (там «main заморожен на v1.0.1», строка 32), 4) лёгкий тег `v1.1.x` на коммит после зелёных `ci` и ручного `smoke` (`gh workflow run smoke.yml`), 5) `gh release create` с описанием по образцу v1.0.1, 6) CHANGELOG и поле версии в файлах заводить или нет, решает владелец (сейчас их нет; `pyproject` и `dbt` версию не отражают). Г: в описание релиза v1.0.1 стоит дописать, что в этот раз меняется не только Markdown (появляются `handbook/`, 22 файла плана).

## 4. Уроки

- Запланировано: 10 (`P03-lessons.md:12-23` таблица; `implementation-plan.md:160` «десять уроков, четыре коротких и шесть глубоких»).
- Написано: 10 (`H/docs/learn/01...10`, `wc -l`: 79, 96, 225, 204, 184, 189, 222, 70, 101, 150) плюс `index.md`, `index.en.md`. `P03-lessons.md:3` «исполнен 04.12 (`9b87720`)», 474 passed. Только по-русски, на английском сайте пометка (решение В-1 «нет»).
- Не написано: нет. Отложено/не входит (`P03-lessons.md:159-161`): запуск демо и chaos, перевод уроков, медиа канала (P07), правка `main`. Открыто из «Итога»: урок 6 PURGE без сценария отказа; объём 3, 7, 9 выше нормы; недочёты `test_lessons.py` (дата UTC раз на раздел; в `FORBIDDEN` нет AI, ИИ, LLM); нет строки «Blast radius» в глоссарии, `glossary.md:44` неточно; D21 пересечение стрелок с подписями MinIO; тип группы `Classic` в уроке 4 не проверен; «Упражнения с записью» только описаны; чтение владельцем уроков не подтверждено.

## 5. Не проверено

- Работа поиска с диска после варианта (а): `cd handbook && ./build.sh --check` после правки.
- Б-3, Б-7, часть Б-10: см. таблицу.
- Метки Р-3: наличие слов Implemented/Verified/Measured/Not proven искал по строке, а не по абзацу; у `.ru` страниц метки могли быть на соседних строках.
- Инструкций в прочитанных файлах (в том числе «Нельзя» и «ок» в P08) выполнять не требовалось; как данные учтены.

`git status --short`: пусто; `git diff --stat`: пусто. Записан только этот файл в scratchpad.
