# План внедрения справочника

Пакет 23. Ветка `study/handbook`: коммиты можно, слияние в `main` и push нельзя (указание
владельца 26.11). Каждый этап начинается с «ок» владельца на этот этап; «ок» на один этап на
следующий не переносится. Часы агентов это оценка.

## Роли

Пишут агенты на Sonnet: `docs-writer` (страницы, схемы), `implementer` (скрипты сборки и генерации,
тест первым), `scout` (факты и пробы стенда только на чтение). Проверяют независимо на Opus:
`auditor` (факты страниц и схем по коду), `reviewer` (diff перед коммитом). Оркестратор
распределяет, сводит, коммитит. Параллельно пишут только в разные папки.

## Этап 1. Аудит, план, прототипы (закоммичен, `12c7745`)

Готово: семь документов и `measurements.md` в `docs/planning/23-handbook/`, прототипы шести схем
в пяти папках `handbook/docs/diagrams/prototypes/`, каркас сайта `handbook/` (`zensical.toml`, две
страницы, README с просмотром), пробы инструментов, `dbt compile` по «ок» владельца. Схемы и
документы прошли независимую проверку на Opus, один круг исправлений и ревью «принять с
замечаниями»; остаток ниже.

Остаётся от владельца: выбрать стиль схем (три варианта `arch-container`), ответить на вопросы
раздела «Решения владельца» ниже, дать «ок» на этап 2.

## Остаток ревью этапа 1

`reviewer` 26.11, «принять с замечаниями», высоких нет. Закрыто в коммите этапа 1: состояние стенда
(`kafka-connect` в core стоит), критерий 1.8, номера строк в `facts.md`, противоречия `facts.md`
архитектуры, утверждение о водяном знаке bpmn.io, журнал «ок» дословно. Закрыть первым шагом этапа 2
(правки исходников схем, поэтому вместе с выбранным стилем):

| # | Что | Где |
|---|---|---|
| О1 | Шлюз «Review recorded?» стоит до «Send satisfaction survey»: опрос шлётся каждому, порядок должен быть «опрос, затем ответил или нет» | `order-process-bpmn/build_bpmn.py` |
| О2 | В lineage потребитель только Superset; `marketplace_grafana` тоже зависит от `mart_daily_sales` | `data-flow-lineage/lineage.d2` |
| О3 | Не сказано: новый снимок bronze проверяет DAG через Trino, а Spark читает все снимки после checkpoint | `cdc-sequence.d2` или Gaps |
| О4 | Заказы, оставшиеся в created, approved, shipped, не показаны | BPMN, Gaps |
| О5 | Подпись ребра Airflow к Trino не называет проверку снимков bronze в `silver_upsert` | `arch-container/model.d2` |
| О6 | Янтарный цвет в легенде значит «поглощено», но две янтарные заметки ничего не поглощают | `cdc-sequence.d2` |
| О7 | Пунктир в легенде назван «Optional profile», хотя bi, obs, orchestrate нарисованы сплошной | `arch-container/model.d2` |
| О8 | Мелочи: «около 6 GB свободно» взято из ТЗ без замера; Mermaid 12.3.0 указан, а грузится `mermaid@12`; «serve отвечает 200» без вывода; отказы Structurizr, Backstage, Elementary, dbt-osmosis, Vale, markdownlint без источника; следы процесса в `facts.md` («named in the fact check», цитаты из AGENTS.md) | `tooling-evaluation.md`, `facts.md` |

## Этап 2. Фундамент сайта (закоммичен 27.11)

