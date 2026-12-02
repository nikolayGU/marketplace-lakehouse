# P01. Остаток пилота D18 и два языка сайта

Статус: исполнен 02.12.2026, коммиты `d5ba802` (часть А) и `bd8cdc1` (часть Б); ждёт пробы
владельца на `./build.sh serve` (последний открытый пункт «Готово, когда»). «Итог» внизу.

## Цель

Две части, два коммита в ветке `study/handbook`.

- Часть А: закрыть три хвоста пилота D18 (П18-1, П18-2, П18-6 в `implementation-plan.md`).
- Часть Б: сайт собирается на двух языках из одного источника, в шапке переключатель
  «Русский / English», который ведёт на ту же страницу другого языка. Страница без перевода
  показывается на своём языке с пометкой. Перевод держит тест совпадения структуры.

После пакета руководства (P02), уроки (P03) и переводы (P05) пишутся парой файлов без правки сборки.

## Находки пакета

| ID | Приоритет | Суть | Где подробности |
|---|---|---|---|
| А1 | низкий | `png_source.py` снимает оверлей только в написании `...@icons`: `...@icons.d2` и `x: @icons` уходят в PNG для постов | «Вход», 1 |
| А2 | низкий | слово «Click» ищется с учётом регистра | «Вход», 2 |
| А3 | низкий | исключение `_icons` в pre-commit захватывает и `_icons/LICENSES.md` | «Вход», 3 |
| Б1 | высокий | промежуточная папка на язык: `.cache/stage/ru`, `.cache/stage/en` | «Шаги», Б1 |
| Б2 | высокий | два конфига Zensical и тест их совпадения | «Шаги», Б2 |
| Б3 | высокий | переключатель в шапке и переход на ту же страницу | «Шаги», Б3 |
| Б4 | высокий | `build.sh`: обе сборки, проверки по обоим сайтам, просмотр | «Шаги», Б4 |
| Б5 | высокий | тест пары «страница и перевод» | «Шаги», Б5 |
| Б6 | средний | две страницы переведены как доказательство, по одной в каждую сторону | «Шаги», Б6 |
| Б7 | средний | `handbook/README.md` и документы плана | «Шаги», Б7 |

## Решения владельца и действия класса C

- «ок» владельца 02.12 на остаток D18 и этап 8; переключатель языков его словами: «язык по
  возможности оставить переключатель анг рус» (журнал «ок» HANDOFF).
- В-1 решено владельцем 02.12: `site/index.html` ведёт на русский сайт («язык по умолчанию
  русский»).
- П18-3 (раскладка D18) и П18-5 (логотипы на D01, D02, D05): спросить там же. В этом пакете не
  делаются при любом ответе: «да» значит отдельный пакет, записать в «Итог».
- «ок» на точную команду, один раз перед первой сборкой части Б: `rm -r handbook/site`. Это
  только результат сборки (в `.gitignore`, пересоздаётся `./build.sh`). Зачем: Zensical чистит
  свой `site_dir` (`site/ru`, `site/en`), а старые страницы одноязычной сборки в корне `site/`
  остаются и попадают в просмотр. Проверка после: `ls handbook/site` пусто или папки нет.
- Других действий класса C нет. Для коммита кода нужна отметка `make verify-fast`, то есть работающий
  core. Если core стоит: стоп, владельцу команда `docker start <имена>` на «ок» по форме §2.
- Слияние в `main` и push запрещены. Коммиты в `study/handbook` входят в рутину сессии.

## Зависимости

Нет. От части Б зависят P02, P03, P05.

## Вход

Сверить первым шагом (проверено 02.12 на `608b53d`).

1. `handbook/tools/png_source.py:23`: `IMPORT = re.compile(r"^(\s*)\.\.\.@(\S+)\s*$")`, только
   форма со спредом. Строка 83 сравнивает `Path(match.group(2)).name in SITE_ONLY`, а строки 49 и
   62 сравнивают `.stem`: для `...@icons.d2` имя равно `icons.d2`, оверлей остаётся в копии.
