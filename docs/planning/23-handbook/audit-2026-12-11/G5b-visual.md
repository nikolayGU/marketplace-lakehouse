# G5b: просмотр страниц глазами (схемы D12-D21, прототипы, каталог схем, лицензии иконок)

Аудит `auditor`, 11.12.2026, ветка `study/handbook`, только чтение. Бриф:
`/tmp/claude-1000/s/361545702791/scratchpad/pages/brief-visual.md`, список: `pages/G5b.txt`.
Пути источников ниже от `handbook/docs/`, если не сказано иное. Строки сверены перед записью.

Решения, которые не считаю дефектом: `facts.md` схем, `_icons/LICENSES.md` и `prototypes/**`
одноязычные английские (`handbook/languages.toml:8-9`, `:27-28`; `P05-translations.md:23`);
подписи на схемах по-английски (`docs/planning/23-handbook/diagram-plan.md:78`). Длинные строки в
блоках кода (D12 `facts.md:84`, D13 `facts.md:40`, `:88`) обрезаны только на снимке: у
`pre>code` в теме `overflow:auto` (`handbook/site/ru/assets/stylesheets/modern/main.e2cf241e.min.css`),
прокрутка есть.

## 1. Находки

| # | Страница | Кусок PNG | Что видно | Серьёзность | Источник file:line | Правка |
|---|---|---|---|---|---|---|
| 1 | `ru/diagrams/prototypes/arch-container/facts.html` | `..._arch-container_facts__03.png`, `__04`, `__05` | После строки «grafana to trino» в таблице «Edge labels» открывается вложенная таблица: следующие 5 строк рёбер рисуются внутри третьей колонки, а за ними внутрь той же ячейки уезжает весь остаток страницы (Gaps, Layout, Render и даже подвал «Made with Zensical»), сдвинутый вправо на ~250 px и обрезанный по правому краю | ломает чтение | `diagrams/prototypes/arch-container/facts.md:57`: `"panel queries name lake_ro.gold.<table>"` вне обратных кавычек; в HTML сырой `<table>`: `grep -o '<table' ...facts.html` 4, `</table>` 3 | Взять в код: `` `lake_ro.gold.<table>` `` или `&lt;table&gt;` |
| 2 | то же | `__01.png` (строка exporters) | Цитата читается как `"-javaagent:=9404"`: `<jar>` съеден браузером как неизвестный тег | мешает | `diagrams/prototypes/arch-container/facts.md:33` `"-javaagent:<jar>=9404"` | `` `-javaagent:<jar>=9404` `` |
| 3 | `ru/diagrams/d19-cdc-event/facts.html` | `ru_diagrams_d19-cdc-event_facts__01.png` (строка dashed arrow) | Цитата «Debezium publishes heartbeats to .»: имя топика пропало | мешает | `diagrams/d19-cdc-event/facts.md:28` `<heartbeat.topics.prefix>.<topic.prefix>` вне кода; в HTML сырые теги (`grep -o 'publishes heartbeats to [^;]*'` даёт `<heartbeat.topics.prefix>.<topic.prefix>`) | Взять в обратные кавычки |
| 4 | `ru/diagrams/prototypes/data-flow-lineage/facts.html` | `..._data-flow-lineage_facts__00.png` (строка Topic names) | Сырой Markdown: «`Kafka` oltp.shop.*``.»: пара обратных кавычек видна как текст, `oltp.shop.*` не в коде | косметика | `diagrams/prototypes/data-flow-lineage/facts.md:15` `` `Kafka `oltp.shop.*`` `` ; HTML: `<code>Kafka</code>oltp.shop.*``` | `` ``Kafka `oltp.shop.*` `` `` или `` `Kafka oltp.shop.*` `` |
| 5 | `ru/diagrams/prototypes/cdc-sequence/facts.html` | `..._cdc-sequence_facts__00.png` (строка make verify) | В цитате кода видны экранирующие обратные слэши: `reconcile \|\| fail ...`; в строке 42 той же страницы `||` без слэшей отображается верно | косметика | `diagrams/prototypes/cdc-sequence/facts.md:17` | Писать `` `reconcile || fail ...` `` без `\`, как в `:42` |
| 6 | `ru/diagrams/d13-order-states/facts.html` | `ru_diagrams_d13-order-states_facts__00.png` | Mermaid-схема ужата до ширины колонки: подписи состояний и рёбер («INSERT into shop.orders», «19 815 orders», текст заметки) около 6-7 px, на глаз на пределе чтения | мешает | `diagrams/d13-order-states/facts.md:7-27` (`direction LR`, заметка справа); тот же блок `architecture/context.ru.md:31` | Направление `TB` или заметку короче; либо рамка с прокруткой в натуральном размере, как у D18 (`architecture/quality.ru.md:39`) |
| 7 | `ru/diagrams/_icons/LICENSES.html` | `ru_diagrams__icons_LICENSES__00.png`, `__01.png` | Таблица из 8 колонок шире колонки статьи: видны 3 колонки, «Source and version» обрезана справа, хэши sha256 и правила марки за краем; имена файлов переносятся по буквам («apachekaf/ka.png»), строки по 200-250 px высотой почти пустые | мешает | `diagrams/_icons/LICENSES.md:17-25` (64-символьные хэши в коде, ссылки по 130-144 символа) | Разбить на две таблицы (файл, сайт, источник; хэши и лицензии) или хэши сократить в тексте и дать полностью списком под таблицей |
| 8 | `ru/diagrams/d20-offsets-checkpoint/facts.html` | `..._d20-offsets-checkpoint_facts__00.png`, `__01`, `__02` | Таблица «Nodes» шире колонки: правой рамки нет, код в «Evidence» обрезан у края («kafka-consumer-groups.sh --», «... :236-») | мешает | `diagrams/d20-offsets-checkpoint/facts.md:7-28`; неразрывные строки: `:20` `s3a://lakehouse/checkpoints/bronze_cdc_ingest` в первой колонке, `:14` `retention.ms=86400000,retention.bytes=2147483648` | Путь s3a в первой колонке взять в код или сократить; длинный код разбить |
| 9 | `ru/diagrams/d21-iceberg-table/facts.html` | `..._d21-iceberg-table_facts__01.png`, `__02.png` | Таблица «Files in MinIO» шире колонки: правой рамки нет, `write.metadata.delete-after-`, `DECISIONS.md:154` уходят за край | мешает | `diagrams/d21-iceberg-table/facts.md:21-35`; `:25` `table location s3a://lakehouse/warehouse/silver/orders` текстом в первой колонке | Как в 8 |
| 10 | `ru/diagrams/index.html` | `ru_diagrams_index__02.png` | Заголовок раздела по-английски «Sources» на русской странице; переведённые страницы пишут «Источники» (`architecture/context.ru.md:57`) | косметика | `diagrams/index.md:50` | `## Источники { #sources }` |
| 11 | то же | `ru_diagrams_index__01.png`, `__02.png` | Тексты ссылок по-английски, хотя у страниц есть русские заголовки: «Context and scope», «Building blocks», «Runtime», «Quality», «Deployment», «Business metrics», «Operations» | косметика | `diagrams/index.md:37-45`; русские заголовки: `architecture/context.ru.md:1` «Контекст и границы», `building-blocks.ru.md:1` «Строительные блоки», `runtime.ru.md:1` «Выполнение», `quality.ru.md:1` «Качество», `deployment.ru.md:1` «Развёртывание», `data/metrics.ru.md:1` «Бизнес-метрики», `operations/index.ru.md:1` «Эксплуатация» | Подставить русские заголовки |
| 12 | то же | `ru_diagrams_index__01.png` | «Где схемы используются» неполон: из уроков перечислены только 3-7; нет урока 1 (D02, D05), 2 (D12), 5 (D03), 7 (D10, D11), 8 (D18), 9 (D06, D11), 10 (D14) | мешает | `diagrams/index.md:46-48`; факт: `grep -o "diagrams/d[0-9][0-9]-[a-z-]*" learn/*.md` | Дополнить список или назвать его «главы архитектуры и уроки CDC» |
| 13 | то же | `ru_diagrams_index__01.png` (строка D13) | У D13 в каталоге нет ссылки на место, где схема нарисована («Mermaid в тексте страницы», но какой страницы, не сказано) | косметика | `diagrams/index.md:23` | Ссылка на `../architecture/context.md#order-states-d13` |
| 14 | то же | `ru_diagrams_index__00.png`, `__01.png` | Колонка «Исходник» узкая: путь в коде рвётся на 2-3 строки, `/` уходит на отдельную строку («d02-containers» / «/») | косметика | `diagrams/index.md:11-31` | Писать `d02` вместо `d02-containers/` или поднять ширину колонки |
| 15 | D19, `diagrams/d19-cdc-event/enterprise.svg` (открывается из каталога; на сайте в `learn/03-cdc.md:26`) | вне снимков страниц: `.cache/media/d19-cdc-event-enterprise.png`, кроп `g5b-tiles/d19_crop_kafka.png` | Стрелка «value» проходит через заголовок группы «Kafka record, topic oltp.shop.o│rders» | косметика | `diagrams/d19-cdc-event/model.d2:27` (метка группы), `:45` (`dbz -> rec.val: "value"`); в SVG ребро `L 885 1354` пересекает текст с центром `x=752.5 y=1337` | Сдвинуть метку группы (`label.near: top-left`) или завести ребро сбоку |
| 16 | D21, `diagrams/d21-iceberg-table/enterprise.svg` (на сайте `learn/06-iceberg.md:19`, `learn/07-silver.md:34`) | кроп `g5b-tiles/d21_crop_minio.png` | Пунктир «pointer: metadata-location» перечёркивает две подписи: «MinIO: bucket lake│house…» и «table location s3a://la│kehouse/…» | косметика | `diagrams/d21-iceberg-table/model.d2:21`, `:23`, `:49`; в SVG ребро `M 579.4 553 L 579.4 820` через тексты `y=748` и `y=799` с центром `x=633.5` | `label.near: top-left` у `minio` и `minio.loc` |
| 17 | D12, `diagrams/d12-order-process/order-process.svg` | рендер в scratchpad `g5b-tiles/d12_full.png` | На схеме есть название и назначение (аннотация сверху), нет уровня и нет легенды; уровень есть только в тексте страницы (`architecture/context.ru.md:27`) и в facts | мешает (критерий 2.10) | `diagrams/d12-order-process/build_bpmn.py:237` (текст аннотации без «Level»); `grep -c Level order-process.svg` даёт 0. Известно: Б-5, `docs/planning/23-handbook/acceptance-report.md:159` | Дописать в аннотацию «Level: business process, one order, four participants» |
| 18 | D13 (Mermaid) | `ru_diagrams_d13-order-states_facts__00.png` | На самой схеме нет названия, уровня и легенды; в разделе D13 страницы `context` нет строки «Уровень» (у D12 есть) | мешает (критерий 2.10) | `diagrams/d13-order-states/facts.md:7-27` (нет `title`); `architecture/context.ru.md:29-56` (`grep -n Уровень` находит только `:27`, это D12) | `---\ntitle: ...\n---` в блоке Mermaid и строка «Уровень: состояния одного заказа» на странице |

