# Оценка инструментов

Пакет 23, этап 1, 26.11.2026 (даты UTC). «Замер»: число получено командой на этой машине (WSL2,
`free -g` 26.11 при работающем стеке: total 11, available 6), `/usr/bin/time -f "%e s, %M KB"`, вывод команд в
`measurements.md`; пик памяти у Chromium учтён только по главному процессу. «Оценка»: число не
мерили. Версии и лицензии сверены с первоисточниками (раздел 5) независимой проверкой на Opus 26.11;
что не сверено, помечено.

## 1. Выбранный минимальный набор

| Задача | Инструмент | Версия | Лицензия | Как ставится | Замер: время, пик RAM | Диск | Сеть |
|---|---|---|---|---|---|---|---|
| Статический сайт | Zensical | 0.1.3 (2026-11-20) | MIT | `uvx zensical==0.1.3`, в `pyproject.toml` не попадает | тёплая сборка 0.34 s и 51 MB; холодная 21.4 s и 81 MB (пустой кэш uv, вместе с загрузкой) | кэш uv 112 MB; сайт 5.5 MB с картинками прототипов | после первой загрузки пакетов сборка без сети (`--offline`, закреплённая дата `--exclude-newer`, этап 2); Mermaid локальным файлом |
| Схемы C4, поток, ERD, sequence | D2 | v0.9.0 (2026-09-07) | MPL-2.0 | один бинарник из GitHub release, SHA256 сверен | SVG 0.06-0.08 s, 40-43 MB на схему; PNG до 2.97 s и 98 MB (архитектура, тёмный стиль) | 42 MB | нет |
| BPMN 2.0: правка | Camunda Modeler (desktop) или demo.bpmn.io | не проверено | не проверено | у владельца на Windows | не мерили | не мерили | demo.bpmn.io в браузере |
| BPMN 2.0: показ на сайте | bpmn-js viewer | 18.6.2 | лицензия bpmn.io: MIT и обязательный водяной знак | файл 183 KB кладётся в сайт | рендер в браузере читателя | 183 KB | нет после загрузки файла |
| BPMN 2.0: экспорт SVG и PNG | bpmn-js в headless Chromium через Playwright | Playwright 1.65.2, Chromium 159 | Apache-2.0 (не проверено) | `uv run --no-project --with playwright`, браузер в отдельный кэш | замер агента BPMN (`facts.md` прототипа): рендер 0.7-1.0 s и 136 MB; установка 71 s и 179 MB | около 700 MB (браузер и ffmpeg Playwright) | загрузка браузера один раз |
| Маленькие схемы в тексте | Mermaid | 12.3.0 | не проверено | скрипт в сайт | в браузере | около 3 MB (оценка) | локальный файл с SHA256 из `handbook/tools/versions.txt`, без CDN (этап 2) |
| Колоночный lineage | dbt-colibri | 0.3.7 | MIT | `uvx --from dbt-colibri colibri` | 0.27-0.93 s (с разрешением пакета uvx), 102-104 MB | около 68 MB | телеметрия PostHog встроена в HTML, `--disable-telemetry` ставит `colibriTelemetry = false`; что браузер не ходит в сеть, не проверено |
| Компиляция для lineage | `dbt compile` (уже в проекте) | dbt-core 1.10.23, dbt-trino 1.10.4 | Apache-2.0 | уже есть | 4.16 s вместе с запуском uv, 129 MB; 83 узла success | 0, вывод во временную папку | чтение метаданных Trino |
| Сайт dbt docs | `dbt docs generate --static --target-path <tmp>` | 1.10.23 | Apache-2.0 | уже есть | не запускали | не мерили | чтение каталога Trino |
| Битые ссылки | lychee | 0.24.2 | не проверено | бинарник, SHA256 сверен с GitHub API | 0.01 s, 16 MB | 19.8 MB | `--offline`: ноль запросов |
| Опечатки | typos | 1.52.2 | MIT или Apache-2.0 (файлы в архиве) | бинарник, SHA256 сверен с GitHub API | 0.03 s, 23 MB | 33.8 MB | нет |
| Гигиена Markdown | `tests/unit/test_docs_hygiene.py` (уже в проекте) | | | уже есть | | | нет |