2. `handbook/tools/png_source.py:25`: `SITE_CONTENT = re.compile(r"\bicon:|\blink:|\btooltip:|Click")`.
3. `.pre-commit-config.yaml:10` и `:12`: `exclude: ^(data/sample/|handbook/docs/diagrams/_icons/)`;
   тест `handbook/tests/test_icons.py:559`.
4. `handbook/build.sh`: `zensical()` на строке 45, `stage_site` 100, `build_site` 104,
   `check_links` 116, `check_svg_links` 120, просмотр на строках 146-148 (`zensical serve`),
   `serve_addr` на строке 16; тест `handbook/tests/test_build_scripts.py:145` требует строку
   `serve -a "$serve_addr"`.
5. `handbook/zensical.toml`: `site_dir = "site"` (4), `docs_dir = ".cache/stage"` (6),
   `extra_javascript` (77), `language = "ru"` (93).
6. `handbook/lychee.toml:6`: `root_dir = "site"`. Три места зависят от раскладки сайта: строка 11
   `/handbook/actions/(runs|workflows)/` (ссылки `../../../actions/` из зеркал документов),
   строки 12-16 с началом `/site/repo/`, и `exclude_path` на строках 21-22 (`site/dbt-docs/`,
   `site/lineage-colibri/`).
7. `handbook/tools/stage.py`: `copy_docs` 280, `build_stage` 293, `main` 365; `--stage` обязан
   лежать внутри `handbook/.cache`.
8. `tests/unit/test_docs_hygiene.py:91`: якорь ссылки сверяется с заголовками файла, на который
   она ведёт, по правилу якорей GitHub; запись `{ #id }` тест не понимает. Следствия: ссылки
   пишутся на основной файл `x.md`, а не на `x.ru.md`; ссылка на раздел той же страницы пишется
   с именем файла, `](x.md#id)`, а не `](#id)` (иначе в переводе тест гигиены даёт «no such
   anchor»). `tests/unit/` в границы пакета не входит.
9. В `handbook/docs/diagrams/` 20 файлов `facts.md` и `_icons/LICENSES.md` написаны по-английски
   и собираются в страницы (`find handbook/site/diagrams -name facts.html | wc -l` даёт 20).
10. Пробы Zensical 0.1.3 (02.12, папка в scratchpad, `uvx --offline zensical==0.1.3`):
   - `zensical build --help` печатает `-f, --config-file PATH`; сборка с `-f` и `site_dir =
     "site/en"`, `docs_dir = ".cache/stage/ru"` проходит со `--strict`.
   - `[project.extra] alternate` с `link = "../ru/index.html"` на странице `sub/page.html` даёт
     `<a href="../../ru/index.html" hreflang="ru" class="md-select__link">`: ссылка считается от
     корня сайта и работает с диска. Она ведёт на главную, а не на ту же страницу.
   - Страница вне `nav` собирается, `--strict` не падает.
   - `## Заголовок { #soft-deletes }` и `{ #гарантии-доставки }` дают `id` как написано; ссылка
     на несуществующий якорь роняет `--strict`.

## Границы

Менять можно: `handbook/` (кроме `site/`, `.cache/`), `.pre-commit-config.yaml` (только две строки
`exclude`), `docs/planning/23-handbook/`, `docs/HANDOFF.md`, `docs/NEXT_SESSION.md`.

Нельзя: код платформы, `pyproject.toml`, `uv.lock`, `Makefile`, `.github/`, хуки и
`.claude/settings.json`, документы `main` (`README.md`, `OPERATIONS.md` и другие: на сайте они
остаются только английскими). Не переименовывать существующие страницы `handbook/docs`.

Живой стек: только чтение (`make verify-fast`).

## Шаги

Код пишет `implementer`, тест на отказ первым; Markdown и переводы `docs-writer`; документы плана
оркестратор. Тесты: `uv run --no-project --with pytest==9.1.1 --with pyyaml==6.0.3 python -m
pytest handbook/tests -q` из корня репо, или целиком `cd handbook && ./build.sh --check`.