## Схемы по критерию 2.10 (название, назначение, уровень, легенда; подписи, наложения)

Смотрел PNG сборки `handbook/.cache/media/<id>-enterprise.png` (тот же `enterprise.d2`, без
оверлеев иконок и ссылок; совпадение раскладки с SVG проверил по координатам в SVG для D19, D21)
целиком и кусками в натуральном размере SVG (`g5b-tools/tile.py`, масштаб 0.5), D12 отрисовал
из SVG Chromium-ом в scratchpad.

| Схема | Название | Назначение | Уровень | Легенда | Наложения текста |
|---|---|---|---|---|---|
| D12 | да | да | нет (находка 17) | нет (BPMN 2.0) | не нашёл |
| D13 | нет на схеме (находка 18) | в тексте страницы | нет | нет | нет; мелкий шрифт (находка 6) |
| D14 | да | да | «Level: operations» | да, 7 плашек и стрелка | не нашёл |
| D18 | да | да | «level: operations» | да | не нашёл (смотрел PNG без логотипов; SVG сайта с логотипами не смотрел) |
| D19 | да | да | «Level: data flow, one change» | да (Б-5 по легенде D19 закрыт) | находка 15 |
| D20 | да | да | «Level: state and positions…» | да | не нашёл |
| D21 | да | да | «Level: table internals…» | да | находка 16 |

