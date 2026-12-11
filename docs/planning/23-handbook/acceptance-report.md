# Отчёт приёмки справочника (пакет 23, P06)

04.12.2026, ветка `study/handbook`, код и страницы приёмки в коммите `7f52c64`. Пакет исполнен
по рутине сессии (журнал «ок» HANDOFF, 04.12): P03-P06 подряд, без стопа, ответ на В-1: «нет».
Критерии: `acceptance-criteria.md`, пункты 2.1-2.27. Судьи: три свежих `auditor`. Первый проверил
19 пунктов и упёрся в лимит ходов. Два следующих проверили по выборке оставшиеся 8: один 2.20,
2.21 и 2.24, другой 2.7, 2.8, 2.14, 2.19 и 2.23. Оркестратор повторил 2.15, 2.17 и 2.27.

Итог: выполнено 19, не выполнено 4 (2.3, 2.8, 2.14, 2.16), ждут владельца 4 (2.7, 2.10, 2.13,
2.27). По невыполненным правки предложены ниже. Кругов исправлений по регламенту было два
(страницы и код), третий без слова владельца не начат. Повторная приёмка после P09:
«Дополнение 11.12.2026» в конце файла.

## Проверки дерева

```text
cd handbook && ./build.sh --check -> 535 passed, build ok (check, 17 s)
  lychee --offline, ru и en: 13868 Total, 13424 OK, 0 Errors, 444 Excluded; typos: код 0
make check -> 2245 passed, 149 skipped
make verify-fast -> verify ok (дерево 38f87c5, закоммичено как 7f52c64)
reviewer, предмет «код» (browser_check.py, test_browser_check.py, test_site_configs.py):
  «вернуть» (2 высоких, 4 средних, 4 низких) -> круг 1 -> «принять с замечаниями» (1 средняя,
  2 низких) -> круг 2 -> «принять», дерево 38f87c5; каждое замечание ревьюер проверил мутацией
```

## Критерии