### Часть А

- А1. Тесты в `handbook/tests/test_icons.py`: папка с `...@icons.d2` даёт копию без оверлея;
  `x: @icons` или `x: @links` в любом `.d2` папки (`enterprise.d2`, `model.d2`, `dark.d2`,
  `sketch.d2`), в том числе с `--plain`, даёт отказ. Сейчас красные: строка 83 сравнивает имя
  с расширением, а `IMPORT` и `plain()` (строки 60-63) видят только форму со спредом. Правка:
  сравнивать `.stem`; map-импорт оверлея считать ошибкой с понятным текстом (в дереве так не
  пишут, поддерживать форму не нужно).
- А2. Тест: `click here` и `CLICK` в `model.d2` дают отказ. Правка: `re.IGNORECASE` для слова,
  ключи `icon:`, `link:`, `tooltip:` остаются как есть.
- А3. Тест в `test_icons.py`: `exclude` подходит к `_icons/prometheus.svg` и `_icons/x.png` и не
  подходит к `_icons/LICENSES.md`. Правка: `handbook/docs/diagrams/_icons/.*\.(svg|png)$`.
- Проверки, ревью, коммит: `handbook: d18 pilot leftovers, overlay import forms, click case,
  narrower pre-commit exclude`.

### Часть Б

- Б1. `stage.py --lang ru|en` строит `.cache/stage/<lang>`. Правила выбора страницы:
  - перевод лежит рядом: `x.ru.md` или `x.en.md`; у страницы не больше одного перевода;
  - язык `x.md` без перевода задаёт новый `handbook/languages.toml` шаблонами путей, первый
    подошедший выигрывает: `diagrams/*/facts.md`, `diagrams/_icons/**`,
    `diagrams/prototypes/**`: `en`; `start/**`, `learn/**`, `roles/**`, `diagrams/index.md`,
    `index.md`, `prototypes.md`: `ru`; `architecture/**`, `data/**`, `operations/**`,
    `engineering/**`, `guides/**`, `reference/**`: `en`; путь без шаблона это ошибка сборки;
    при переводе язык `x.md` другой, чем суффикс перевода;
  - список `single_language` в том же файле: страницы, которые по замыслу живут в одном языке
    и пометку не получают (`diagrams/*/facts.md`, `diagrams/_icons/**`,
    `diagrams/prototypes/**`, `prototypes.md`);
  - в папку языка страница всегда ложится как `x.md`; файлов с суффиксом там нет;
  - своя страница не на языке сайта получает после первого заголовка пометку (admonition) «This
    page exists only in Russian» или «Страница пока только на английском»; зеркала документов
    репо (`repo/`) и генерируемые страницы пометку не получают.
  Тесты первыми в `handbook/tests/test_stage.py`: выбор версии, пометка, отсутствие суффиксов,
  ошибка на два перевода и на перевод без основной страницы, `facts.md` без пометки в обоих
  языках, путь без шаблона, генерируемая страница без пометки в обоих языках (генератор пишет
  поверх английской заглушки из Git после расстановки пометок; тест смотрит итог в папке языка).
- Б2. Конфиги `handbook/zensical.toml` (ru) и `handbook/zensical.en.toml`: отличаются только
  `site_dir` (`site/ru`, `site/en`), `docs_dir`, `theme.language`, `site_name` и подписями `nav`.
  В обоих `[project.extra] alternate` с `../ru/index.html` и `../en/index.html`. Тест
  `handbook/tests/test_site_configs.py`: после удаления этих ключей конфиги равны, а списки путей
  `nav` совпадают по порядку.
- Б3. `handbook/docs/assets/js/lang-switch.js` в `extra_javascript` обоих конфигов. По клику на
  `a.md-select__link[hreflang]` считает адрес в момент клика: корень своего языка это `href`
  ссылки с `hreflang`, равным `document.documentElement.lang`, без `index.html`; цель это корень
  другого языка плюс остаток `location.href` после своего корня. Обработчик один, на `document`:
  так он переживает `navigation.instant`. Без скрипта ссылка ведёт на главную.