Косметика без отдельной строки: рамка легенды D19 и D20 намного больше содержимого (пустая
нижняя половина у D19), на чтение не влияет.

## 2. Повторяющиеся по многим страницам

- Схемы D14, D18, D19, D20, D21 вставлены на страницы уроков и архитектуры обычной картинкой
  `![...](enterprise.svg)` без ссылки и сжимаются до ширины колонки ~690 px при ширине SVG
  1993-3891 px: текст узлов 3-6 px, не читается (правило `diagram-plan.md:70` «Текст читается при
  обычном масштабе»; D18 на `architecture/quality.ru.md:39` уже в рамке с прокруткой). 8 мест:
  `learn/03-cdc.md:26` (D19), `learn/04-kafka.md:25` и `learn/05-spark-bronze.md:25` (D20),
  `learn/06-iceberg.md:19` и `learn/07-silver.md:34` (D21), `learn/08-checks.md:26` (D18),
  `learn/10-failure.md:28` и `architecture/runtime.ru.md:37` (D14). Глазами проверено одно место:
  `ru_learn_04-kafka__00.png`, схема D20 нечитаема; остальные по HTML (`<img ... src=...enterprise.svg />`
  без `<a>`, нет glightbox) и ширине `viewBox`. Страницы чужих групп, серьёзность «ломает чтение
  схемы». Правка: рамка `object` в натуральном размере, как у D18, или хотя бы ссылка «Открыть в
  полном размере» под каждой картинкой.