| # | Статус | Проверка (команда -> вывод, 04.12 UTC) | Замечание |
|---|---|---|---|
| 2.1 | выполнен | чистый клон `b52b3c7`, пустой `HANDBOOK_CACHE`, `./build.sh` -> `fetch: ok (5 new)`, `build ok (build, 124 s)` | клон до `7f52c64`; между ними скрипты сборки не менялись (`git diff b52b3c7 7f52c64 --stat -- handbook/build.sh handbook/tools`: только новый `browser_check.py`); стенд работал, но сборка его не вызывает (в `build.sh` и `tools/` нет docker) |
| 2.2 | выполнен | `git diff main -- pyproject.toml uv.lock \| wc -l` -> `0`; `docker ps` до и после чистой сборки: те же 19 контейнеров; `docker ps -a --filter status=exited`: новых нет | |
| 2.3 | не выполнен | `browser_check.py`: Mermaid и BPMN `ok` в обоих режимах, поиск `ok` по http без внешних хостов (`10 hits for 'kafka'`), с диска `fail offline-search [file] ... search.js did not load on file://, the build does not emit it` | с диска поиск не работает и при сети; решение владельца, ниже Р-1 |
| 2.4 | выполнен | lychee без сети по `site/ru` и `site/en`: 0 Errors; `links inside SVG` прошёл; тест гигиены в `make check` | исключения `lychee.toml:11-23` точечные |
| 2.5 | выполнен | `typos --config _typos.toml docs tools` -> код 0; аудитор: `typos --no-ignore` по `.cache/stage/{ru,en}` без зеркал и приложений -> 0 | генерируемые страницы в `--check` на опечатки не смотрятся (бэклог Б-7) |
| 2.6 | выполнен | `git ls-files handbook/docs/reference handbook/docs/engineering \| xargs wc -l`: 8 заглушек по 3 строки; `gen_reference.py:642-649` пишет страницы; 33 теста генератора | |
| 2.7 | ждёт владельца | выборка 11 страниц arc42, `operations/index`, `engineering/tests`, `data/metrics`, руководства `add-alert`, `query-gold`: факты даны ссылками, кроме `architecture/risks.md:15-27`, где список повторяет `docs/evidence.md:867-881` | копия задумана планом (`documentation-architecture.md:43`); владелец решает, оставить ли её (Р-5) |
| 2.8 | не выполнен | arc42: метки на 8 из 11 страниц; уроки: `rg -c 'Implemented\|Verified\|Measured\|Not proven' handbook/docs/learn` -> 0 совпадений | шаблон уроков P03 меток не требовал; решение владельца (Р-3) |
| 2.9 | выполнен | P1 по `diagram-plan.md:32-43` (D01, D02, D04, D05, D06, D08, D09, D10, D12): у каждой исходник, SVG, `facts.md`, строка в `diagrams/index.md` | |
| 2.10 | ждёт владельца | уровень в заголовках схем, легенда у 15 из 17, логотипы только в D18 | нет легенды у D19 и уровня у D12 (Б-5); владельцу посмотреть схемы из `diagrams/index.md` |
| 2.11 | выполнен | 10 уроков, у глубоких (3, 4, 5, 6, 7, 10) три дополнительных раздела; `test_lessons.py:694` в 535 passed | ждёт чтения владельцем (так в самом критерии) |
| 2.12 | выполнен | все 14 терминов `documentation-audit.md`, раздел 5, есть в `start/glossary.md` | опечатку `glossary.md:3` («месте ;») исправил оркестратор после аудита |
| 2.13 | ждёт владельца | путь по файлам 2 клика: `index.md:17` -> `roles/analyst.md` -> `data/lineage.md`, шаг 1 «`price` in `shop.order_items`» | нужна ручная проба владельца |
| 2.14 | не выполнен | без вывода и без ссылки на evidence: `start/first-run.md:17`, `:55`, `:58`, `:68`; `architecture/quality.md:12`; `learn/05-spark-bronze.md:145`; `learn/08-checks.md:16` | у пяти из семи мест запись в `docs/evidence.md` есть, нужна ссылка (Р-4) |
| 2.15 | выполнен | `git ls-remote --heads origin` -> только `refs/heads/main`; `git branch -vv`: `study/handbook` без upstream; `git merge-base --is-ancestor study/handbook main` -> не слита | |
| 2.16 | не выполнен | языки по разделу 8 верны (доля кириллицы по страницам); имён владельца нет, кроме строки Copyright зеркала `LICENSE`; агенты: подпись «for agents» на D02 (`d02-containers/model.d2:38`, цитата `docker/compose.yaml:824`), ссылки на `AGENTS.md` в `facts.md` прототипов (`erd-silver/facts.md:21`, `:42`, `cdc-sequence/facts.md:42`) | правка требует перерисовать SVG (Р-2) |
| 2.17 | выполнен | `rg -n -i 'exactly[- ]once' handbook -g '!site/**' -g '!.cache/**'`: 27 мест, каждое отрицает сквозной exactly-once или пересказывает документацию с условиями; хвосты `learn/04-kafka.md:73`, `:95` дочитал оркестратор | |
| 2.18 | выполнен | `test_guides.py` в 535 passed | по тесту; аудиты P02 не повторялись |
| 2.19 | выполнен | все 27 коммитов разделов «Worked example» G2-G7 существуют (`git show --stat`), списки файлов совпадают; шаги без образца помечены Not proven | `add-dag.md:92` «28, 23 and 54 new lines» против `--numstat` 28/0, 22/1, 53/1 (Б-12) |
| 2.20 | выполнен | четыре пробы (G4 `sellers_count`, G5, G6, G7) назвали каждый файл и каждую проверку эталона (`P06-acceptance.md:46-57`); пробелы аудита проб (находки 2-9, 11-13) закрыты в `7f52c64` на обоих языках | первая проба G4 недействительна (колонка уже была в модели), повторена |
| 2.21 | выполнен | шесть ролей проходят; кратчайшие пути по снимку не длиннее 3 переходов (максимум 3, `fct_orders.yaml`); ответы сверены с кодом | после первого прохода аналитик (в. 3) и бизнес-аналитик (в. 1, 2) не проходили из-за текста страниц; два круга правок, повторы прошли за 2 перехода (вопрос 3 аналитика на ru и en) |
| 2.22 | выполнен | `test_lessons.py:455`, `test_guides.py` (`LEVEL_LINE`) в 535 passed | по тесту |
| 2.23 | выполнен | 71 ссылка на документацию в уроках, версии в путях: Kafka 4.3.1 и Connect 4.2.0, Debezium 3.5, Spark 3.5.9, Iceberg 1.11.0, как в `compose.yaml:87`, `streaming/Dockerfile:1,15`; открыто 6 страниц, якоря на месте | все ссылки открывали в P03 пять `auditor` (`P03-lessons.md`, «Итог») |
| 2.24 | выполнен | 19:47:50-19:47:57 UTC: `docker compose --env-file .env -f docker/compose.yaml exec -T trino trino --user superset --catalog lake_ro --schema gold --execute "<select>"`, четыре запроса G1, код 0, вывод совпал со страницей построчно | только чтение |
| 2.25 | выполнен | `grep -c '^## ' .cache/stage/en/reference/gold-catalog.md` -> 9 (Summary и 8 моделей); заглушка 3 строки в `wc -l` | |
| 2.26 | выполнен | `rg -c -i '(agent\|claude\|агент)' handbook/docs/guides` -> 0; тест `FORBIDDEN` (`test_guides.py:73`) на каждом руководстве | |
| 2.27 | ждёт владельца | наборы HTML `site/ru` и `site/en` совпадают (116 страниц, `diff` пуст); переключатель 5 из 5 `ok` в обоих режимах; тест пары в 535 passed | проба владельца в браузере |

