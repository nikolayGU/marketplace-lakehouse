# Почему docs-as-code { #why-docs-as-code }

Почему справочник это статический сайт, собранный из репозитория, а не каталог данных вроде OpenMetadata или DataHub. Аудитория: инженеры и интервьюеры, которые спрашивают «почему не каталог?». Решение: [ADR-031](../../../DECISIONS.md#adr-031-handbook-docs-as-code-not-a-data-catalog-service).

## Решение { #the-decision }

Справочник собирает из репозитория `handbook/build.sh`: страницы в Markdown, справочные страницы генерируются из dbt yml, контрактов, правил алертов и DAG, схемы из исходников D2 и BPMN, lineage колонок из dbt-colibri. Долгоживущего сервиса и хранилища метаданных нет. Для одной команды и одного репозитория это закрывает те функции каталога, которыми пользуются читатели, и не занимает память в покое; чего при этом нет, перечислено ниже. Платформе с несколькими командами и источниками каталог нужен, см. [Когда пересмотреть](docs-as-code.md#when-to-revisit).

## Сколько стоил бы каталог здесь { #what-a-catalog-would-cost-here }

| | Этот справочник | OpenMetadata | DataHub |
|---|---|---|---|
| Что нужно запустить | ничего в покое; сборка около 20 с на тёплом кэше | MySQL или PostgreSQL, OpenMetadata-Server, OpenMetadata-Ingestion, Elasticsearch | MySQL, OpenSearch, Kafka, GMS, frontend, actions (контейнеры примера из quickstart) |
| Память по документации | нет в покое | не меньше 6 GiB памяти и 4 vCPU для Docker | проверенная конфигурация: 2 CPU, 8 GB RAM, 2 GB swap, 13 GB диска |
| Где живут метаданные | в git, рядом с кодом | в сервисах из строки выше | в сервисах из строки выше |
| Как держится согласие с кодом | страница меняется в том же коммите, сборка её проверяет | метаданные собираются из источников | метаданные собираются из источников |

Сам стенд достигал пика 8.33 GiB из 11.7 GiB, которые видит WSL ([OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)); остаётся около 3.4 GiB. Ни один каталог рядом с ним не помещается. Числа обоих каталогов взяты из quickstart, не из продовых требований.

## Что вместо каталога даёт справочник { #what-the-handbook-covers-instead }

| Функция каталога | Где это в справочнике |
|---|---|
| Каталог таблиц | [Gold catalog](../reference/gold-catalog.md): раздел на каждую витрину, генерируется при сборке из файлов dbt и exposures |
| Колонки и контракты | [Словарь колонок](../reference/columns.md) и [Контракты данных](../reference/contracts.md), генерируются из контрактов и dbt yml |
| Модель сущностей | [ERD](../data/erd.md) |
| Определения метрик | [Бизнес-метрики](../data/metrics.md), один файл-источник: `dbt/models/docs.md` |
| Lineage | [Lineage](../data/lineage.md) по слоям и для GMV; [dbt docs и lineage колонок](../reference/dbt-docs.md) для полного графа |
| Оговорки данных | [Оговорки данных](../data/caveats.md) |
| Поиск | текстовый поиск сайта (Zensical), не поиск по метаданным |

## Что не покрыто { #what-is-not-covered }

- Поиск по метаданным всех активов, с фасетами.
- Автоматический сбор метаданных из работающих систем по расписанию.
- Lineage из запусков; lineage колонок строится по SQL (dbt-colibri), не по выполнению.
- Профилирование и история тестов качества.
- Владельцы, домены и глоссарий с правкой в UI; владельцы объявлены только у потребителей в dbt exposures ([`_exposures.yml`](../../../dbt/models/marts/_exposures.yml)), а [глоссарий](../start/glossary.md) это статичная страница.
- Обсуждения и задачи по активам.
- API над метаданными.

## Как страницы остаются верными { #how-the-pages-stay-true }

`./build.sh --check` падает на:

- битой ссылке, офлайн, в том числе внутри SVG-схем;
- опечатке;
- схеме, у которой собранный SVG разошёлся с исходником;
- колонке gold, не объявленной в dbt yml с описанием;
- переводе, у которого заголовки, блоки кода, цели ссылок или строки таблиц отличаются от переводимой страницы;
- двух конфигурациях сайта с разными меню.

Ссылки на строки файлов (`file:N`) проверяются частично: на страницах руководств, уроков и данных должно совпасть слово из указанной строки, на страницах схем строка должна лишь существовать, на остальных страницах они не проверяются. Workflow `handbook` ([`handbook.yml`](../../../.github/workflows/handbook.yml)) запускает ту же команду на каждый pull request и каждый push в `main`; после push в `main` его job `deploy` публикует сайт на GitHub Pages: <https://nikolaygu.github.io/marketplace-lakehouse/>. Как менять страницу: [Изменить справочник](../guides/change-handbook.md).

## Когда пересмотреть { #when-to-revisit }

- Нескольким командам или источникам вне этого репозитория нужно одно место, где искать данные.
- Нужен lineage из запусков, а не только по SQL.
- Владельцы данных не разработчики и правят описания без коммита.

Продовая таблица каталог уже называет: [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap), строка Data governance (OpenLineage into DataHub or OpenMetadata). Эта страница ей не противоречит: стенд каталог не берёт, продовая платформа берёт.

## Источники { #sources }

Документация, прочитана 2026-12-11:

- [OpenMetadata, local Docker deployment](https://docs.open-metadata.org/latest/quick-start/local-docker-deployment)
- [DataHub, quickstart](https://docs.datahub.com/docs/quickstart)

Репозиторий:

- [DECISIONS, ADR-031](../../../DECISIONS.md#adr-031-handbook-docs-as-code-not-a-data-catalog-service)
- [OPERATIONS, Profiles and what runs together](../../../OPERATIONS.md#profiles-and-what-runs-together)
- [ARCHITECTURE, Production gap](../../../ARCHITECTURE.md#production-gap)
- [`handbook/build.sh`](../../../handbook/build.sh)