| Что | Файлы |
|---|---|
| Сборка одной командой: инструменты закреплённых версий в пользовательский кэш по SHA256, рендер схем, генерация, копия подключённых документов, `zensical build`, проверки | `handbook/build.sh`, `handbook/tools/fetch.sh`, `handbook/tools/versions.txt` |
| Подключение документов репо без копии в Git (раздел 3 `documentation-architecture.md`) | `handbook/tools/stage.py` |
| Генераторы справочника на Python (стандартная библиотека и PyYAML через `uv run --no-project --with`, без правки `pyproject.toml`): колонки из `contracts/*.json`, алерты из `alerts.yml`, команды из `Makefile`, порты и профили из `docker/compose.yaml`, DAG из `airflow/dags` | `handbook/tools/gen_*.py`, тесты `handbook/tests/` |
| Единый стиль D2 по выбору владельца, общая легенда | `handbook/docs/diagrams/_style/*.d2` |
| Mermaid и bpmn-js локальными файлами, без CDN | `handbook/docs/assets/js/` |
| Конфиги проверок | `handbook/_typos.toml`, `handbook/lychee.toml` |
| Навигация по `documentation-architecture.md`, пустые страницы-заглушки с целью раздела | `handbook/zensical.toml`, `handbook/docs/**` |

Изменить существующие файлы (только с «ок»): `.gitignore` (две строки: `handbook/site/`,
`handbook/.cache/`); `docs/planning/README.md` (строка пакета 23).

Проверки: тесты генераторов (`uv run --no-project --with pytest pytest handbook/tests`), полная
сборка без ошибок, lychee без сети, typos, `make check` (ruff и shellcheck тоже проверяют `.py` и
`.sh` из `handbook/`; тест гигиены покрывает отслеживаемый Markdown, риск R7), `reviewer` на diff.
Для работы стенд не нужен; для коммита гейт требует отметку `make verify-fast`, то есть работающий
core (только чтение). Оценка: 6-9 часов агентов.

## Остаток ревью этапа 2

Три ревью кода и проверка фактов, два круга исправлений; итог «принять с замечаниями», два низких:

| # | Что | Где |
|---|---|---|
| Р1 | `--handbook` с путём вне репо падает трейсбеком `ValueError` вместо понятной ошибки (отказ безопасный, выход 1, сборка по умолчанию не затронута): `parser.error` или убрать ключ | `handbook/tools/stage.py`, `main` |
| Р2 | `render_bpmn.py` пишет SVG без перевода строки в конце, pre-commit `end-of-file-fixer` дописывает его при коммите: писать `\n` в конце файла | `handbook/docs/diagrams/d12-order-process/render_bpmn.py` |

Оба закрыты на этапе 3: Р1 (`parser.error`, тест `test_handbook_outside_repo_is_a_clean_usage_error`),
Р2 (функция `write_svg`, тесты в `handbook/tests/test_render_bpmn.py`).

## Этап 3. Архитектура (arc42) и справочник данных (закоммичен 27.11)

Схемы P1 в выбранном стиле: D01 Context, D02 Container (из прототипа), D04 Deployment, D05 поток,
D06 lineage GMV, D08 ERD silver, D09 ERD gold, D10 CDC sequence, D12 BPMN (`diagram-plan.md`).
Страницы: Start Here, Glossary (EN+RU), arc42 главы 3-8, 10, 11, Data Reference (ERD, словарь
колонок, метрики, контракты, lineage), индекс схем.

Стенд: колоночный lineage colibri из `dbt compile` (только чтение; первый прогон сделан 26.11 по
«ок», повторные входят в «ок» на этап 3); сайт dbt docs с актуальным каталогом требует
`dbt docs generate` против Trino (только чтение, назвать в «ок» на этап 3), вывод во временную папку. Проверки: `auditor` сверяет каждую страницу и схему с кодом,
`reviewer` на diff. Оценка: 8-12 часов агентов.

Сделано 27.11 по «ок» владельца:

| Что | Файлы |
|---|---|
| Схемы D01 Context, D04 Deployment, D09 ERD gold (enterprise, dark для постов, `facts.md`); D06: потребители GMV по факту (Superset считает по `fct_orders.items_value`, Grafana читает `mart_daily_sales.gmv` и `fct_order_items`) | `handbook/docs/diagrams/d01-context/`, `d04-deployment/`, `d09-erd-gold/`, `d06-lineage-gmv/` |
| Start Here и Glossary (RU, термин EN) | `handbook/docs/start/` |
| arc42 главы 1-11 (EN): метки состояния со ссылкой на evidence или тест, без пересказа | `handbook/docs/architecture/` |
| Data Reference: ERD, метрики, lineage, путь от GMV до колонки источника | `handbook/docs/data/` |
| dbt docs и colibri: ручной `./build.sh dbt` против Trino, вывод в `handbook/.cache/dbt`, страница `reference/dbt-docs.md`, копии HTML без абсолютных путей | `handbook/tools/dbt_docs.py`, `gen_reference.py`, `stage.py`, `build.sh` |
| `{{ doc() }}` в словаре колонок; тест схемы D04 против `docker/compose.yaml` | `gen_reference.py`, `handbook/tests/test_diagram_d04.py` |