## Сценарии ролей и пробы руководств

| Роль | Вопросов | Итог | Самый длинный путь |
|---|---|---|---|
| Ученик | 4 | проходит | 2 |
| Аналитик данных и BI | 5 | проходит после двух кругов правок | 3 |
| Инженер данных | 4 | проходит | 2 |
| Platform и DevOps | 4 | проходит | 2 |
| Бизнес- и системный аналитик | 3 | проходит после круга 1 | 2 |
| Новичок | 3 | проходит | 2 |

Читатели (`scout`) читали только Markdown собранного сайта и начинали с главной, код репо им был
закрыт. Ответы сверял `auditor` по коду, пути считал скриптом по ссылкам. Пробы G4-G7: все файлы
эталона названы. Найденные пробелы руководств (повторный импорт bundle Superset, вход
`int_orders_enriched`, `EXPECTED_METRICS`, новый DAG обслуживания и Spark-сторона, ряд «за
окно» и `severity`, порог `dq_checks`, runbook новой задачи, команда ручного запуска) вписаны в
руководства; шаги без образца помечены Not proven.

## Проверка в браузере

`uv run --offline --no-project --with playwright==1.48.0 python handbook/tools/browser_check.py handbook/site`,
04.12 19:32 UTC, код 1:

```text
ok click-d18 [file] ru/architecture/quality.html ../../repo/docs/failure-scenarios.html opened in the top window
ok click-d18 [http] (то же)
ok lang-switch [file|http] ru/architecture/index.html, en/guides/index.html, ru/learn/index.html,
   ru/start/glossary.html#offset, en/data/index.html: same page
ok network dbt-docs ru|en [file|http] 98 .menu-node, 1 requests, none external
ok network lineage-colibri ru|en [file|http] 1 .react-flow__node, 1 requests, none external
ok offline-mermaid, offline-bpmn [file|http]; ok offline-search [http] 10 hits for 'kafka'
fail offline-search [file] ru/index.html: ... search.js did not load on file://, the build does not emit it
browser_check: 25 ok, 1 fail, 0 skip
```

