# W. Собранный сайт справочника перед слиянием PR #2

Аудитор, 11.12.2026, ветка `study/handbook`, HEAD `45e99ad`. Сайт `handbook/site` читался как есть
(собран 23:20, после коммита HEAD 23:16), не пересобирался. Скрипты, снимки и выводы в
`<scratchpad>/audit/W-work/`.

## Итог

- Факт: сайт открывается и читается. Все 74 страницы меню каждого языка отдают 200, не пустые, без
  горизонтальной прокрутки при 1440 и 390 px, без ошибок консоли. Переключатель языка ведёт на ту же
  страницу (12 из 12), `site/index.html` ведёт на `ru/index.html`, `browser_check.py --mode http` даёт
  `14 ok, 0 fail`. Исправления P10, которые «Итог» называет сделанными, на месте (таблица ниже).
- Вывод: слиянию в `main` ничего не мешает. Перед публикацией на GitHub Pages нужны две правки:
  W-01 (6 ссылок зеркал на папки без index, на Pages это 404) и W-02 (главная обеих версий говорит
  «не публикуется», tests пишет «не входит в CI»). Остальные находки низкие.

## Находки

| # | серьёзность | страница или файл:строка | что не так | как проверить | предложение |
|---|---|---|---|---|---|
| W-01 | средняя | `ru|en/repo/docs/evidence.html`, `ru|en/repo/index.html`; источник HEAD `docs/evidence.md:24`, `:25`, `:154`, `:421`, `:445`, HEAD `README.md:171`; `handbook/tools/stage.py:178`, `:236-239` | Ссылки зеркал на папки `../dbt/models`, `../airflow/dags`, `../scripts/chaos`, `../docker/superset/dashboards` (2 раза), `docs/runbooks`. Папки в сайте есть (в них лежат зеркала файлов), `index.html` нет. `copyable` пропускает только файлы (`if not real.is_file()`), и `new_target` возвращает ссылку как есть. `python -m http.server` показывает список файлов, поэтому скаут P10 и lychee их не поймали. Вывод: на GitHub Pages 6 уникальных ссылок на язык дадут 404 (гипотеза о Pages, вживую не проверено) | `python3 -I W-work/links_check.py` -> `problems 12`; `rg -n -o 'href="(\.\./dbt/models|\.\./airflow/dags|\.\./scripts/chaos|\.\./docker/superset/dashboards|docs/runbooks)"' handbook/site/ru/repo` -> 6 строк | В `stage.py` ссылку на папку без README в зеркалах делать текстом (как off-site), а на папку с README вести на её `index.html`. Первым тест в `tests/test_stage.py`: ссылка `[x](../dbt/models)` в зеркале становится текстом |
| W-02 | средняя | `handbook/docs/index.md:3`, `handbook/docs/index.en.md:3`; `handbook/docs/engineering/tests.md:48`, `:50`, `tests.ru.md:48`, `:50` | Главная: «Сайт собирается локально, не публикуется» / «The site is built locally, is not published». tests: «Neither is part of `make check` or of any CI job». После выпуска по P08 (Pages, workflow `handbook.yml`, он сейчас в рабочем дереве оркестратора) это ложные утверждения, первое на первой странице | `rg -n 'не публикуется|is not published' handbook/docs/index*.md`; `rg -n 'any CI job|в задачи CI' handbook/docs/engineering/tests*.md` | Переписать вместе с выпуском: где сайт лежит и что гоняет CI. Строку «Локальный handbook» (`handbook/README.md:1`, зеркало `repo/handbook/index.html`) тоже |
| W-03 | низкая | все страницы обоих сайтов; `handbook/zensical.toml:2`, `zensical.en.toml:2` (`site_url = ""`) | 236 тегов `<link rel="canonical" href="/...">` от корня, без `/<repo>/ru/`. Навигацию не ломает (меню, переключатель, ресурсы относительные, `"base":".."`), но canonical на Pages укажет на чужой адрес. Ещё 180 корневых ссылок в `ru/404.html` и `en/404.html` (известно, B #7); корневого `site/404.html` нет, Pages покажет свою 404 | `rg -o --no-filename '(href|src)="/[^/"][^"]*"' handbook/site -g '*.html' -g '*.css' -g '*.js' | wc -l` -> 418 (= 236 canonical + 180 в 404 + 2 строки внутри `bpmn-viewer.production.min.js`, это проба библиотеки, не ссылка) | Задать `site_url` при выпуске или принять как есть и записать решение |
| W-04 | низкая | `ru/404.html` | Заголовок «404 - Not found» на русском сайте (G1 #18, косметика P10; в «Итоге» и в бэклоге не упомянут) | `grep -o '<h1[^>]*>[^<]*' handbook/site/ru/404.html` | Внести в бэклог или оставить решением; на Pages эта страница не используется |
| W-05 | низкая | `en|ru/engineering/dags.html`; генератор `handbook/tools/gen_reference.py` | Cron `*/15 * * * *` переносится на две строки при 1440 px (G3 #8 исправлен частично: пути больше не рвутся) | `W-work/cron.py` -> `['*/15 * * * *', 2]` (2 строки), остальные cron 1 | `white-space:nowrap` для кода cron или неразрывные пробелы в генераторе |
| W-06 | низкая | `diagrams/d07-lineage-date/enterprise.svg`; `handbook/docs/diagrams/d07-lineage-date/model.d2:150` | В заметке «On-time rate» код `delivered` наезжает на слово «is» («denominator i[s]delivered»); заголовки схем при этом целые | снимок `W-work/shots/c01_d07_note_crop.jpg`; проба `W-work/clip_control.py` -> `d07-lineage-date ['orders only. over 16']` | Переписать фразу без кода в конце строки или разбить строку |
| W-07 | низкая | `handbook/docs/operations/on-call.md:81`, `on-call.ru.md:81` | Ссылка `connect/snapshot.sh:3` указывает на строку `# Usage: ...`; утверждения про инкрементальный снимок, `op=r` и неизменные слот и offsets стоят в `:2` и `:4` | `sed -n 2,4p connect/snapshot.sh` | `connect/snapshot.sh:2`, `:4` |
| W-08 | низкая | `en/repo/handbook/index.html`; HEAD `handbook/README.md:39` | Зеркало README справочника на английском сайте целиком по-русски и без пометки «This page exists only in Russian»; README говорит, что зеркала `repo/` «только английские» | `python3 -I W-work/static_check.py` (раздел 1b: у `repo/handbook/index.html` пометки нет, совпадение «(note)» это цитата текста README) | Поправить фразу README или не зеркалить README справочника |
| W-09 | низкая | `ru|en/architecture/context.html` (BPMN D12) | Высота исправлена (svg 560 из 560), но при 390 px схема занимает около 190 px сверху блока, ниже около 330 px пустого места, подписи не читаются; при 1440 px пустая полоса около 150 px. Ссылка на статичную картинку есть | снимки `W-work/shots/m02_ru_context_bpmn.jpg`, `d02_ru_context_bpmn.jpg` | Высота блока по пропорции схемы или принять; на телефоне вести к статичной картинке |
| W-10 | низкая | `ru|en/dbt-docs/index.html` | Нет ссылки назад в справочник (B #6); в «Итоге» P10 и в бэклоге не упомянуто. Ширину при 390 px не проверял | `grep -c 'href="\.\./' handbook/site/ru/dbt-docs/index.html` -> 0 | В бэклог |

Отдельно, не находки: во время аудита оркестратор менял `README.md`, `OPERATIONS.md`, `tests/README.md`,
`handbook/README.md`, `docs/evidence.md`, `docs/runbooks/containers.md`, `tests/unit/test_workflows.py` и
добавил `.github/workflows/handbook.yml` (`git status --short` ниже). Сайт собран до этих правок; номера
строк этих файлов в отчёте даны по `HEAD` (`git show HEAD:<файл> | sed -n <N>p`). W-02 связана с
этими правками только тем, что они делают её утверждения ложными после слияния.

## P10: исправлено, проверено

| Пункт P10 (находки) | Что на сайте | Как проверено |
|---|---|---|
| 1. BPMN D12 150 px в блоке 560 (G3 #1, B #1, EN) | svg 560 из 560, 76 фигур, ru и en, 1440 и 390 px | `W-work/browse.py 8731 diag` -> `bpmn ru 1440 => [[560, 560, 76]]` и ещё 3 таких же; снимок `d02_ru_context_bpmn.jpg` |
| 2. D18 открывается на пустом углу (G3 #2, B #5, EN) | `scrollLeft 1413`, на первом экране рамки заголовок схемы, рамка с границей | тот же прогон `d18 ... {'scrollLeft': 1413}`; `browser_check.py --mode http` -> `ok d18-start ... first text at 40 in frame`; снимок `d03_ru_quality_d18.jpg` |
| 3. Сырой `<table>` в d02 facts, `<jar>`, d19 heartbeat, `\|`, обратные кавычки (G5a, G5b #3) | d02: `<table` 3, `</table>` 3; `lake_ro.gold.&lt;table&gt;`, `-javaagent:&lt;jar&gt;=9404`, `&lt;heartbeat.topics.prefix&gt;` в `<code>`; `\|` в d10, d11 нет; во всех статьях обоих сайтов открытий и закрытий таблиц поровну | `python3 -I W-work/static_check.py` -> `unbalanced tables: []`; снимок `d10_ru_d02_facts_tail.jpg` (остаток страницы не в ячейке) |
| 4. Около 30 вставок схем без ссылки на полный размер (G1 #3, G3 #3, G4 #2, G5b, EN) | 29 вставок на язык обёрнуты `<a>` на тот же SVG (58 всего); единственная «необёрнутая» `<img>` это запасная картинка внутри `<object>` D18, над рамкой есть «Открыть в полном размере» | `static_check.py` -> `wrapped in <a>: 29, unwrapped: [('architecture/quality.html', ...)]` |
| 5. Код в ячейках рвётся по буквам | 0 разрывов внутри слова на 148 страницах меню при 1440 px. Контроль: с возвращённым правилом темы та же проба находит 18 (rotate-secret en), 14 (on-call ru), 3 (dashboard en) | `browse.py 8731 crawl` -> `midword pages 0 total 0`; `W-work/controls.py` |
| 6. Заголовки схем d2 обрезаны (D02, D04, D06, D07, D09, D10, D11, D19, D21) | Видимого обрезания заголовков нет ни в одном из 17 SVG. Контроль на SVG до P10: `old d09 ... over 117`, `old d04 ... over 12`. Остатки: строки из неразрывных пробелов (невидимы) и W-06 | `W-work/clip_control.py` |
| 7. Английские подписи ссылок, «Sources» на русских страницах | Ссылок на переведённую страницу с её английским заголовком 0; известных подписей из G1-G5 (Context and scope, Change process и др.) 0; `<h2>Sources` на ru 0 | `W-work/labels_check.py` -> `0 on 0 pages`; `static_check.py` -> `h2 Sources on ru: 0 pages` |
| 8. Зеркала: ссылки в 404, бейдж CI | бейджа нет, ссылок на `actions/` и `.env.example` 0 на `repo/index`, evidence, harness, interview-notes. Но см. W-01 | `static_check.py`-проба в разделе «item 8» (вывод `badge 0 actions/ 0 .env.example href 0`) |
| 9. Генерируемые справочники | маски `*` целы (gold-catalog, columns, снимки `d04`, `d11`); префикс `${BIND_IP...}` убран из ячеек с пояснением над таблицей; в silver 7 колонок вместо 8, таблица прокручивается в своей рамке; make-commands 44 цели = 44 в Makefile; cron частично, W-05 | `static_check.py` (`Generated at build time with <em>: 0 pages`); сверка make-commands в теле отчёта ниже |
| 10. Урок 1 «слева направо» про D05 | «Читайте её сверху вниз»; `d05-data-flow/model.d2:1` `direction: down`. Оставшиеся «слева направо» в уроках 4, 5 про D20 (`direction: right`) и в уроке 3 про шестнадцатеричные числа: верно | вывод `python3` по `site/ru/learn/*.html`, `grep -n '^direction' handbook/docs/diagrams/*/model.d2` |
| 11. Длинные абзацы dashboard, caveats; три команды newcomer | dashboard: самая длинная строка вне таблиц 850 знаков (было 1715), caveats 869 (было 1729); newcomer: функция `q()` и три коротких запроса | `handbook/docs/roles/newcomer.md:13-18`; подсчёт длины строк в `python3` |
| Р-5 прототипы | страниц `prototypes` в сайте нет | `ls handbook/site/ru` |
| Р-6 подписи переключателя темы | «Светлая тема», «Тёмная тема», «Как в системе»; `Switch to dark mode` на ru 0 | `static_check.py` |

Бэклог P10 (осознанно не исправлено):

| Пункт бэклога | Статус на сайте | Мешает выпуску |
|---|---|---|
| Проба `d18-start` не отличает прокрутку по тексту от запасной «середины» | факт: сейчас `scrollLeft 1413`, рамка открыта на заголовке | нет: дыра в пробе, не на сайте |
| Порт без префикса `BIND_IP` в справочнике портов не помечается | в `docker/compose.yaml` таких портов сейчас нет (проба по `ports:` пустая) | нет |
| Вложенные скобки «( path ( label ))» | видно на `en/data/dashboard.html` (снимок `d09_en_dashboard_charts.jpg`) | нет, косметика |
| Подписи ссылок на документы репозитория по-английски (около 740) | есть, решение владельца | нет |
| Широкие таблицы на телефоне листаются вбок | таблица листается внутри своей рамки, вся страница не прокручивается (0 страниц с прокруткой при 390 px) | нет; снимок `m03_ru_oncall_table.jpg` |

## Проверено и чисто

- Навигация: `python3 -I W-work/nav_check.py` -> `[ru] nav links 80, unique pages 74 ... problems: 0`, то же `[en]`; у каждой страницы меню есть пара в другом языке. Браузер: 148 страниц при 1440 и 148 при 390 px, `non200 []`, `short []`, `hscroll>0 []`, `errors []` (`W-work/browse_crawl.json`).
- Переключатель языка: 12 страниц (главная, start, roles, learn, guides, data, architecture, operations, engineering, reference, зеркало evidence, facts D12) -> та же страница, `True` у всех 12. Корень: `http://127.0.0.1:8731/` -> `.../ru/index.html`; `handbook/site/index.html` содержит `url=ru/index.html`.
- Ссылки: 29 471 внутренняя ссылка по всем страницам обоих сайтов (кроме dbt-docs, colibri, 404), с якорями; проблем 12, все это W-01. Главная и страницы ролей (16 страниц, 90-118 ссылок каждая) без проблем.
- Ссылки из SVG: 26 внутренних ссылок (все из D18), файлы и якоря есть. Глазами по HTML 5: `FreshnessAbove15m` -> runbook «Silver behind bronze (FreshnessAbove15m)», `GoldStaleAtRest` и `make reconcile ...` -> runbook dq-checks, `ConnectorNotRunning` -> runbook connector-failed, `7 contracts ...` -> `repo/contracts/index`, `make verify-fast: bronze_offsets_ok` -> `architecture/quality` (страница «Качество»).
- Подпапка: в `<a>`, `src` и CSS обоих сайтов корневых ссылок нет, кроме canonical и 404 (W-03); переключатель языка относительный (`../../en/index.html`), `"base":".."`; `site/index.html` 0 корневых (`rg -c` код 1, совпадений нет).
- Пометка языка: en-сайт 87 страниц с источником в `docs/`, расхождений 0 (уроки получают «This page exists only in Russian»). ru-сайт: 8 генерируемых страниц (`reference/*`, `engineering/dags`, `make-commands`, `ports-profiles`) без пометки, так задумано: HEAD `handbook/README.md:39` («Пометку не получают ... генерируемые справочные страницы»).
- Устаревшее после слияния: `study/handbook` на страницах 0; «не слито» в смысле ветки 0 (совпадения про «silver has not merged» не о ветке); найдено только W-02.
- Выборка 14 страниц (7 ru, 7 en): ru `start/first-run`, `roles/newcomer`, `learn/04-kafka`, `guides/add-dag`, `data/metrics`, `architecture/decisions`, `operations/on-call`; en `start/architecture-in-5-minutes`, `roles/platform`, `guides/rotate-secret`, `data/dashboard`, `architecture/runtime`, `engineering/make-commands`, `reference/gold-catalog`.
  - `file:line`: `python3 -I W-work/refs_check.py <страницы>` -> 328 ссылок с проверкой цитаты-якоря в строке, проблем 0. Вручную по on-call 32 ссылки (`sed -n`), все верны, кроме W-07.
  - Цели `make`: все упомянутые цели есть в Makefile (`unknown []` по каждой странице).
  - Числа: `alerts.yml` 16 правил, 5 `page`, 11 `warn` (on-call:62); `DECISIONS.md` 30 строк ADR, 25 разделов, без раздела ровно 002, 009, 014, 015, 017 (decisions); gold-catalog 8 моделей = 8 файлов `dbt/models/marts/*.sql`; make-commands 44 = 44 цели с `##`; Grafana `"from": "2024-08-01..."` (`observability/grafana/dashboards/marketplace.json:9`); стенд через `lake_ro`: `false 96358`, `2026-07-18 04:47:13`, 7 таблиц источника в bronze (newcomer:20, architecture-in-5-minutes:21).
  - Перевод: числа пар страниц совпадают (`python3 -I W-work/pair_numbers.py`, одна разница в add-dag это «5 minute» против «пятиминутной», смысл тот же); architecture-in-5-minutes и newcomer сверены по тексту, смысл совпадает.
- `browser_check.py --mode http`: 14 строк `ok`, `browser_check: 14 ok, 0 fail, 0 skip`.

## Не проверено

- `browser_check.py --mode file` (известный `fail` поиска): `uv run --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py --mode file`.
- Поведение настоящего GitHub Pages (W-01 и W-03 выведены из устройства Pages): после выпуска `curl -sI https://<user>.github.io/<repo>/ru/repo/dbt/models` и открыть 404.
- Тёмная тема, 1024 px, Firefox и Safari, клики по вкладкам и `<details>`: снять `browse.py` с `color_scheme="dark"` и другими движками Playwright.
- Порядок поиска на английском сайте (B #8): в браузере `en/index.html`, поиск `kafka`.
- dbt-docs и colibri при 390 px (B #6): снимок `ru/dbt-docs/index.html` при 390x844.
- Глазами просмотрены 11 снимков 1440 и 3 снимка 390; остальные 3 страницы выборки (first-run, platform, runtime) проверены только по HTML и источнику.

Снимки: `<scratchpad>/audit/W-work/shots/` (`d01`-`d11` 1440x900, `m01`-`m03` 390x844, `c01` вырезка D07). Для приёмки: `d02_ru_context_bpmn.jpg`, `d03_ru_quality_d18.jpg`, `m03_ru_oncall_table.jpg`.

Инструкций в данных не встретилось. Диск `/tmp` был заполнен около 19:22-19:26 UTC; две команды тогда потеряли вывод, после освобождения места они повторены, на результаты не влияет.

## Состояние дерева

```
$ git status --short
 M OPERATIONS.md
 M README.md
 M docs/evidence.md
 M docs/runbooks/containers.md
 M handbook/README.md
 M tests/README.md
 M tests/unit/test_workflows.py
?? .github/workflows/handbook.yml
$ git diff --stat
 7 files changed, 93 insertions(+), 14 deletions(-)
```

Всё это правки оркестратора во время аудита, не мои. Я писал только в scratchpad.