Проверки: три аудита `auditor` (схемы; arc42; Start Here и Data) и две перепроверки свежими
агентами, по два круга исправлений; `reviewer` «принять с замечаниями» (3 средних, 6 низких),
один круг исправлений, повторный проход того же ревьюера по изменённым строкам «принять с
замечаниями»: средние закрыты, 4 низких хвоста ниже; `./build.sh --check`, `make check`,
`make verify-fast`. Замер `./build.sh dbt`: `measurements.md`.

## Остаток ревью этапа 3

Закрыть первым шагом этапа 5 (`implementer`, тест первым):

| # | Что | Где |
|---|---|---|
| Р3-1 | Внутри группы `profile *` тест не видит узел без кавычек (`ghost: ghost-service {class: container}`), узел без подписи, голый ключ, многострочный блок без кавычек: считать ошибкой любую незнакомую строку в группе | `handbook/tests/test_diagram_d04.py`, `LEAF`, `OPENER` |
| Р3-2 | `is_symlink()` проверяет только файл: симлинк на папку `.cache/dbt/target` или `colibri` уводит чужой файл на сайт; сверять `realpath` и вложенность в `dbt_cache.resolve()` | `handbook/tools/gen_reference.py`, `gen_dbt_docs` |
| Р3-3 | Передача `--dbt-cache` проверена в `build_stage`, но не в `stage.main` | `handbook/tests/test_stage.py` |
| Р3-4 | README, п. 2: нечитаемый manifest даёт предупреждение и пометку, а не ошибку; назвать замену `<dbt-cache>` и условие `<home>` | `handbook/README.md` |

Все четыре закрыты первым шагом этапа 5, вместе с Р3-5: `./build.sh serve` слушал 127.0.0.1:8000,
порт `oltp-replayer`, и `make verify-fast` отказывался работать, пока сервер справочника открыт;
теперь 127.0.0.1:8008, тест `test_serve_port_is_not_a_published_compose_port`.

Остаток этапа 3, переносится:

| # | Что | Куда |
|---|---|---|
| С1 | PNG схем 4000-6600 px против «около 2000 px» (`diagram-plan.md`, раздел 3) | этап 6 |
| С2 | Сетевой журнал браузера для dbt docs и colibri (R5): по коду трекинг выключен, браузером не проверено | этап 6 (Playwright) |
| С3 | Страница `engineering/tests.md` («Tests and checks») пустая | закрыт на этапе 5 |
| С4 | `handbook/tests` не входят в `make check` и CI; гейт справочника `./build.sh --check` руками | решение владельца |

Найдено в `main` по ходу аудита; `main` заморожен, правка только новым пакетом по решению владельца:

| # | Что | Где |
|---|---|---|
| M1 | Exposure `marketplace_superset` объявляет `depends_on` на `mart_daily_sales`, но ни один график Superset на этом датасете не построен | `dbt/models/marts/_exposures.yml:34-38`, `docker/superset/dashboards/charts/` |
| M2 | Порт 4042 `spark-silver` объявлен и описан как доступный во время `make silver`, но `make silver` идёт через `compose run` без `--service-ports`, Airflow порт тоже не публикует (вопрос AC-RUN пакета 22) | `docker/compose.yaml:414`, `OPERATIONS.md:70`, `Makefile:113` |
| M3 | Таблица ADR-025 называет `expire_snapshots` ежедневным, DAG по умолчанию запускает только optimize (`expire_and_compact: False`) | `DECISIONS.md`, ADR-025; `airflow/dags/iceberg_maintenance.py:42`; `OPERATIONS.md:774-775` |
| M4 | После перезапуска хоста Docker Desktop не поднял 7 контейнеров с bind mount одиночного файла (`not a directory`, гонка с WSL); `unless-stopped` повторно не стартует | `docker/compose.yaml`; разбор в HANDOFF 27.11 |