Внешние запросы обрываются в браузере, число запрошенных внешних хостов в каждой строке 0. Это
строже отключённой сети: видна сама попытка запроса.

## Что не доказано

- Поиск с диска (2.3): не работает. С плагином `offline` в отдельном клоне `search.js`
  появляется (1,4 MB), но плагин вставляет в каждую страницу
  `<script src="https://unpkg.com/iframe-worker/shim">`. Без сети поиск с диска снова не находит
  ничего. Работает ли он с плагином при открытой сети, не проверено.
- Новые тексты руководств G4-G7 свежий читатель не проверял: пробы шли по тексту до правок.
- 2.7, 2.8, 2.14 проверены по выборке: 14 страниц из 62 своих; уроки 01-04, 06, 07, 09 на 2.8 и
  2.14 не читались.
- Живой просмотр человеком: схемы, переключатель, путь GMV, поиск при выключенной сети.

## Что ждёт владельца

Решения (каждое меняет страницы или сборку, это третий круг правок):

- **Р-1, поиск с диска (2.3).** Вариант (а): плагин `offline`, выключить `navigation.instant` и
  `.prefetch`, положить shim `iframe-worker` в `assets/vendor` через `tools/fetch.sh` (версия и
  sha256 в `tools/versions.txt`), подключить в `extra.polyfills`. Тест на отказ уже есть:
  `browser_check.py` даёт `fail offline-search [file]`. Вариант (б): записать в критерий, что
  поиск работает через `./build.sh serve`. Рекомендация: (а), если сайт будут передавать архивом;
  иначе (б).
- **Р-2, упоминание агентов (2.16).** D02: подпись `for MCP clients`, в `facts.md` цитата «MCP
  endpoint of Superset» (подстрока `compose.yaml:824`), перерисовать SVG. Прототипы: заменить
  ссылки на `AGENTS.md` публичными источниками (`erd-silver/facts.md:21` ссылку убрать, рядом уже
  `silver_upsert.py:149`; `:42` на `DECISIONS.md:17`; `cdc-sequence/facts.md:42` на
  `OPERATIONS.md:107`) или снять прототипы с сайта. Тест на отказ: проверка `FORBIDDEN` на все свои
  страницы, `facts.md` и `.d2`.
- **Р-3, метки в уроках (2.8).** Дописать метки к утверждениям о надёжности и скорости в 10 уроках
  (примеры: `05-spark-bronze.md:93`, `:103`, `:107`; `10-failure.md:20`, `:75`; `08-checks.md:13`,
  `:19`) и тест на метки; или сузить критерий до arc42. Плюс четыре места arc42 без метки:
  `strategy.md:10-11`, `risks.md:35-38`, `deployment.md:15`, `building-blocks.md:41`.
- **Р-4, вывод команд (2.14).** Ссылки на evidence: `first-run.md:17`, `:68`, `quality.md:12`,
  `05-spark-bronze.md:145` на `evidence.md#reconciliation-source-against-silver`; `first-run.md:58`
  на `evidence.md:513` и `:612`; `first-run.md:55` пометить Not proven; `08-checks.md:16` метка
  Implemented или блок вывода.
- **Р-5, копия списка evidence (2.7).** `risks.md:15-27` повторяет `evidence.md:867-881`: оставить
  (тогда тест сверки) или заменить ссылкой.
