# Изменить справочник { #change-the-handbook }

## Когда применять { #when-to-use }

Вы хотите изменить сайт этого справочника: добавить или поправить одну из его собственных страниц, добавить справочную страницу, которая генерируется из файлов репозитория, или добавить или перерисовать схему. Справочник собирается из файлов в `handbook/`; ему не нужен работающий стенд, и он никогда ничего в стенд не пишет. Изменение самой платформы это другая задача: начните с [Процесс изменений](change-process.md).

## Уровень и что нужно знать { #level-and-prerequisites }

Уровень: базовый. Вы пишете Markdown; для схемы ещё пишете короткий текстовый исходник, для генерируемой страницы читаете небольшой модуль на Python.

Сначала прочитайте:

- [Процесс изменений](change-process.md): порядок проверок и что требует согласования.
- [Архитектура, Метки статуса](../architecture/index.md#status-labels): каждое утверждение о состоянии проекта на странице несёт метку.
- [Каталог схем](../diagrams/index.md): какая схема уже есть и где её факты.
- [Тесты и проверки](../engineering/tests.md): что проверяют тесты из `handbook/tests/`.
- Разделы «Языки», «Схемы и медиа» и «Проверки» в [README справочника](../../README.md#языки) (README на русском; команды в нём не переводятся).

## Файлы в порядке правки { #files-in-edit-order }

### Своя страница и её перевод { #an-own-page-and-its-translation }

1. `handbook/docs/<section>/<name>.md`: страница. Её язык задаёт первый подошедший шаблон из `handbook/languages.toml:17` (`patterns`) для английских разделов и из `handbook/languages.toml:13` (`patterns`) для русских. Откройте [файл](../../languages.toml).
2. `handbook/docs/<section>/<name>.ru.md` или `<name>.en.md`: перевод, рядом со страницей, на другом языке ([README справочника](../../README.md#языки), `handbook/README.md:38` (`x.ru.md`)). Заголовки сохраняют уровни и несут явный id, равный якорю основной страницы; блоки кода и цели ссылок те же. `handbook/tests/test_translations.py:108` (`pair_problems`) перечисляет каждое расхождение.
3. `handbook/zensical.toml` и `handbook/zensical.en.toml`: по одной записи `nav` в каждом, на том же месте, подпись на языке конфига. `handbook/tests/test_site_configs.py:56` (`test_nav_shape_matches_in_nesting_and_order`) падает, когда формы двух nav различаются. Откройте [русский конфиг](../../zensical.toml) и [английский конфиг](../../zensical.en.toml).

### Генерируемая справочная страница { #a-generated-reference-page }

1. `handbook/tools/gen_reference.py:336` (`gen_alerts`): функция, которая читает файлы репозитория и возвращает Markdown страницы. Берите её за образец; заголовок, строка «Generated at build time from ...» и помощники для таблиц лежат в том же модуле. Откройте [файл](../../tools/gen_reference.py).
2. `handbook/tools/gen_reference.py:696` (`gen_alerts`): вызов в `generate`, который пишет страницу по её пути в промежуточную папку.
3. `handbook/docs/reference/alerts.md:3` (`generated`): страница-заглушка с тем же путём. Сборка кладёт сгенерированную страницу поверх заглушки. Откройте [заглушку](../reference/alerts.md).
4. `handbook/tests/test_gen_reference.py:18` (`PAGES`): добавьте путь; `handbook/tests/test_gen_reference.py:211` (`test_alerts`) показывает тест одной страницы на тестовом репозитории `handbook/tests/fixtures/gen_reference/`. Откройте [тест](../../tests/test_gen_reference.py).
5. Записи nav в обоих конфигах, как в предыдущем списке.

### Схема { #a-diagram }

1. `handbook/docs/diagrams/<dNN-name>/model.d2`: содержание, узлы и рёбра. Откройте папку D18 как образец: [`d18-quality-flow/`](../diagrams/d18-quality-flow/facts.md).
2. `handbook/docs/diagrams/d18-quality-flow/enterprise.d2:2` (`model`) и строка под ней: версия для сайта импортирует общий стиль и модель и добавляет оверлеи `icons.d2` (`handbook/docs/diagrams/d18-quality-flow/icons.d2:1` (`kafka`)) и `links.d2`. `handbook/docs/diagrams/d18-quality-flow/dark.d2:1` (`dark`) импортирует только тёмный стиль и модель.
3. `handbook/docs/diagrams/<dNN-name>/enterprise.svg`: рисунок, его делает `./build.sh` и коммитит вместе с исходником.
4. `handbook/docs/diagrams/d18-quality-flow/facts.md:5` (`Green`): `facts.md`, таблица, которая даёт каждому узлу и ребру `file:line` и цитату из репозитория. Откройте [файл](../diagrams/d18-quality-flow/facts.md).
5. `handbook/docs/diagrams/index.md:13` (`D03`): одна строка в таблице каталога. Откройте [файл](../diagrams/index.md).
6. Страница, которая показывает схему: тег `<object type="image/svg+xml" data="...">`, как в главе [Качество](../architecture/quality.md), чтобы ссылки внутри SVG работали.

## Шаги { #steps }

Метка каждого шага есть в разделе [Статус](change-handbook.md#status) и в [разобранном примере](change-handbook.md#worked-example).

### Своя страница и её перевод { #an-own-page-and-its-translation-1 }

1. Напишите страницу в разделе того языка, который вам нужен, и до сборки сделайте `git add` для страницы, её перевода и любой заглушки: `handbook/tools/stage.py:161` (`ls-files`) копирует только файлы, которые отслеживает git, поэтому неотслеживаемая страница молча выпадает из сайта (`handbook/README.md:28` (`tools`)). Проверка: путь подходит под шаблон из `handbook/languages.toml:9` (`patterns`) или более поздний; путь без шаблона роняет сборку.
2. Поставьте метку (Implemented, Verified, Measured, Not proven) на каждое утверждение о состоянии проекта и источник на каждое число. Проверка: прочитайте [Метки статуса](../architecture/index.md#status-labels). Not proven: ни один тест не читает метки собственных страниц. Проверьте на копии: удалите метку и запустите сборку.
3. Пишите ссылки относительными. Ссылка на раздел той же страницы содержит имя файла, `x.md#id`, и никогда `](#id)` (`handbook/README.md:41` (`Правило`)). Проверка: `make check` запускает `tests/unit/test_docs_hygiene.py:218` (`test_relative_links_and_anchors_resolve`) по отслеживаемым страницам, а `./build.sh --check` запускает офлайн-проверку ссылок на обоих сайтах.
4. Добавьте перевод рядом со страницей: те же уровни заголовков, явные id, те же блоки кода и цели ссылок. Ссылка ведёт на основной файл, не на перевод. Проверка, из корня репозитория: `uv run --no-project --exclude-newer 2026-11-27 --with pytest==9.1.1 --with pyyaml==6.0.3 python -m pytest -p no:cacheprovider handbook/tests/test_translations.py -q` печатает `<n> passed`; вашу пару читает тест `handbook/tests/test_translations.py:350` (`test_real_pairs_are_consistent`).
5. Добавьте запись nav в оба конфига. Проверка: `handbook/tests/test_site_configs.py:44` (`test_configs_are_equal_without_language_keys`) и тест формы nav проходят в той же команде с `test_site_configs.py`.
6. У страницы раздела guides есть ещё один тест, `handbook/tests/test_guides.py:277` (`guide_problems`): фиксированный набор файлов (имя новой страницы руководства нужно добавить в `handbook/tests/test_guides.py:29` (`GUIDE_NAMES`)), девять разделов шаблона и существующий хеш коммита. Проверка: та же команда pytest с `test_guides.py`. У страницы раздела data свой тест, `handbook/tests/test_data_refs.py`: строка файла репо называется только как `<path>:<N>` со словом-якорем в скобках, и слово стоит на этой строке, но не прозой («строка 70»). Проверка: та же команда с `test_data_refs.py`.

### Генерируемая справочная страница { #a-generated-reference-page-1 }

1. Напишите функцию-генератор и вызов в `generate` (`handbook/tools/gen_reference.py:688` (`generate`)). Читайте только отслеживаемые файлы, как другие генераторы. Проверка: функция возвращает страницу, первая строка которой `# <Title>`.
2. Добавьте страницу-заглушку, тест и строки тестового репозитория. Проверка: `python -m pytest handbook/tests/test_gen_reference.py -q` с командой из шага 4 выше печатает `<n> passed`.
3. Добавьте записи nav. Проверка: тесты nav, как выше.
4. Соберите сайт. Проверка: `./build.sh --check`; сгенерированная страница появляется в `site/ru` и `site/en`. Образец `0afa3b3` добавил один генератор (`gen_dbt_docs`) с заглушкой, тестами и записью nav, но только в один конфиг; пара конфигов Not proven. Проверьте на копии: добавьте функцию, которая перечисляет файлы одной папки.

### Схема { #a-diagram-1 }

1. Нарисуйте модель в `model.d2`, версию для сайта в `enterprise.d2`, тёмную версию в `dark.d2`. Логотипы и ссылки живут только в `icons.d2` и `links.d2`; тёмная версия и PNG для постов не берут ни то, ни другое (`handbook/README.md:47` (`Логотипы`)). Проверка: `handbook/tests/test_icons.py:149` (`test_valid_tree_has_no_problems`) показывает, что принимают тесты.
2. Используйте логотип только там, где это разрешает владелец марки, и только из `handbook/docs/diagrams/_icons/`, со своей строкой в `LICENSES.md`. Проверка: тот же тест. Not proven: ни один логотип не добавлялся после схемы D18. Проверьте на копии: назовите иконку, для которой нет файла.
3. Напишите `facts.md`: `file:line` и цитату для каждого узла и ребра, псевдонимы длинных путей, объявленные в файле, разделы D18 о пробелах и «Render». Проверка: `handbook/tests/test_facts_refs.py:228` (`test_the_expected_facts_files_exist`) и тесты ссылок в том же файле проверяют только то, что каждый файл существует и каждая строка в пределах файла (`handbook/tests/test_facts_refs.py:106` (`bad`)); цитату со строкой они не сравнивают, поэтому цитаты проверяйте руками через `sed -n 'Np'`.
4. Запустите `./build.sh` из `handbook/`. Он рисует `enterprise.svg` и два файла PNG для постов (`handbook/build.sh:80` (`render_diagrams`)). Проверка: `git status` показывает новый SVG; сделайте для него `git add`, а вместе с ним для файлов `.d2` и `facts.md`.
5. Встройте схему в страницу тегом `object` и добавьте строку в `diagrams/index.md`. Проверка: `./build.sh --check`, он сравнивает размер `object` с `viewBox` SVG.
6. Запустите гейт: `cd handbook && ./build.sh --check`. Он падает, если SVG нет в git, он отличается от того, что в git (`handbook/build.sh:143` (`check_svg_drift`)), или у него нет исходника. Проверка: последняя строка `build ok (check, <n> s)`.

## Проверки { #checks }

| Команда | Ожидаемая последняя строка | Что доказывает |
|---|---|---|
| `cd handbook && ./build.sh --check` `handbook/README.md:12` (`--check`) | `build ok (check, <n> s)` | оба сайта собираются с `--strict`, SVG равен git, офлайн-ссылки обоих сайтов и внутри SVG, опечатки и тесты из `handbook/tests/` |
| то, что `--check` запускает последним шагом (`handbook/build.sh:165` (`run_tests`)) | итог pytest `<n> passed` | `test_translations.py`, `test_guides.py`, `test_icons.py`, `test_facts_refs.py`, `test_gen_reference.py` и другие |
| `uv run --no-project --exclude-newer 2026-11-27 --with pytest==9.1.1 --with pyyaml==6.0.3 python -m pytest -p no:cacheprovider handbook/tests/<file> -q` | `<n> passed` | один файл тестов, без сборки; запускается из корня репозитория, в форме, которую использует `run_tests` |

Гейт для `handbook/` это `./build.sh --check`. Тесты из `handbook/tests/` не входят в `make check` ([README справочника](../../README.md#проверки), `handbook/README.md:51` (`Проверки`)), но `make check` запускает тест гигиены репозитория по отслеживаемым страницам справочника (относительные ссылки, якоря, длинные тире), поэтому запускайте оба. Один зелёный `make check` не собирает сайт и не запускает тесты переводов, руководств и схем. Холодному кэшу один раз нужна сеть; версии инструментов и контрольные суммы зафиксированы (`handbook/README.md:20` (`Сеть`)). Точное `<n>` последней строки не записано, `Not proven`; формат это `echo` в конце `handbook/build.sh`.

## Что пишет данные и кто согласует { #what-writes-data-and-who-approves }

- Каждый шаг меняет файлы в `handbook/`. `./build.sh` пишет `site/` и `.cache/`, которые не коммитятся, перерисовывает закоммиченный `enterprise.svg` каждой папки схемы и хранит свои инструменты в кэше вне репозитория (`handbook/build.sh:14` (`cache`)). Ничто не пишет в стенд, lake или исходную базу.
- `./build.sh dbt` это единственная команда, которая обращается к сервису: она читает метаданные dbt из работающего Trino и пишет только в `handbook/.cache/dbt/` (`handbook/README.md:16` (`Trino`)). Для страницы она не нужна.
- Согласование: владелец платформы данных согласует изменение, которое заявляет новый факт о платформе; две роли определены в разделе [Что пишет данные и кто согласует](change-process.md#what-writes-data-and-who-approves). Для логотипа нужно разрешение владельца марки; правила в `handbook/docs/diagrams/_icons/LICENSES.md`.

## Откат { #rollback }

1. Сделайте `git revert` коммита. SVG, файлы `.d2` и `facts.md` возвращаются вместе.
2. Уберите записи nav из обоих конфигов, если они были закоммичены другим коммитом.
3. Генерируемой странице откат данных не нужен: она строится заново при следующей сборке.

Not proven: ни один откат изменения справочника не записан. Проверьте на копии: сделайте revert и запустите `./build.sh --check`.

## Разобранный пример { #worked-example }

Коммиты, которые построили этот справочник, два из них как примеры.

Коммит `bd8cdc1` сделал сборку сайта на двух языках. `git show --stat bd8cdc1` перечисляет 15 файлов, среди них:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `handbook/docs/architecture/index.ru.md` | новый, 35 строк: перевод английской страницы | своя страница, 4 |
| `handbook/docs/index.en.md` | новый, 40 строк: перевод русской главной страницы | своя страница, 4 |
| `handbook/languages.toml` | новый, 28 строк: язык каждого пути | своя страница, 1 |
| `handbook/zensical.en.toml` и `handbook/zensical.toml` | 191 и 18 строк: конфиг на каждый язык | своя страница, 5 |
| `handbook/tests/test_translations.py` | новый, 413 строк: тест пары | своя страница, 4 |
| `handbook/tests/test_site_configs.py` | новый, 77 строк: конфиги и форма nav | своя страница, 5 |
| `handbook/tools/stage.py` | 140 строк: какая версия страницы попадает в какой язык | своя страница, 1 и 4 |
| `handbook/README.md` и `handbook/build.sh` | 22 и 56 строк | Проверки |

Он доказывает пару перевода, шаблоны языков, два конфига и тесты, которые их охраняют. Он не показывает новую собственную страницу, добавленную в nav: изменения `handbook/zensical.toml` в нём это ключи языка, а не запись nav. Этот шаг `Not proven`.

Коммит `2f783ef` добавил схему D18. `git show --stat 2f783ef` перечисляет 32 файла, среди них:

| Файл | Изменение | Шаг руководства |
|---|---|---|
| `handbook/docs/diagrams/d18-quality-flow/` | `model.d2`, `enterprise.d2`, `dark.d2`, `icons.d2`, `links.d2`, `enterprise.svg`, `facts.md` | схема, 1 до 4 |
| `handbook/docs/architecture/quality.md` | 12 строк: заголовок, тег `object`, ссылка на `facts.md` | схема, 5 |
| `handbook/docs/diagrams/index.md` | 2 строки: строка каталога | схема, 5 |
| `handbook/docs/diagrams/_icons/` | логотипы и `LICENSES.md` | схема, 2 |
| `handbook/tests/test_icons.py` | новый, 568 строк | схема, 1 и 2 |
| `handbook/tools/svg_links.py`, `check_svg_links.py`, `png_source.py` | новые инструменты | схема, 4 |
| `handbook/build.sh`, `handbook/README.md` | 28 и 6 строк | схема, 6 |

Он доказывает шаги схемы. Он не доказывает:

- генерируемую справочную страницу целиком: `0afa3b3` (`git show --stat 0afa3b3`) добавил один генератор, `gen_dbt_docs`, с `handbook/docs/reference/dbt-docs.md` (3 строки), `handbook/tests/test_gen_reference.py` (31 строка) и строкой nav в `handbook/zensical.toml` (1 строка); это частичный образец, потому что тогда у сайта был один конфиг. `42ffc0b` создал модуль генераторов.
- запись nav в обоих конфигах и перевод страницы схемы: `Not proven`.
- живой запуск `./build.sh --check` для этого руководства: последняя строка более раннего запуска не записана в файлах, которые читает это руководство.

## Статус { #status }

| Часть | Метка |
|---|---|
| Файлы и якоря строк | Implemented: код есть |
| Пара перевода, шаблоны языков, файлы схем и их тесты | Verified: их покрывают `test_translations.py`, `test_site_configs.py`, `test_icons.py`, `test_facts_refs.py`; образцы `bd8cdc1` и `2f783ef` |
| Генерируемая справочная страница | Implemented: генераторы и `test_gen_reference.py` есть; `0afa3b3` частичный образец (один конфиг) |
| Последняя строка и время `./build.sh --check` | Not proven: вывод не записан; запустите на копии |
| Запись nav в обоих конфигах, откат | Not proven: образца нет, проверка дана в шаге |

Метки определены в [Архитектура, Метки статуса](../architecture/index.md#status-labels).