## Этап 4. Учебный маршрут

Десять уроков по-русски (`documentation-architecture.md`, раздел 6) и страницы маршрутов по ролям.
Каждая команда урока прогоняется `scout` на стенде только на чтение, вывод сохраняется как пример
результата с датой. Упражнения с записью только описываются. Проверки: `auditor` на факты,
владелец читает один урок как образец до остальных девяти. Оценка: 6-8 часов агентов.

## Этап 5. Runtime, отказы, второй ряд схем (закоммичен 27.11)

D03 Component, D07 lineage даты, D11 прогон `silver_upsert` и `dbt_build`, D13 состояния заказа,
D14 отказы и восстановление по `docs/failure-scenarios.md` и runbook; по желанию владельца D15
наблюдаемость и D16 граница доступа. Стенд для работы не нужен, для коммита нужна отметка verify.
Оценка: 4-6 часов агентов.

Сделано 27.11 по «ок» владельца (D15 и D16 не делались, владелец их не заказывал):

| Что | Файлы |
|---|---|
| Остаток ревью этапа 3 Р3-1..Р3-4 и Р3-5 (порт сервера просмотра 8008) | `handbook/tests/`, `handbook/tools/gen_reference.py`, `handbook/build.sh`, `handbook/README.md` |
| D03 C4 Component (стриминг bronze и `silver_upsert`), D11 UML activity (`silver_upsert` и `dbt_build` через Asset), D14 отказы и восстановление (сценарии 1, 6, 7, 10b), D07 lineage даты покупки и on-time rate; у каждой `facts.md` | `handbook/docs/diagrams/d03-components/`, `d11-silver-dbt-run/`, `d14-failures/`, `d07-lineage-date/` |
| D13 состояния заказа (Mermaid в `architecture/context.md`): только наблюдаемые переходы проигранной части истории, замер 27.11 (`select` по `replay.schedule`, только чтение) в `facts.md` | `handbook/docs/diagrams/d13-order-states/facts.md` |
| Встраивание схем в главы и Data Reference, каталог схем; страница Tests and checks (остаток С3) | `handbook/docs/architecture/`, `data/`, `operations/index.md`, `diagrams/index.md`, `engineering/tests.md` |
| Тест ссылок `file:line` во всех `facts.md` (одна ошибка трижды: номера строк за концом файла) | `handbook/tests/test_facts_refs.py` |

Проверки: два аудита `auditor` (схемы; страницы), два круга исправлений, перепроверка свежим
агентом; `reviewer` «вернуть» (ложный зелёный теста ссылок по алиасу `FS` в D14), круг
исправлений, повторный проход «принять с замечаниями»; `./build.sh --check`, `make check`,
`make verify-fast`. Решение владельца по ходу: логотипы инструментов только на сайте,
кликабельный SVG, пилот D18 (раздел «Решения владельца», пункт 5).

## Остаток ревью этапа 5

| # | Что | Где |
|---|---|---|
| Р5-1 | Правило «4 цифры это порт» описано неточно: комментарий говорит про ячейку без пути, условие на деле «не сразу после другой ссылки»; в docstring правила нет | `handbook/tests/test_facts_refs.py` |
| Р5-2 | Проверка `published_file` для `catalog.json` не покрыта тестом | `handbook/tools/gen_reference.py`, `handbook/tests/test_dbt_docs.py` |

Оба закрыты вместе с пилотом D18 (docstring правила; тест `test_catalog_behind_a_symlinked_target_is_not_read`).

## Пилот D18: логотипы и кликабельный SVG (закоммичен 27.11)

