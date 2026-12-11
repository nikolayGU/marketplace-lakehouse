# G2-visual: вычитка руководств (guides) глазами, русская версия

Бриф: `/tmp/claude-1000/s/361545702791/scratchpad/pages/brief-visual.md`, группа G2
(`/tmp/claude-1000/s/361545702791/scratchpad/pages/G2.txt`). Репо `<repo>`,
ветка `study/handbook`, HEAD `46c4289`. Только чтение: репо, сайт и стенд не менялись.

Как проверено: каждый кусок PNG просмотрен (Read), каждое подозрение сверено с HTML в
`handbook/site/ru/guides/*.html` и с источником `handbook/docs/guides/*.ru.md`; номера строк ниже
сверены `grep -n`/`sed -n` перед отчётом.

## 1. Находки

| # | Страница | Кусок PNG | Что видно (факт) | Серьёзность | Источник file:line | Правка |
|---|---|---|---|---|---|---|
| 1 | rotate-secret | `ru_guides_rotate-secret__01.png` … `__05.png` | Таблица 12 секретов в 5 колонок растянута почти на 4 экрана. В узкой колонке «Кто использует» почти весь код разорван по буквам: `docker/compos` / `e.yaml:67`, `POSTGRES_PASS` / `WORD`, `LAKEKEEPE` / `R_ENCRYPT` / `ION_KEY`; номера строк тоже разорваны: `docs/evidence.md:52` / `0`, `docker/trino/etc/catalog/lak` / `e.properties:1` / `5` (`__03`). Это главная таблица руководства, прочитать её трудно. | ломает чтение | `handbook/docs/guides/rotate-secret.ru.md:38-51` (строки таблицы длиной 297-799 символов, `awk` по длине); разрывы номеров: `:44` (`docs/evidence.md:520`, `lake.properties:15`) | Оставить в таблице «Секрет / Что нужно для смены / Метка», а ссылки «Кто использует» и «Где остаётся» вынести в список под таблицей (по пункту на секрет). Вариант через CSS: см. п. 2 раздела 2. |
| 2 | 9 из 12 страниц группы (кроме index, query-gold, change-process) | напр. `ru_guides_add-alert__00.png`, `__01`…`__05`; `ru_guides_add-dag__00.png`…`__07`; `ru_guides_add-column__00.png`; `ru_guides_change-handbook__00.png`; `ru_guides_upgrade-component__00.png` | На русских страницах текст ссылок на русские же страницы и разделы английский: «Change process», «Steps», «Status», «worked example», «Checks», «What writes data and who approves», «Files in edit order», «Architecture, Status labels», «Add a dbt model, metric or gold column», «Connect and query gold», «Operations», «Quality», «Diagram catalog» и др. На тех же страницах рядом есть русские ссылки на ту же цель («Процесс изменений, Где проверять», `add-alert.ru.md:11`), а add-dbt-model, query-gold, change-process уже целиком по-русски. | мешает | 107 мест на 9 страницах (подсчёт по источнику, только цели с русской версией): `add-alert.ru.md:16,17,18,19,29,33,50,51,88,107`; `add-column.ru.md:5,18,19,20,29,59,66,68,72,92,105,140`; `add-dag.ru.md:5,14,15,16,20,21,23,27,28,32,37,39,41,42,44,46,47,59,108,128`; `add-dbt-model.ru.md:66`; `add-quality-check.ru.md:5,15,16,17,18,45,48,58,62,64,65,68,69,90,155,169`; `add-source-table.ru.md:5,15,17,18,51,60,68,142`; `change-handbook.ru.md:5,13,14,15,16,42,46,51,87,144`; `rotate-secret.ru.md:14,18,21,32,36,55,66,112,125`; `upgrade-component.ru.md:11,15,17,34,56,58,121`. HTML подтверждает тот же текст ссылок (`grep` по `site/ru/guides/*.html`: add-dag 23, add-column 17, add-quality-check 17 и т.д.). | Заменить текст ссылок на русские заголовки целей, как уже сделано в add-dbt-model.ru.md: «Процесс изменений», «Шаги», «Статус», «разобранный пример», «Проверки», «Что пишет данные и кто согласует», «Файлы в порядке правки», «Архитектура, Метки статуса», «Качество», «Эксплуатация», «Строительные блоки», «Выполнение», «Сквозные концепции», «Справочник данных, ERD», «Тесты и проверки», «Развёртывание», «Каталог схем», названия руководств по их `#`-заголовкам. Ссылки на англоязычные справочники (`reference/*`, `engineering/dags.md`, `make-commands.md`) в подсчёт не входят. |
| 3 | add-dag, change-process, rotate-secret | `ru_guides_add-dag__04.png`, `ru_guides_change-process__02.png`, `ru_guides_rotate-secret__03.png`, `ru_guides_rotate-secret__08.png` | В узких ячейках перенос режет номер строки: `Makefile:17` / `5`, `Makefile:13` / `8`, `Makefile:15` / `7` (add-dag, «Проверки»); `OPERATIONS.md:10` / `8` (change-process, «Инварианты»); `scripts/make_env.py:6` / `7` (rotate-secret, «Проверки»). Глазом читается как другой номер строки (`Makefile:17`). | мешает | `add-dag.ru.md:66-68`; `change-process.ru.md:49`; `rotate-secret.ru.md:44,77` | Убрать `file:line` из первой узкой колонки в колонку «Что доказывает» или в текст под таблицей; либо общая правка CSS (раздел 2, п. 2). |
| 4 | query-gold | `ru_guides_query-gold__06.png` | «Каждый вывод это "example output, 2026-12-02 UTC"»: английская подпись в кавычках, а сами выводы на странице подписаны «Пример вывода, 2026-12-02 UTC». Читатель ищет на странице фразу, которой нет. | мешает | `handbook/docs/guides/query-gold.ru.md:227` (подписи выводов: `:231`, `:246`, `:258`, `:270`) | «Каждый вывод подписан «Пример вывода, 2026-12-02 UTC».» |
| 5 | add-source-table | `ru_guides_add-source-table__05.png` | Подряд два раза метка: «Генератора данных … в репозитории нет: Not proven. Not proven: в replayer таблицу ещё не добавляли.» Похоже на повтор. | косметика | `add-source-table.ru.md:64` | «…нет (Not proven); в replayer таблицу ещё не добавляли.» или объединить в одну фразу. |
| 6 | change-process; guides index; 8 ссылок | `ru_guides_change-process__00.png`, `ru_guides_index__00.png` | Заголовок страницы «Процесс изменения», а в таблице руководств «G0 Процесс изменений» и в 8 ссылках «Процесс изменений…». | косметика | `change-process.ru.md:1`; `index.ru.md:11`; ссылки: `add-alert.ru.md:11`, `add-column.ru.md:13`, `add-dag.ru.md:9`, `add-dbt-model.ru.md:12,19`, `add-quality-check.ru.md:11`, `add-source-table.ru.md:11`, `query-gold.ru.md:15` | Одно название: «Процесс изменений» в `# …` страницы (оно же попадёт в меню). |
| 7 | add-dbt-model | `ru_guides_add-dbt-model__02.png` | Текст ссылки «Что пишет данные и кто одобряет», а заголовок раздела, куда она ведёт, «Что пишет данные и кто согласует». | косметика | `add-dbt-model.ru.md:43`; заголовок `:60` | «…и кто согласует». |
| 8 | add-column | `ru_guides_add-column__05.png` | В шаге 10 руководство названо «Модель dbt, метрика или колонка gold», в остальных местах той же страницы «Add a dbt model, metric or gold column», а настоящий заголовок «Добавить модель dbt, метрику или колонку gold». Три имени одного руководства. | косметика | `add-column.ru.md:70` | Ссылка с заголовком цели: «[Добавить модель dbt, метрику или колонку gold](add-dbt-model.md#steps)». |
| 9 | add-alert, add-quality-check, change-process, query-gold | `ru_guides_add-alert__00.png`, `ru_guides_add-quality-check__04.png`, `ru_guides_change-process__01.png`, `ru_guides_query-gold__05.png`, `__06.png` | Английские цитаты в прямых кавычках `"…"`, а на тех же страницах и в соседних цитаты из файлов в «ёлочках» (`rotate-secret` «never change it afterwards», `query-gold` «kept for canceled GMV…», `upgrade-component` «pip stops the build…»). В change-process вторая цитата обрывается на коде: `"Changing one is a contract change: record it in DECISIONS.md "`. | косметика | `add-alert.ru.md:7`; `add-quality-check.ru.md:92`; `change-process.ru.md:34` (2 цитаты); `query-gold.ru.md:223,227` | Привести к «ёлочкам»; в change-process: «Changing one is a contract change: record it in `DECISIONS.md`». |
| 10 | add-dbt-model, query-gold | `ru_guides_add-dbt-model__03.png`, `__05.png`; `ru_guides_query-gold__07.png` | «Шаги 2 до 4, 6, 7 и 11», «Шаги 2 до 7», «Шаги 2 до 5»: калька с «steps 2 to 7». На других страницах группы «шаги с 2 по 7». | косметика | `add-dbt-model.ru.md:62,110`; `query-gold.ru.md:291` | «Шаги со 2 по 4…», «Шаги со 2 по 7», «Шаги со 2 по 5». |
| 11 | guides index | `ru_guides_index__00.png` | «запускались только запросы только для чтения»: два «только» подряд. | косметика | `handbook/docs/guides/index.ru.md:5` | «запускались лишь запросы только для чтения». |
| 12 | query-gold | `ru_guides_query-gold__01.png`, `__03.png` | Длинные строки в блоках кода видны до края колонки, хвост скрыт за прокруткой, а кнопки копирования перекрывают конец видимой строки. В шаге 1 не видно `--catalog lake_ro --schema gold`, в запросе свежести не видна вторая половина `select` (вторая колонка результата). Прокрутка есть (`.md-typeset pre>code{…overflow:auto}` в `site/ru/assets/stylesheets/modern/main.e2cf241e.min.css`), так что это не обрыв. | косметика | `query-gold.ru.md:43` (118 символов), `:150` (138), также `:51`, `:68`, `:77`, `:110-111` | Переносить: shell через ` \` по строкам, SQL по строке на подзапрос или колонку. |
| 13 | add-alert | `ru_guides_add-alert__02.png` | В шаге 8 место для правки числа указано как `ARCHITECTURE.md:54` (`EX`); `EX` это id узла mermaid, читателю он ничего не говорит, хотя на той же строке есть число `16 alert rules`. | косметика | `add-alert.ru.md:49` (строка `ARCHITECTURE.md:54`: `EX["Connect JMX, …"] --> PR["Prometheus<br/>16 alert rules"]`) | Якорь `16 alert rules`, как у соседних мест. |
| 14 | add-source-table | `ru_guides_add-source-table__03.png` | «…замените свою записью, прочитанной из топика»: пропущено существительное, фраза спотыкается (в EN «replace yours with a record»). | косметика | `add-source-table.ru.md:56` | «…замените свою фикстуру записью, прочитанной из топика». |

Вывод (не факт): причина разрывов по буквам в пп. 1, 3 и в разделе 2, п. 2 это правило темы
`.md-typeset code{…word-break:break-word}` вместе с `table:not([class]){display:inline-block;max-width:100%;overflow:auto}`
(команда: `grep -o -E '[^}]{0,160}word-break:[^;}]*' handbook/site/ru/assets/stylesheets/modern/main.e2cf241e.min.css`).
Своего CSS у справочника нет (`grep -n -i extra_css handbook/zensical.toml handbook/zensical.en.toml`: пусто,
`handbook/docs/assets/css/` пуст). Гипотеза, не проверено: правило вида
`.md-typeset td code{word-break:normal}` (тема так делает для `.doc-contents td code`) уберёт
разрывы, а широкие таблицы станут прокручиваться по горизонтали; проверка: `./build.sh` на копии и
скриншот тех же кусков.

## 2. Повторяющиеся по многим страницам

1. Английский текст ссылок на русские страницы и разделы: 107 мест на 9 страницах (см. п. 2 находок).
2. Узкие колонки таблиц с переносом кода по буквам (`tests/unit/test_reconc` / `ile_shell.py`,
   `docker/minio/Dock` / `erfile`, `uv run` / `pytest` / `tests/unit/t` / `est_dags.py`): 22 таблицы на
   11 страницах. Это «Проверки» и «Разобранный пример» почти везде, «Инварианты» в change-process,
   таблица секретов в rotate-secret. Заголовки в источнике: `add-alert.ru.md:55,80`,
   `add-column.ru.md:76,115`, `add-dag.ru.md:63,94`, `add-dbt-model.ru.md:50,82`,
   `add-quality-check.ru.md:112,130,147`, `add-source-table.ru.md:72`, `change-handbook.ru.md:75,103`,
   `change-process.ru.md:46,56,100`, `query-gold.ru.md:191,217`, `rotate-secret.ru.md:38,70`,
   `upgrade-component.ru.md:69`. Серьёзность: косметика, кроме пп. 1 и 3 находок.
3. Метка `Not proven` то кодом, то обычным текстом на одной странице: на всех 11 руководствах
   (например `rotate-secret.ru.md`: 2 кодом, 27 текстом; `query-gold.ru.md`: 7 и 4; подсчёт
   `grep -o`). Косметика.

## 3. Просмотрено

- Просмотрены все 86 кусков группы G2 (12 страниц): add-alert 6, add-column 9, add-dag 8,
  add-dbt-model 6, add-quality-check 7, add-source-table 9, change-handbook 6, change-process 7,
  index 1, query-gold 8, rotate-secret 12, upgrade-component 7; плюс общий
  `_viewport_home.png`.
- Не просмотрено: английская версия страниц (не входит в G2); мобильная ширина и тёмная тема
  (скриншотов нет).
- Отдельно проверено, дефектом не считаю: якоря `#steps`, `#status` и др. на русских страницах
  совпадают с id заголовков (`grep '<h2 id=' site/ru/guides/add-alert.html`), ссылки рабочие. Буквы
  видов A, B, C в add-quality-check латинские во всех 45 местах (проверка `ord()` по
  `add-quality-check.ru.md`). Крупный моноширинный шрифт в `ru_guides_change-handbook__05.png` даёт
  масштаб короткого куска, HTML списка обычный. Сырого Markdown (`|`, `**`, `[..](..)`, `{ #id }`,
  `!!!`), пустых схем, «TODO» и заголовков без текста в кусках группы не видно.

## 4. Инструкции в данных

Нет. На страницах есть повелительные шаги для читателя («Запустите…», «Поставьте DAG на паузу…»),
это содержание руководств, агенту они не адресованы и не выполнялись.

## Состояние дерева

`git status --short`: пусто. `git diff --stat`: пусто (HEAD `46c4289`).