- Б4. `build.sh`: stage и build для обоих языков; `site/index.html` с относительным переходом
  на язык по В-1; lychee по каждому сайту со своим корнем (`--root-dir site/<lang>`); в `lychee.toml`
  три правки под новую раскладку: исключения `/site/(ru|en)/repo/`, шаблон ссылок на actions
  (из `site/<lang>/repo/docs/` они попадают в `handbook/site/actions/`) и `exclude_path` для
  `site/(ru|en)/dbt-docs/` и `lineage-colibri/`; `check_svg_links.py` по обоим; `./build.sh serve`
  собирает оба сайта и отдаёт `site/` статикой на `serve_addr` (`python3 -m http.server`), иначе
  переключатель в просмотре не работает. Тест `test_serve_port_is_not_a_published_compose_port`
  поправить под новую строку, смысл оставить; `test_lychee_skips_generated_dbt_pages_but_checks_the_rest`
  под новые пути.
- Б5. `handbook/tests/test_translations.py`, пара `x.md` и перевод: равны число заголовков по
  уровням и по порядку; блоки кода дословно; список целей ссылок; набор фрагментов в обратных
  кавычках; число строк таблиц; набор `id` заголовков (в переводе явный `{ #id }`, равный якорю
  основной страницы). Ни на одной своей странице нет ссылки вида `](#id)` («Вход», 8). Ещё: в
  `site/ru` и `site/en` одинаковый набор путей HTML. Сначала тесты на
  отказ на временных деревьях: каждое расхождение даёт находку.
- Б6. Перевести `handbook/docs/index.md` (ru, перевод `index.en.md`) и
  `handbook/docs/architecture/index.md` (en, перевод `index.ru.md`). Термины из
  `start/glossary.md` не переводятся (bronze, silver, gold, checkpoint, offset, slot, MERGE).
- Б7. `handbook/README.md`: команды, раздел «Языки» (как добавить перевод, правило ссылок с
  якорем). План: отметить критерий 2.27 в `acceptance-criteria.md` (раздел 8
  `documentation-architecture.md` и замена критерия 1.10 уже сделаны 02.12), статус в `README.md`
  папки, «Итог» сюда, HANDOFF, NEXT_SESSION: отдельным коммитом `docs:` (§5 `13-harness.md`).
- Проверки, `reviewer` (предмет «код»), `make verify-fast`, коммит: `handbook: two language
  build, header switcher to the same page, translation parity test`.

## Готово, когда