Итог по памяти: самый тяжёлый шаг сборки без медиа это `dbt compile` (129 MB) и PNG большой схемы
(98 MB); экспорт BPMN в Chromium оценочно 300-500 MB вместе с дочерними процессами. Постоянно
работающих процессов нет. Полная сборка сайта со всеми схемами P1 и генерацией: оценка 10-20 s без
стенда при тёплом кэше.

## 2. Что показали пробы

- **Zensical.** Основной формат конфига `zensical.toml`; `language = "ru"`; сайт открывается с диска
  при `use_directory_urls = false`; `serve` отдаёт страницы (`measurements.md`, раздел «serve»). Многоязычного сайта
  нет (только один канонический язык), поэтому английские и русские страницы живут в одном дереве
  без переключателя. Версия ниже 1.0: закрепляем точную версию. Запасной путь Material for MkDocs
  9.8.2 (критические исправления до 2027-05-05) читает только `mkdocs.yml`: при переходе конфиг
  переводится в YAML с теми же ключами; Zensical читает и такой файл.
- **D2.** PNG без внешних зависимостей (с v0.9.0), TALA встроен и бесплатен. Импорт `...@model`
  держит содержание схемы в одном файле и меняет только стиль: проверено на трёх вариантах
  архитектуры. Для ERD связи crow's foot рисуются только с `<->`.
- **BPMN.** Настоящий BPMN 2.0 XML с координатами открывается в стандартных редакторах. Экспорт на
  Linux дорогой: в WSL нет `libnss3`, `libnspr4`, `libasound2`, пакеты распаковывались локально без
  установки в систему. Решение: на сайте `.bpmn` рисуется в браузере через bpmn-js, PNG для поста
  экспортируется из Camunda Modeler или скриптом по требованию.
- **dbt-colibri.** Без скомпилированного SQL даёт только связи моделей. После `dbt compile` (26.11,
  «ок» владельца, вывод в scratchpad, `dbt/target` не тронут): 257 рёбер, из них 221 с колонкой
  источника (184 «колонка в колонку» и 37 входов join и фильтров, по независимой проверке); путь GMV
  `silver.order_items.price` → `stg_order_items.price` → `fct_order_items.price` →
  `int_daily_sales.gmv` (плюс `order_status` и `is_deleted` как входы фильтра) →
  `mart_daily_sales.gmv` совпал с ручной схемой. Каталог взят старый (2026-10-18).
- **datacontract-cli 1.2.11.** Импорт JSON Schema теряет все поля `x-source-table`,
  `x-primary-key`, `x-silver-type`, меняет имена и типы времени. Не берём: страницы контрактов
  генерируем своим скриптом `handbook/tools/gen_reference.py` из `contracts/*.json`.
- **lychee.** 334 ссылки, настоящих битых ноль; 21 ложное срабатывание на `../../actions/...`
  (ссылки GitHub на прогоны CI) лечится исключением.
- **typos.** 10 находок, все ложные (`UPDAT` в обрезанном SQL, кусок хеша `8164afe`, `RTO`):
  нужен `_typos.toml` с исключениями.

## 3. Рассмотрено и не взято

| Инструмент | Почему нет |
|---|---|
| Material for MkDocs 9.8.2 | новых функций нет, исправления до 2027-05-05; остаётся запасным путём |
| Docusaurus 3.10.2, Astro Starlight | второй стек Node в Python-репо; их сила в i18n, а нам нужен один сайт (версия из разведки 26.11, независимо не перепроверена) |
| Backstage TechDocs | работает только внутри портала Backstage |
| Structurizr | старые продукты в архиве, всё слито в один сервер; нужна Java или Docker |
| LikeC4 1.61.1 | интерактивный C4-сайт на Node; экспорт SVG не подтверждён, PNG-картинка для поста хуже D2 (версия из разведки 26.11) |
| PlantUML, C4-PlantUML | нужна Java; D2 закрывает те же нотации |
| draw.io, Excalidraw | ручные редакторы без исходника как кода; опция владельца для картинок к постам |
| Miro | облако; ТЗ исключает |
| OpenMetadata | минимум 6 GiB и 4 vCPU по документации: не помещается рядом со стеком |
| DataHub | проверенная конфигурация 8 GB RAM и 2 GB swap |
| OpenLineage и Marquez | правка Spark и Airflow ради lineage: это код платформы, ТЗ запрещает |
| Elementary | создаёт свою схему и модели в Trino: запись в хранилище |
| dbt-osmosis | массово переписывает yml-описания dbt |
| MetricFlow | поддерживает Trino, но это отдельный движок семантического слоя: метрики уже определены текстом в `dbt/models/docs.md`, статическому сайту движок запросов не нужен |
| `persist_docs` | описания в комментарии таблиц gold пишутся через `dbt build`: запись, отдельное «ок» |
| Quarto, Jupyter | уроки это Markdown с командами только на чтение; ноутбук с ядром тяжелее и не нужен |
| Vale | нет подтверждённой русской модели, правила писать вручную |
| markdownlint-cli2 | единственный инструмент на Node; гигиену уже проверяет тест проекта |