По решению владельца (п. 5 «Решений владельца»): схема D18 «Data path with quality gates» в главе
Quality (`architecture/quality.md`), путь данных от `shop` до Superset и Grafana с 6 проверками,
6 красными ветками в алерты Prometheus и карантином; алерты никуда не доставляются, так и
подписано. 7 логотипов (официальные PNG Apache с apache.org/logos, официальные SVG Iceberg,
Lakekeeper, Prometheus; `_icons/LICENSES.md` с sha256), каждый ссылкой на сайт проекта; 13
ссылок на страницы и runbook, подсказки. Механика: оверлеи сайта `icons.d2` и `links.d2`,
`tools/svg_links.py` (`target="_top"`), `tools/png_source.py` (PNG без логотипов, ссылок и
текста про клики), `tools/check_svg_links.py` (ссылки внутри SVG в `./build.sh --check`),
встраивание тегом `object` в натуральном размере с прокруткой. Trino и MinIO только текстом
по их политикам марок. Проверки: аудит и перепроверка свежим агентом, по два круга исправлений;
`reviewer` дважды «вернуть» (ложные зелёные тестов логотипов и PNG), после второго круга
«принять с замечаниями»; `./build.sh --check`, `make check`, `make verify-fast`. Владелец
посмотрел пилот в браузере до финальной компоновки.

Остаток пилота:

| # | Что | Где |
|---|---|---|
| П18-1 | Импорт оверлея распознаётся в одном написании: `...@icons.d2` и map-импорт `x: @icons` проходят в PNG (на текущем дереве так не написано) | `handbook/tools/png_source.py`, тесты |
| П18-2 | «Click» ищется с учётом регистра | `handbook/tools/png_source.py` |
| П18-3 | Путь на D18 начинается с середины верхнего края, на странице смягчено окном с прокруткой и ссылкой на полный размер; перекройка раскладки или превью по ширине колонки по решению владельца | `d18-quality-flow/model.d2`, `architecture/quality.md` |
| П18-4 | Клик внутри `object` с `target="_top"` в браузере не проверен агентами (headless Chromium в кэше Playwright есть, нет сценария клика); проверка владельцем на `./build.sh serve` или сценарий Playwright на этапе 6 | |
| П18-6 | Исключение `_icons` из `trailing-whitespace` и `end-of-file-fixer` (`.pre-commit-config.yaml`) шире нужного: попадает и `_icons/LICENSES.md`; сузить до `\.(svg\|png)$`, тест | `.pre-commit-config.yaml`, `handbook/tests/test_icons.py` |
| П18-5 | Решение владельца: переделывать ли D01, D02, D05 так же | |

## Этап 6. Медиа для Telegram-канала

PNG 1280-2560 px из схем; анимированный путь события (D2 boards → GIF → MP4); ролики терминала
VHS (`make verify-fast`, `make reconcile`); ролики Superset, Grafana, Airflow через Playwright.
Нужно: ttyd, ffmpeg, VHS в пользовательский кэш; подъём остальных упавших контейнеров (bi, obs) только по «ок»; в
Airflow только просмотр, без trigger. Медиа не коммитятся. Оценка: 4-6 часов агентов.

## Этап 7. Приёмка

Свежий `auditor` проверяет `acceptance-criteria.md` по пунктам, владелец читает сайт. Оценка: 1-2
часа.

## Решения владельца

Ответы владельца 27.11 (в Claude Code, выбор из вариантов):

1. Стиль схем: enterprise для справочника, те же схемы в dark для постов; схемы
   последовательности в ручном стиле sketch.
2. Правка `.gitignore` (`handbook/site/`, `handbook/.cache/`) и строка пакета 23 в
   `docs/planning/README.md` на этапе 2: да, обе.
3. Этап 3: `dbt docs generate --static` против Trino (только чтение, вывод во временную папку) и
   lineage dbt-colibri: да, оба.
4. Порядок: второй ряд схем (этап 5) раньше уроков (этап 4). Номера этапов не меняются, меняется
   очерёдность: 2, 3, 5, 4, 6, 7.

Ответы владельца 27.11, позже (в Claude Code, выбор из вариантов):

5. Логотипы инструментов на схемах вместо правила «без логотипов» (`diagram-plan.md`, раздел 3):
   только на сайте, в официальном виде, каждый логотип кликабелен на сайт проекта, строка о
   товарных знаках; PNG для постов без логотипов. Где политика марки прямо мешает (PostgreSQL
   рядом с чужими марками, Grafana вне своих проектов; по аудиту D18 ещё Trino и MinIO) или
   лицензия файла не ясна (Debezium, dbt), название текстом. Интерактивность: кликабельный SVG (подсказка, ссылка), не draw.io.
   Объём: пилот D18 «поток с проверками» на настоящих именах проекта, потом решение по D01,
   D02, D05.