- Сырой `<...>` вне кода в `facts.md` съедается браузером: 6 мест в 3 файлах (`prototypes/arch-container/facts.md:33`,
  `:57`; `d19-cdc-event/facts.md:28` два тега; `d02-containers/facts.md:32`, `:56`, чужая группа, там
  тот же вложенный `<table>`: `site/ru/diagrams/d02-containers/facts.html` 4 открытия, 3 закрытия).
  Сборка этого не ловит.
- `\|` в коде внутри ячейки таблицы виден со слэшами: 3 места (`prototypes/cdc-sequence/facts.md:17`,
  `d10-cdc-sequence/facts.md:17`, `d11-silver-dbt-run/facts.md:11`; по HTML `grep -c -F '\|'` даёт 1 в каждом).
- Узкие колонки `file:line` в таблицах facts с переносом путей по буквам («oltp/migrations/00» /
  «1_schema.sql:43-» / «47»): почти все таблицы facts в группе (D13, D14, D18, arch-container,
  data-flow-lineage, erd-silver), около 10 таблиц; косметика.
- Заголовок «## Sources» по-английски на русских страницах: 7 мест (`start/index.md:10`,
  `start/what-is-this.md:53`, `start/first-run.md:77`, `start/architecture-in-5-minutes.md:55`,
  `start/glossary.md:113`, `learn/index.md`, `diagrams/index.md:50`); переводы `.ru.md` пишут
  «Источники». Кроме `diagrams/index.md` глазами не смотрел, только `grep`.

## 3. Просмотрено

- Все 14 страниц группы, 57 кусков из 57: `_icons/LICENSES` 2, D12 6, D13 3, D14 4, D18 5, D19 3,
  D20 4, D21 3, `diagrams/index` 3, прототипы arch-container 6, cdc-sequence 4, data-flow-lineage 6,
  erd-silver 3, order-process-bpmn 5. Плюс `_viewport_home.png`.
- Схемы D12, D14, D18, D19, D20, D21 целиком и кусками (см. раздел 2.10); D13 на снимке страницы.
- Вне группы для проверки читаемости схем: `ru_architecture_context__00.png`, `__01.png`,
  `ru_learn_04-kafka__00.png`, `ru_architecture_runtime__01.png`.
- Не просмотрено: картинки прототипов (`prototypes/*/*.png`, `*.svg`): они на странице
  `prototypes.html`, не в моей группе; SVG D18 с логотипами и ссылками (оверлеи `icons.d2`,
  `links.d2`) в браузере. Команда для проверки: открыть `handbook/site/ru/architecture/quality.html`.
- Гипотеза, не проверено: на `ru_architecture_context__01.png` под видом bpmn-js D12 около 400 px
  пустого места; возможно, снимок сделан до конца отрисовки вьюера. Проверка: открыть
  `handbook/site/ru/architecture/context.html` и прокрутить к «Процесс заказа (D12)».
- Инструменты: `tile.py`, `crop.py`, `shot_svg.py` в `/tmp/claude-1000/s/361545702791/scratchpad/g5b-tools/`,
  результаты в `/tmp/claude-1000/s/361545702791/scratchpad/g5b-tiles/`. Репозиторий не менялся.

## 4. Инструкции в данных

Не нашёл. Цитаты из runbook в D14 («Ask the owner…», «Never drop the replication slot…») это
содержимое страницы, а не указания мне; не исполнялись.

## Состояние дерева

`git status --short`: пусто. `git diff --stat`: пусто.