## 4. Что требует стенда

| Шаг | Что нужно | Статус |
|---|---|---|
| Сайт, схемы D2, BPMN, генерация справочника, lychee, typos | ничего | работает без стенда |
| Коммит не-Markdown файлов `handbook/` | отметка `make verify-fast` текущего дерева, работающий core | гейт проекта |
| `dbt compile` для колоночного lineage | Trino, только чтение | сделано 26.11 по «ок» |
| `dbt docs generate --static` с актуальным каталогом | Trino, только чтение | нужно «ок» |
| Проверка команд уроков (`make verify-fast`, `select` в Trino, состояние Connect и DAG) | core и query, плюс `kafka-connect` и `airflow-scheduler` (сейчас стоят с кодом 127); сами проверки только читают, но подъём этих двух пишет в bronze, silver и gold (`implementation-plan.md`, «Шаги, которые меняют данные или состояние сервисов») | этап 4, «ок» на подъём с поимённым списком записей |
| Ролики Superset, Airflow, Grafana | профили bi, orchestrate, obs; сейчас 7 контейнеров стоят с кодом 127, из них `kafka-connect` в core | только по «ок» на подъём, этап медиа |
| Ролики терминала (VHS) | ttyd, ffmpeg, работающий стек для настоящего вывода | этап медиа |

Медиа, оценки (не мерили): VHS v0.12.1 и ttyd вместе с ffmpeg около 150-250 MB на диске, запись
ролика 30-60 s и до 300-400 MB RAM (VHS ведёт headless-браузер); Playwright для интерфейсов
переиспользует Chromium из строки BPMN.

## 5. Первоисточники ключевых фактов

Прочитаны 26.11.2026 разведкой и независимой проверкой:

- Zensical: github.com/zensical/zensical/releases, zensical.org/docs (diagrams, language, publish);
- Material for MkDocs, конец поддержки: squidfunk.github.io/mkdocs-material/blog/2025/11/05/zensical/
  и README репозитория (May 5, 2027);
- D2: github.com/terrastruct/d2/releases (v0.9.0, TALA встроен), d2lang.com/tour/exports;
- dbt-colibri: pypi.org/pypi/dbt-colibri/json; datacontract-cli: CHANGELOG репозитория
  datacontract/datacontract-cli;
- dbt docs `--static`: справка `dbt docs generate --help` в dbt-core 1.10.23;
- arc42 9.1: arc42.org/download; MADR 4.0.0: adr.github.io/madr;
- OpenMetadata: docs.open-metadata.org, minimum requirements; DataHub: docs.datahub.com/docs/quickstart;
- логотипы: apache.org/foundation/marks; Telegram: core.telegram.org/bots/api (подпись 1024,
  сообщение 4096, альбом 2-10);
- MetricFlow и Trino: docs.getdbt.com, about-metricflow.
- Отказы: Structurizr, архив старых репозиториев и единый продукт: github.com/structurizr,
  docs.structurizr.com; Backstage TechDocs работает внутри Backstage: backstage.io/docs/features/techdocs;
  Elementary создаёт свои модели в схеме `<schema>_elementary`: docs.elementary-data.com;
  dbt-osmosis управляет yml-файлами: pypi.org/project/dbt-osmosis; Vale, языки моделей в
  примечаниях к релизу 3.29.0: github.com/errata-ai/vale/releases; markdownlint-cli2 это пакет
  npm: npmjs.com/package/markdownlint-cli2.