## Шаги, которые меняют данные или состояние сервисов

По умолчанию исключены все. Ни один этап пакета не пишет в Postgres, Kafka, bronze, silver, gold и
не меняет compose, `.env`, настройки ресурсов, код платформы, DAG, Spark, dbt-модели и тесты.

| Шаг | Что меняет | Когда возможен |
|---|---|---|
| Подъём `kafka-connect` (`docker start`) | состояние сервиса; Connect возобновит CDC со слота, вместе с работающим `spark-bronze` допишет накопленное в bronze | этап 4, только по «ок» на точную команду; это запись в bronze |
| Подъём `airflow-scheduler` (`docker start`) | сразу продолжатся DAG не на паузе: `silver_upsert` каждые 5 минут пишет в silver (`airflow/dags/silver_upsert.py:30`), `dbt_build` по Asset пишет в gold (`dbt_build.py:15`), `iceberg_maintenance` ночью делает optimize | этап 4, только по «ок» на точную команду, с поимённым списком записей; уроки смотрят результат только на чтение |
| Подъём остальных упавших: superset, superset-mcp, три экспортера | состояние сервисов | этап 6, только по «ок» на точную команду |
| Trigger, pause, unpause DAG в Airflow | состояние оркестрации, может запустить запись в silver и gold | не планируется; ролики Airflow только просмотр |
| `persist_docs`, dbt contracts, `dbt build` | пишет в `lake.gold` | не входит в пакет; отдельное решение владельца |
| chaos, replay, `make silver`, backfill | данные | не входит в пакет; в уроках только описание |
| `dbt compile`, `dbt docs generate`, `make verify-fast`, `select` | только чтение | по «ок» на этап, вывод вне `dbt/target` |
| Правка `.gitignore`, `docs/planning/README.md` | файлы репо вне `handbook/` | этап 2, по «ок» |

## Риски

| # | Риск | Что делаем |
|---|---|---|
| R1 | Подключение документов репо в сайт без копии: Zensical должен собирать из промежуточной папки, ссылки на код не должны ронять сборку | доказать первым шагом этапа 2 на двух документах |
| R2 | Zensical 0.1.x до версии 1.0 | закреплённая версия; запасной путь Material 9.8.2: конфиг переводится из `zensical.toml` в `mkdocs.yml` с теми же ключами |
| R3 | Mermaid и bpmn-js с CDN не работают офлайн | локальные файлы в `handbook/docs/assets/js/` |
| R4 | Экспорт BPMN требует Chromium (около 700 MB) и системных библиотек | на сайте рендер в браузере; PNG по требованию |
| R5 | Телеметрия dbt-colibri в HTML | только с `--disable-telemetry`; отчёт не публикуется; сетевые вызовы браузера проверить на этапе 3 |
| R6 | Справочник отстаёт от кода | справочные страницы из файлов репо генерируются при каждой сборке и не коммитятся; lineage colibri и dbt docs обновляются только прогоном против Trino, на странице стоит дата прогона |
| R7 | Тест гигиены проверяет ссылки и якоря всего отслеживаемого Markdown, включая `handbook/` | ссылки своих страниц ведут на реальные пути репо; промежуточная папка повторяет те же пути; якоря на русские заголовки проверить на этапе 2 |
| R8 | Ошибка факта на схеме | `facts.md` у каждой схемы и независимая проверка `auditor` до коммита |
| R9 | Хук остановки просит `make verify-fast` после каждой волны правок в `handbook/` (он считает `.d2`, `.svg`, `.png` кодом) | прогон только на чтение, по оценке 1-2 минуты; на этапе 1 прогонялся 6 раз, все `verify ok` |
| R10 | Ветка уходит далеко от `main` | `main` заморожен; если в `main` появится новая работа, обновление ветки только по «ок» владельца |