- [x] `cd handbook && ./build.sh --check` -> последняя строка `build ok (check, N s)`
- [x] `ls handbook/site` -> `en  index.html  ru` (после `rm -r handbook/site` по «ок» и сборки)
- [x] `diff <(cd handbook/site/ru && find . -name '*.html' | sort) <(cd handbook/site/en && find . -name '*.html' | sort)` -> пусто
- [x] `grep -c 'hreflang' handbook/site/en/architecture/index.html` -> не меньше 2
- [x] `grep -l 'exists only in Russian' -r handbook/site/en/start | head -1` -> есть файл
- [x] `grep -rln 'exists only in Russian\|только на английском' handbook/site/*/repo handbook/site/*/diagrams/*/facts.html | wc -l` -> `0`
- [x] `grep -l 'только на английском' handbook/site/ru/reference/*.html handbook/site/ru/engineering/{dags,make-commands,ports-profiles}.html | wc -l` -> `0`
- [x] `make check` -> успех, `.check-stamp` обновлён
- [x] `make verify-fast` -> последняя строка `verify ok`
- [ ] Владелец на `./build.sh serve` (http://localhost:8008/) переключил язык на странице
      `architecture/index` и остался на той же странице; с диска (`site/index.html`) тоже
- [x] `git status --short` пуст после коммитов частей и коммита `docs:` с «Итогом»
- [x] `git ls-remote --heads origin study/handbook` -> пусто (ветка не отправлена)

## Не входит

Перевод остальных страниц (P05), руководства (P02), уроки (P03), перевод документов `main`,
сценарий Playwright для клика (P06), публикация (P08).

## Риски и откат

- `document.documentElement.lang` или класс `md-select__link` в теме другие: сверить по
  собранному HTML до написания скрипта (`grep -o '<html[^>]*>' site/ru/index.html`).
- Корневые ссылки Zensical (canonical, 404) при двух сайтах: lychee запускать по сайту на язык.
- dbt docs и colibri (2,5 и 4 MB) копируются в оба сайта: приемлемо; если мешает, один раз в
  `site/` и ссылка из обоих.
- Откат: `git revert` коммита части; части независимы.

## Расхождения с отчётом аудита

Нет: пакет написан по плану `implementation-plan.md` («Остаток пилота», «Пересмотр 02.12»).

## Итог

02.12.2026, оркестратор на Opus по `/task`. Решения владельца в сессии (журнал «ок» HANDOFF):
рутина сессии «да»; «ок» на `rm -r handbook/site` (выполнен 14:33 UTC: до 18 записей, после
папки нет, после сборки `en index.html ru`); П18-3 «нет» (окно с прокруткой на D18 остаётся,
отдельного пакета нет); П18-5 «нет»; третий круг исправлений части А сверх регламента.

### Часть А

```text
Критерий: «Шаги», часть А, А1-А3
Изменение: d5ba802: handbook/tools/png_source.py, handbook/tests/test_icons.py, .pre-commit-config.yaml
Проверка: pytest handbook/tests -> 307 passed; ./build.sh --check -> build ok (check, 110 s);
  make check -> 2245 passed, 149 skipped; make verify-fast -> verify ok (дерево 53745b3);
  02.12 14:28-14:31 UTC, HEAD 83d9552
Независимо: reviewer, четыре прохода: «принять с замечаниями» (1 средняя, 4 низких), «вернуть»
  (`\bclick\b` пропускал Clicking, ослабление против HEAD), «вернуть» (`...@icons/` уходил в PNG,
  регрессия против HEAD), после третьего круга «принять»; новые тесты на коде HEAD: 110 failed, 77 passed
Не проверено: нет
Риски: ложное срабатывание строгих правил (метка с текстом «@icons», слово с «click» внутри,
  например clickstream) роняет сборку с понятным текстом; так выбрано: промах тихо унёс бы
  логотипы и клики в PNG для постов
```

Итоговые правила (`png_source.py`, docstring): оверлей узнаётся по файлу, в который разрешается
путь импорта (`icons/`, `./icons`, `icons.legend`, `@ icons` значат `icons.d2`), и снимается только
спредом целой строкой в самом `enterprise.d2`; любая другая запись оверлея и любой импорт в
`enterprise.d2`, кроме спреда целой строкой, это отказ; ключи `icon`, `link`, `tooltip` ловятся и с
пробелом перед двоеточием; click ищется подстрокой без учёта регистра (не слабее HEAD, который
искал `Click`). Exclude pre-commit: `_icons/.*\.(svg|png)$`, `LICENSES.md` проверяется.
Процесс: исполнитель в кругах 1-3 писал код раньше тестов; что новые тесты падают без правки,
подтверждено прогоном против HEAD (оркестратор: 50 failed после круга 1; reviewer: 110 failed
после круга 3).

### Часть Б

```text
Критерий: «Готово, когда», строки 1-9, 11, 12
Изменение: bd8cdc1: handbook/tools/stage.py, handbook/languages.toml, handbook/zensical.toml,
  handbook/zensical.en.toml, handbook/docs/assets/js/lang-switch.js, handbook/build.sh,
  handbook/lychee.toml, тесты test_stage.py, test_site_configs.py, test_build_scripts.py,
  test_translations.py, переводы docs/index.en.md и docs/architecture/index.ru.md,
  handbook/README.md (команды, раздел «Языки»), docs/roles/platform.md (ссылка на runbooks)
Проверка (02.12 ~15:00 UTC, дерево ce5ac4d на HEAD d5ba802, закоммичено как bd8cdc1):
  cd handbook && ./build.sh --check -> обе сборки «No issues found» со --strict, lychee по ru и en
    «0 Errors», 360 passed, build ok (check, 15 s)
  ls handbook/site -> en index.html ru
  diff наборов *.html site/ru и site/en -> пусто (90 страниц в каждом)
  grep -c hreflang handbook/site/en/architecture/index.html -> 4
  grep -l 'exists only in Russian' -r handbook/site/en/start | head -1 -> site/en/start/what-is-this.html
  пометки в site/*/repo и diagrams/*/facts.html -> 0
  «только на английском» в site/ru/reference/*.html и engineering/{dags,make-commands,ports-profiles}.html -> 0
  make check -> 2245 passed, 149 skipped; make verify-fast -> verify ok
  git ls-remote --heads origin study/handbook -> пусто
Независимо: reviewer: «принять с замечаниями» (2 средних, 6 низких); средние и низкие 3, 6, 7, 8
  исправлены, повтор: «принять с замечаниями» (2 низких); новые тесты на коде HEAD: 51 failed,
  32 passed, точечные мутации stage.py, конфигов, lychee и build.sh красные
Не проверено: проба владельца на ./build.sh serve («Готово, когда», строка 10)
Риски: ниже
```

Замена пробы владельца до неё: headless Chromium (Playwright 1.48.0, chromium-1140 из кэша),
скрипт в scratchpad сессии (сценарий для `browser_check.py` P06): по http en/architecture ->
ru/architecture, ru/architecture -> en/architecture, ru/start/glossary.html#offset ->
en/start/glossary.html#offset, en/index -> ru/index, переход по ссылке и затем переключение: 5 из
5; с диска первые четыре: 4 из 4. `./build.sh serve`: `/`, `/ru/architecture/index.html`,
`/en/architecture/index.html` отвечают 200.

Решения оркестратора (обратимые, строкой): язык `x.md` всегда из `languages.toml`, перевод с
суффиксом его же языка это ошибка сборки; пометка `!!! note` сразу после первого заголовка;
подписи nav русского конфига не менялись, английские переведены; на странице с переводом
повторный заголовок без явного `{ #id }` это находка теста (Zensical даёт повтору якорь `_1`,
правило GitHub `-1`); переключатель пропускает клики с модификаторами (открыть в новой вкладке).

Найдено и исправлено вне шагов: `roles/platform.md:9` ссылался на папку `../../../docs/runbooks`.
`stage.py` переписывает только ссылки на файлы, и в старой раскладке ссылка случайно попадала в
исходную папку репозитория; на уровень глубже lychee дал «File not found». Теперь
`../../../OPERATIONS.md#runbooks`.

Не исправлено, низкие замечания ревью:
- `test_translations.py`, `Page.repeated()`: неявный якорь, совпавший с явным id ниже по
  странице, не ловится (Zensical даст первому `_1`). Закрыть в P05 до массовых переводов.
- Тест индекса сайта не проверяет отдельным случаем ветку «цели meta refresh нет».
- instant-навигация на сайте не работает: при пустом `site_url` в `sitemap.xml` относительные
  `<loc>`, тема не перехватывает клики, каждый переход это полная загрузка. Переключатель
  проверен на полной загрузке (пятый случай выше тоже полная загрузка). Повторить в P08, если
  будет задан `site_url`.
- Фрагмент `handbook/README.md` про правила части А попал в коммит части Б (сказано в сообщении
  коммита).

Риски: dbt docs и colibri копируются в оба сайта (по 2,5 и 4 MB), приемлемо. Перевод без явных
id в порядке заголовков тест не пропустит; P05 опирается на это правило.