- **Р-6, `guides/query-gold.md:77` и пара (средняя).** Шаг 5 подсказывает, что сумма `price` с
  одним `not is_deleted` верна, а для GMV нужен ещё фильтр статуса; фраза «the money columns count
  live items» неверна для `canceled_gmv`, а `_marts.yml:37` это колонка `items_count`. Предложение
  аудитора: после «Without `where not is_deleted` ...» вставить «This is not GMV yet. GMV also
  drops orders whose `order_status` is `canceled` or `unavailable` (ссылка `../data/metrics.md#filters`,
  Business metrics, Filters): for a sum over `price` write `where not is_deleted and
  order_status not in ('canceled', 'unavailable')`, or read `gmv` from `mart_daily_sales`.»;
  фразу про money columns заменить на «`gmv` and `freight_value` count live items of orders that
  are neither canceled nor unavailable (`_marts.yml:37`); `canceled_gmv` counts every item of
  canceled orders, deleted ones included (`dbt/models/docs.md:19`)». В паре `.ru.md` то же
  по-русски. Запрос и вывод Query 3 не менять (2.24).

Пробы владельца: 2.10 (схемы), 2.13 (путь GMV за 3 клика), 2.27 (переключатель), чтение сайта и
этого отчёта (`cd handbook && ./build.sh serve`, <http://localhost:8008/>).

## Бэклог вне границ P06

- Б-1 `airflow/README.md:10`: «`report` logs ... quarantine ... as metrics», а `dq_checks.py:18`
  и `OPERATIONS.md:566` говорят, что счёт quarantine не отправляется (файл платформы, `main`).
- Б-2 `OPERATIONS.md:878-885`: пути runbook без ссылок; критерия `severity` (`page` или `warn`)
  нет нигде (руководство G6 честно это говорит).
- Б-3 генераторы страниц алертов и портов, якоря `dbt/models/docs.md`, разделы ADR-002, 009, 014,
  015, 017 (из аудита ролей).
- Б-4 `mart_seller_performance.orders_count` тоже считает отменённые заказы
  (`mart_seller_performance.sql:73,76,88`), на `data/metrics.md` сказано только про
  `mart_daily_sales`.
- Б-5 D19 без легенды при цветах слоёв и пунктире `control`; у D12 нет уровня.
- Б-6 `handbook/README.md:28` называет `AGENTS.md`, `CLAUDE.md`, `.claude/` в списке процессных
  файлов (зеркало попадает на сайт и в поиск).
- Б-7 `build.sh`, `check_typos`: генерируемые страницы не проверяются.
- Б-8 `risks.md:31` и `query-gold.md:33-36` пересказывают разделы Backup и Access control
  `OPERATIONS.md` по 3-4 предложения.
- Б-9 `04-kafka.md:49` ссылается на consumer-configs Kafka 4.3, клиент Spark `kafka-clients-3.4.1`
  (`streaming/Dockerfile:18`): умолчание 3.4.1 не сверено.
- Б-10 из P03-P05: урок 6 PURGE без ссылки на сценарий отказа; объём уроков 3, 7, 9 выше нормы;
  `runtime.md:29`; раскладка D21.
- Б-11 `lakehouse-postgres-exporter-1` `Exited (127)` с 02.12, запуск только по «ок».
- Б-12 `add-dag.md:92`: числа строк образца (28, 22, 53 по `--numstat`).

## Дополнение 11.12.2026: повторная приёмка после P09

После P06 аудит 08.12 оценил роли по шкале 0-3 (`P09-completion.md`, «Уровень на 08.12.2026»);
P09 закрывал пробелы частями А-Г. Часть Д повторила приёмку: шесть свежих `auditor`, по одному на
роль, только чтение, та же шкала. Вопросы: A1 и A2 аудита 08.12 и по два новых на роль; пробы
G2, G3, G9, G10 новым заданием. Отчёты: [R10](audit-2026-12-08/R10-newcomer.md),
[R11](audit-2026-12-08/R11-analyst.md), [R12](audit-2026-12-08/R12-business-analyst.md),
[R13](audit-2026-12-08/R13-data-engineer.md), [R14](audit-2026-12-08/R14-platform.md),
[R15](audit-2026-12-08/R15-student.md).

| Роль | 08.12 | 11.12, до правок части Д | Вопросы с оценкой 1 |
|---|---|---|---|
| Новичок | 2 | 2 (2,13) | первый час, безопасно посмотреть слои |
| Аналитик данных и BI | 1 | 2 (2,5) | свежесть витрин |
| Бизнес- и системный аналитик | 1 | 2 (2,13) | заявка о расхождении |
| Инженер данных | 2 | 2 (2,3; G2 2, G3 3) | упал тест dbt, смена расписания |
| Инженер платформы | 2 | 2 (2,3; G9 2, G10 2) | после перезапуска алертов нет |
| Ученик | не оценивался | 2 (2,4) | time travel на чтение |

Цель P09 «каждая роль не ниже 2» достигнута до правок части Д. Находок 48: высоких 3, средних 20,
низких 25. Все вопросы с оценкой 1 и все высокие находки исправлены в два круга. Правки проверили
свежие `auditor` [V1](audit-2026-12-08/V1-consumers.md), [V2](audit-2026-12-08/V2-builders.md)
(круг 1) и [V3](audit-2026-12-08/V3-round2.md) (круг 2): высоких нет, 3 средних и 2 низких в
тексте самой части Д. Их закрыл третий круг по «ок» владельца (`4fcfd63`), его проверил
[V4](audit-2026-12-08/V4-round3.md): две низкие, исправлены; там же новый тест вёрстки списков
`handbook/tests/test_list_indent.py`. Повторной оценки ролей после
правок не было: уровень «после» это вывод из проверки правок, не замер. Статус каждой находки:
«Итог» P09, часть Д.

Критерии P06 после P09: 2.3 переписан по В-2 (поиск с диска не обещан), 2.8 сужен до arc42 по
В-9 и выполнен; 2.7, 2.14 и 2.16 исправлены правками Р-5, Р-4 и Р-2 в части А P09
(`P09-completion.md`, «Часть А»). Пробы владельца остаются: 2.10 (схемы), 2.13 (путь GMV за 3
клика), 2.27 (переключатель языков); они входят в список вычитки (`reading-list.md`).

Проверки 11.12 на дереве `3ba3330` (коммит `3ab4964`):

```text
cd handbook && ./build.sh --check -> 596 passed, build ok (check, 23 s)
make check -> 2245 passed, 149 skipped
make verify-fast -> verify ok
browser_check.py -> 25 ok, 1 fail (fail offline-search [file], принято по В-2)
rg -c -i '(agent|claude|агент)' handbook/docs -g '!learn/**' -> 2 файла, оба `-javaagent` JMX
  в facts.md D02 и прототипа arch-container: не об агентах, нарушений 0
```

Что осталось (решение владельца или вне границ P09):

- описание модели в `dbt/models/marts/_marts.yml` о свежести (R11 #7): нужна пауза `dbt_build`;
- описание плитки `docker/superset/dashboards/charts/data_through.yaml:2` (R12 #5): переимпорт
  бандла Superset, класс C;
- проверка пустых монтирований в `scripts/report.sh` (R14-01 п. 4) и правило алерта на
  `pg_up == 0` или `absent()` метрики слота (R14-05 п. 3): код платформы;
- оборот «один писатель на checkpoint» в `docs/interview-notes.md:376`, `:572` и
  `dbt/tests/assert_chaos_break_test.sql:2` (R13-01): вне границ;
- теста на расписание `silver_upsert` нет; две низкие заметки ревью тестов 11.12 и три 08.12
  входят в шаг 1 пересмотренного P08;
- тесты `handbook/tests` в CI: P08, В-7;
- смешение форматов дат на страницах (V2 N12, частично);
- R7-4 (слово «live» в описаниях адреса `dim_customers`);
- мелочи V3 и V4 (разделы 2 отчётов) и четыре низких замечания ревью `test_list_indent.py`
  («Итог» P09, третий круг).

После третьего круга (`4fcfd63`, дерево `838486c`, 11.12 ~12:52 UTC): `./build.sh --check` ->
`build ok`, `make check` -> `2245 passed, 149 skipped`, `make verify-fast` -> `verify ok`.
