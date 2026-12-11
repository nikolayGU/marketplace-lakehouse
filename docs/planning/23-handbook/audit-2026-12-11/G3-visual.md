# G3: просмотр страниц глазами (architecture, engineering, reference), ru, 11.12.2026

Аудитор, только чтение. Ветка `study/handbook`, HEAD `46c4289`. Скриншоты из
`/tmp/claude-1000/s/361545702791/scratchpad/pages/ru/` (Chromium 1440x900, колонка статьи,
куски по 1500 px). Каждое подозрение сверено с HTML в `handbook/site/ru/...` и с источником.
Браузер я сам не запускал: в списке разрешённого его нет. Поэтому причины рендера даны как вывод
из CSS и JS, а команда для проверки указана.

## 1. Находки

| # | Страница | Кусок PNG | Что видно | Серьёзность | Источник file:line | Правка |
|---|---|---|---|---|---|---|
| 1 | architecture/context | `ru_architecture_context__00.png` (низ), `__01.png` (верх) | BPMN D12 нарисован примерно на 150 px сверху и срезан горизонтально посередине второй дорожки. Ниже около 420 px пустого места, затем «Статичная запасная картинка». Видны полторы дорожки из четырёх | ломает чтение | `handbook/docs/architecture/context.ru.md:23` (`<div class="bpmn-diagram" ...>`); `handbook/docs/assets/js/bpmn-init.js:36` (`el.style.height = "560px"`), `:42`, `:44`; правило темы `.md-typeset img,.md-typeset svg,.md-typeset video{max-width:100%;height:auto}` в `handbook/site/ru/assets/stylesheets/modern/main.e2cf241e.min.css` | Вернуть холсту высоту: в `bpmn-init.js` после `new BpmnJS` задать svg холста `style.height = "100%"` или добавить CSS `.md-typeset .bpmn-diagram svg{height:100%}`. Пробу `BPMN_DRAWN` (`handbook/tools/browser_check.py:303-306`) усилить: высота svg не меньше высоты контейнера |
| 2 | architecture/quality | `ru_architecture_quality__01.png` | Под словами «прокручивается по обеим осям внутри рамки ниже» около 765 px белого поля. Рамки не видно, на первом экране схемы D18 нет ничего | ломает чтение | `handbook/docs/architecture/quality.ru.md:37`, `:39` (`<div style="overflow:auto; max-height:85vh"><object ... style="width:2607px; height:5852px; ...">`) | Задать рамке видимую границу. При загрузке прокрутить её к началу пути (`scrollLeft` около 1150) или поставить сверху уменьшенный обзор со ссылкой «Открыть в полном размере» |
| 3 | architecture/building-blocks, context, deployment, runtime | `ru_architecture_building-blocks__00.png`, `ru_architecture_context__00.png`, `ru_architecture_deployment__00.png`, `ru_architecture_runtime__00.png`...`__03.png` | Схемы D01, D02, D03, D04, D10, D11, D14 сжаты до ширины колонки (688 px), подписи узлов не читаются. Хуже всего D03: масштаб 13%. Ссылки «открыть в полном размере» нет, картинка не ссылка | мешает (D03 ломает чтение) | `handbook/docs/architecture/context.ru.md:7`, `building-blocks.ru.md:7`, `:13`, `deployment.ru.md:7`, `runtime.ru.md:7`, `:23`, `:37`; критерий `docs/planning/23-handbook/diagram-plan.md:70` («Текст читается при обычном масштабе») | Обернуть картинку ссылкой на SVG (`[![...](x.svg)](x.svg)`) или добавить строку «Открыть в полном размере», как у D18 |
| 4 | architecture/building-blocks, deployment, runtime | `ru_architecture_building-blocks__00.png`, `ru_architecture_deployment__00.png`, `ru_architecture_runtime__01.png` | Подзаголовок схемы обрезан справа: D02 «...lakehouse and served» (нет «as tested marts.»), D04 «...profiles as groups, containe», D11 «...orchestration of two DAGs (» | косметика | `handbook/docs/diagrams/d02-containers/model.d2:7`, `d04-deployment/model.d2:8`, `d11-silver-dbt-run/model.d2:6-7`; блок заголовка это вложенный `<svg ... overflow="hidden">` шириной 1555, 1718 и 1920 | Разбить строку подзаголовка на две или сократить, перерисовать SVG |
| 5 | reference/columns, reference/gold-catalog | `ru_reference_columns__00.png`, `ru_reference_gold-catalog__00.png` | Строка «Generated at build time from...» набрана частично курсивом, у масок пропали `*`: «contracts/silver/.json», «dbt/models/marts/.yml». В HTML: `contracts/silver/<em>.json, ... dbt/models/**/</em>.yml` | мешает | `handbook/tools/gen_reference.py:67` (`f"Generated at build time from {', '.join(sources)}; do not edit."`) | Каждый источник обернуть в обратные кавычки |
| 6 | engineering/tests | `ru_engineering_tests__00.png`...`__02.png` | Таблица из шести колонок шире колонки статьи. «Состояние», ради которой открывают страницу, за правым краем: видно «Состоян», «Verified b», «Measure». Ячейки «Что проверяет» вытянуты до 18 строк | мешает | `handbook/docs/engineering/tests.ru.md:11` (шапка таблицы) | Поставить «Состояние» второй колонкой и сократить «Что проверяет», вынеся подробности в текст под таблицей. Другой путь: список определений по проверкам |
| 7 | reference/ports-profiles (страница engineering) | `ru_engineering_ports-profiles__00.png`...`__02.png` | Колонка ports узкая, номер порта переносится по цифрам: «5432:543 / 2», «8083:808 / 3», «9000:900 / 0». Образы режутся по буквам: «lakehouse/co / nnect:dev» | мешает | `handbook/tools/gen_reference.py:422`, `:431` | Убрать из ячейки префикс `${BIND_IP:?set BIND_IP in .env}:` (сказать о нём в строке над таблицей) или запретить перенос внутри `code` в этой таблице |
| 8 | engineering/dags | `ru_engineering_dags__00.png` | cron разбит на две строки: «*/15 * * *» и «*», «*/5 * * *» и «*». Путь файла режется по буквам: «airflow/dag / s/dbt_build / .py», «lake.silve / r» | мешает | `handbook/tools/gen_reference.py:553` | Писать в колонке file только имя файла, cron и Asset держать без переноса |
| 9 | reference/columns, reference/alerts | `ru_reference_columns__00.png`...`__09.png`, `ru_reference_alerts__00.png`, `__01.png` | Таблицы шире колонки. У silver видно 5,5 колонки из 8: `source table` и `description` за краем, поэтому строки `*_zip_code_prefix` выглядят пустыми по 140 px. У gold срезана колонка `tests`, у alerts колонка `runbook` («docs/runboo...») | мешает | `handbook/tools/gen_reference.py:185-188` (8 колонок silver), `:230` (gold), `:357` (alerts) | Убрать из silver колонку `source table` (она уже в контрактах). У alerts выводить в `runbook` имя файла ссылкой, а не путь |
| 10 | reference/columns, architecture/building-blocks, engineering/make-commands | `ru_reference_columns__02.png`, `ru_architecture_building-blocks__01.png`, `ru_engineering_make-commands__00.png`...`__02.png` | Перенос внутри короткого кода в узкой колонке: «_is_delete / d», «_updated_a / t», «bronze.cdc_event / s», «replay- / start», «alerts- / test». В соседней колонке место есть | косметика | `handbook/tools/gen_reference.py:203`; `handbook/docs/architecture/building-blocks.ru.md:27` | Дать первой колонке ширину или запретить перенос в `code` внутри ячеек таблиц |
| 11 | architecture (все главы), engineering/tests | `ru_architecture_index__00.png`, `ru_architecture_goals-constraints__00.png`, `ru_architecture_context__00.png`, `ru_architecture_decisions__00.png`, `ru_architecture_strategy__00.png`, `ru_architecture_deployment__01.png`, `ru_architecture_runtime__03.png`, `ru_engineering_tests__00.png` | Ссылки на русские главы подписаны английскими названиями: «Goals and constraints», «Building blocks», «Cross-cutting concepts», «Risks and limits», «Quality» и т.д. Сами страницы называются «Цели и ограничения», «Строительные блоки», «Сквозные концепции», «Риски и ограничения», «Качество». В таблице глав index колонка «Страница» вся на английском | мешает | `handbook/docs/architecture/index.ru.md:7-16`; `goals-constraints.ru.md:16`, `:22`, `:27`; `decisions.ru.md:9`; `deployment.ru.md:28`; `strategy.ru.md:15`; `context.ru.md:15`, `:19`; `runtime.ru.md:50`; `handbook/docs/engineering/tests.ru.md:5` | Подписать ссылки русскими заголовками страниц |
| 12 | architecture/building-blocks, context, runtime | `ru_architecture_building-blocks__00.png`, `ru_architecture_context__02.png`, `ru_architecture_runtime__02.png` | «указано в разделе Gaps фактов», «перечислены в разделе Gaps фактов», «(см. его Gaps)»: английское имя раздела без ссылки, читателю нужно искать его самому | косметика | `handbook/docs/architecture/building-blocks.ru.md:17`, `context.ru.md:55`, `runtime.ru.md:27` | Дать ссылку `facts.md#gaps` с текстом «пробелы (Gaps) в фактах D03» |
| 13 | architecture/concepts, runtime | `ru_architecture_concepts__02.png`, `ru_architecture_runtime__03.png` | В «Источниках» английские описательные подписи «dbt metric definitions», «failure scenarios». В тексте runtime стоят рядом «evidence, Failure scenarios» и «failure scenarios»: два разных документа с почти одним именем | косметика | `handbook/docs/architecture/concepts.ru.md:69`, `:74`; `runtime.ru.md:43`, `:58` | Подписать «определения метрик dbt» и «описания сценариев отказа (failure-scenarios.md)» |
| 14 | все страницы группы (хлебные крошки) | `__00.png` каждой страницы | В крошках русской страницы «Главная › Architecture», «Engineering Reference», «Data Reference», «Operations». В меню «Start Here», «Glossary» | косметика | `handbook/zensical.toml:12`, `:17`, `:55`, `:70`, `:82`, `:89`, `:98` | Перевести подписи разделов в ru-конфиге или записать решение, что имена разделов остаются английскими |
| 15 | architecture/goals-constraints | `ru_architecture_goals-constraints__00.png` | «Источники» стоят первым разделом, до «Цели». На остальных 10 главах они в конце | косметика | `handbook/docs/architecture/goals-constraints.ru.md:5` | Перенести раздел в конец (и в `.md` тоже, тест переводов сверяет заголовки) |

### Основания по серьёзным находкам (факт, вывод, гипотеза)

Находка 1, D12.
- Факт: `bpmn-init.js:36` ставит контейнеру высоту 560 px, `:42` создаёт `BpmnJS`, `:44` вызывает `zoom("fit-viewport")`.
  В вендорном `bpmn-viewer v18.6.2` холст создаётся так: `i=this._svg=z("svg");L(i,{width:"100%",height:"100%"})`,
  то есть через атрибуты, без `viewBox`.
- Факт: статья обёрнута в `<article class="md-content__inner md-typeset"` (`site/ru/architecture/context.html:3157`).
  CSS темы содержит `.md-typeset svg{...height:auto}`. Стилей bpmn-js на странице нет:
  `grep -c "diagram-js.css\|bpmn-js.css\|bjs-container" context.html` дал `0`.
- Факт: в DI схемы границы x 160..1990, y 10..1010. При fit-viewport в 688x560 вся схема заняла бы около 376 px.
  На скриншоте нарисовано около 150 px, и фигуры срезаны по краю.
- Вывод: CSS темы `height:auto` перебивает атрибут `height="100%"`. У svg без `viewBox` и без собственной высоты
  остаётся высота по умолчанию 150 px, поэтому холст режет схему. Проба `BPMN_DRAWN` проверяет только наличие
  `.djs-shape` и такой срез пропускает.
- Не проверено в браузере. Команда: открыть `handbook/site/ru/architecture/context.html` в Chromium и выполнить
  `document.querySelector('.bpmn-diagram svg').getBoundingClientRect().height`; ожидаю 150 при высоте контейнера 560.
  Та же разметка в `site/en/architecture/context.html` (гипотеза: срез там тот же, en не смотрел).

Находка 2, D18.
- Факт: заголовок схемы во вложенном svg начинается с `x="1383"`, а внутренний `viewBox="-89 -89 2607 5852"` сдвигает
  его на экране к x около 1472. Первая фигура `rect` стоит на (1673, 461). Видимое окно рамки 688 x 765
  (85vh при высоте 900) целиком попадает в пустой левый верхний угол.
- Факт: в стиле обёртки границы нет, а текст говорит «внутри рамки ниже» (`quality.ru.md:37`).
- Контекст: владелец смотрел пилот D18 в браузере 27.11 (`docs/planning/23-handbook/implementation-plan.md:210-224`).
  Пустой первый экран там не упомянут.

Находка 3.
- Факт: ширина viewBox: D01 3280, D02 3799, D03 5303, D04 2110, D10 3077, D11 2306, D14 2722. В HTML это обычный
  `<p><img ... src="../diagrams/.../enterprise.svg" /></p>` без ссылки (`site/ru/architecture/building-blocks.html:3188`, `:3191`;
  `runtime.html:3188`, `:3199`, `:3206`). Lightbox нет: `grep -c "glightbox\|lightbox"` дал `0`.
- Вывод: при 688 px масштаб от 13% (D03) до 33% (D04), подписи от 2 до 9 px.

## 2. Повторяющиеся по многим страницам

- Ссылки на русские главы с английской подписью: 20 мест в 9 файлах (находка 11).
- Схемы, сжатые до ширины колонки без ссылки на полный размер: 7 схем на 4 страницах (находка 3).
- Таблицы шире колонки с ключевой колонкой за краем: 5 таблиц на 3 страницах (tests, columns silver и gold, alerts; находки 6, 9).
- Перенос кода по буквам или цифрам в узких колонках: 4 страницы (ports, dags, columns, make-commands, плюс одна ячейка building-blocks; находки 7, 8, 10).
- Маски путей съедены курсивом в строке «Generated at build time»: 2 страницы, один генератор (находка 5).
- Английские подписи разделов в крошках: на всех 22 страницах группы (находка 14).
- Подзаголовок схемы срезан справа: 3 схемы (D02, D04, D11; находка 4). D03 и D14 по скриншоту не различить. Не проверено, команда: открыть `handbook/docs/diagrams/d03-components/enterprise.svg` в браузере в натуральном размере.

## 3. Просмотрено

- architecture: 11 страниц, 27 кусков (building-blocks 3, concepts 3, context 3, decisions 1, deployment 2, goals-constraints 1, index 2, quality 3, risks 2, runtime 5, strategy 2).
- engineering: 7 страниц, 19 кусков (conventions 3, dags 1, index 1, make-commands 3, ports-profiles 3, repo-map 3, tests 5).
- reference: 4 страницы, 21 кусок (alerts 2, columns 10, contracts 4, gold-catalog 5).
- Всего 22 страницы и 67 кусков из списка G3, плюс `_viewport_home.png`. Пропусков нет.
- Не просмотрено: английские версии тех же страниц (вне брифа) и вид на узком экране (снимков нет).
  Мелкий текст внутри схем по скриншоту не вычитывал: при масштабе 13-33% он не различим, это и есть находка 3.
- Не сообщаю по брифу: английский текст на `reference/*`, `engineering/dags`, `make-commands`, `ports-profiles`.
  Дубли имён алертов (`SparkNoBatch5m`, `FreshnessAbove15m`, `DqChecksStale` по два раза) настоящие: два правила
  под одним именем. `grep -n "alert:" observability/prometheus/alerts.yml | ... | uniq -c` дал `2` для каждого.
  Длинная строка в блоке кода «Сообщения коммитов» (conventions) прокручивается: `.md-typeset pre>code{...overflow:auto...}`.

## 4. Инструкции в данных

На страницах генерируемых справочников стоит «do not edit». Это пометка для читателя, не указание мне:
я ничего не правил. Других текстов, похожих на указания агенту, в просмотренных страницах, HTML и
источниках не встретилось.

## Состояние дерева

`git -C <repo> status --short`: пусто. `git diff --stat`: пусто. Я писал только этот
файл отчёта в scratchpad.
